"""Trechos dos materiais no Qdrant: gravação, remoção e busca."""

import uuid
from functools import lru_cache

from django.conf import settings
from qdrant_client import QdrantClient, models

from apps.materials.models import Material

# Os IDs dos pontos são derivados de material + posição do trecho: gravar
# de novo o mesmo material substitui os pontos em vez de duplicar
POINT_ID_NAMESPACE = uuid.UUID('6f1c2a9e-3b7d-4c55-9a4e-2d8b1f0c7e31')
UPSERT_BATCH_SIZE = 256


@lru_cache(maxsize=1)
def get_client():
    """Conecta ao Qdrant uma vez por processo."""
    return QdrantClient(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY or None,
        timeout=30,
    )


def ensure_collection(dimensions):
    """Cria a coleção dos trechos, se não existir, com os índices de filtro.

    Se a coleção já existir com outro tamanho de vetor, o modelo de
    embeddings mudou: é preciso apagar a coleção e reindexar tudo.
    """
    client = get_client()
    name = settings.QDRANT_COLLECTION
    if client.collection_exists(name):
        current = client.get_collection(name).config.params.vectors.size
        if current != dimensions:
            raise ValueError(
                f'A coleção {name} usa vetores de {current} dimensões e o '
                f'modelo atual gera {dimensions}. Apague a coleção e '
                'reindexe os materiais.'
            )
        return
    client.create_collection(
        name,
        vectors_config=models.VectorParams(
            size=dimensions, distance=models.Distance.COSINE
        ),
    )
    for field in ('subject_id', 'material_id'):
        client.create_payload_index(
            name,
            field_name=field,
            field_schema=models.PayloadSchemaType.INTEGER,
        )


def replace_material_chunks(material, chunks, vectors):
    """Troca os trechos indexados do material pelos novos."""
    ensure_collection(len(vectors[0]))
    delete_material_chunks(material.pk)
    points = [
        models.PointStruct(
            id=str(uuid.uuid5(POINT_ID_NAMESPACE, f'{material.pk}:{index}')),
            vector=vector,
            payload={
                'material_id': material.pk,
                'subject_id': material.subject_id,
                'title': material.title,
                'kind': material.kind,
                'chunk_index': index,
                'text': text,
            },
        )
        for index, (text, vector) in enumerate(zip(chunks, vectors))
    ]
    client = get_client()
    for start in range(0, len(points), UPSERT_BATCH_SIZE):
        client.upsert(
            settings.QDRANT_COLLECTION,
            points=points[start : start + UPSERT_BATCH_SIZE],
            wait=True,
        )


def delete_material_chunks(material_id):
    """Remove do índice todos os trechos de um material."""
    client = get_client()
    if not client.collection_exists(settings.QDRANT_COLLECTION):
        return
    client.delete(
        settings.QDRANT_COLLECTION,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key='material_id',
                        match=models.MatchValue(value=material_id),
                    )
                ]
            )
        ),
        wait=True,
    )


def search_chunks(subject_id, vector, limit=5):
    """Busca os trechos mais parecidos com o vetor, só na matéria indicada.

    Só entram trechos de material aprovado e ativo, conferido no banco a
    cada busca. O índice pode ter sobras: material apagado, ou desativado
    enquanto era indexado, ou cuja remoção do índice falhou.
    """
    material_ids = list(
        Material.objects.filter(
            subject_id=subject_id,
            status=Material.Status.APPROVED,
            active=True,
        ).values_list('pk', flat=True)
    )
    if not material_ids:
        return []
    client = get_client()
    # Sem coleção, nenhum material foi indexado ainda
    if not client.collection_exists(settings.QDRANT_COLLECTION):
        return []
    response = client.query_points(
        settings.QDRANT_COLLECTION,
        query=vector,
        query_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key='material_id',
                    match=models.MatchAny(any=material_ids),
                )
            ]
        ),
        limit=limit,
        with_payload=True,
    )
    return [
        {**point.payload, 'score': point.score} for point in response.points
    ]
