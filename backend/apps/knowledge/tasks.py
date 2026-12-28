"""Tarefas do Celery que mantêm o índice do RAG em dia."""

import httpx
from celery import shared_task
from django.utils import timezone
from qdrant_client.http.exceptions import ResponseHandlingException

from apps.materials.models import Material

from .chunking import split_into_chunks
from .embeddings import embed_texts
from .extraction import ExtractionError, extract_text
from .models import IngestionJob
from .vector_store import delete_material_chunks, replace_material_chunks

# Falhas de rede passageiras (provedor de embeddings, Ollama, Qdrant): a
# tarefa é refeita sozinha, com espera crescente entre as tentativas
TRANSIENT_ERRORS = (httpx.TransportError, ResponseHandlingException)


@shared_task(autoretry_for=TRANSIENT_ERRORS, retry_backoff=True, max_retries=3)
def ingest_material(job_id):
    """Indexa um material aprovado: extrai, divide e grava no Qdrant."""
    job = IngestionJob.objects.select_related('material').get(pk=job_id)
    material = job.material
    # O material pode ter sido recusado ou desativado enquanto esperava
    # na fila
    if material.status != Material.Status.APPROVED or not material.active:
        return

    job.status = IngestionJob.Status.EXTRACTING
    job.error = ''
    job.save(update_fields=['status', 'error', 'updated_at'])
    try:
        chunks = split_into_chunks(extract_text(material))
        if not chunks:
            raise ExtractionError('Nenhum texto encontrado no material.')
        # O título do material entra no vetor, e não no trecho gravado: diz
        # de que aula é um trecho curto ("Exercício 4")
        vectors = embed_texts([f'{material.title}\n{c}' for c in chunks])
        replace_material_chunks(material, chunks, vectors)
    except Exception as error:
        job.status = IngestionJob.Status.FAILED
        job.error = str(error)
        job.save(update_fields=['status', 'error', 'updated_at'])
        raise

    # Recusado, desativado ou apagado durante a indexação: a remoção pode
    # ter rodado antes da gravação no Qdrant e não ter achado nada
    still_usable = Material.objects.filter(
        pk=material.pk, status=Material.Status.APPROVED, active=True
    ).exists()
    if not still_usable:
        remove_material_from_index(material.pk)
        return

    job.status = IngestionJob.Status.INDEXED
    job.chunk_count = len(chunks)
    job.finished_at = timezone.now()
    job.save(
        update_fields=['status', 'chunk_count', 'finished_at', 'updated_at']
    )


@shared_task(autoretry_for=TRANSIENT_ERRORS, retry_backoff=True, max_retries=5)
def remove_material_from_index(material_id):
    """Tira do Qdrant os trechos de um material recusado ou desativado."""
    delete_material_chunks(material_id)
    now = timezone.now()
    # update() não dispara o auto_now, por isso as datas vão explícitas
    IngestionJob.objects.filter(material_id=material_id).update(
        status=IngestionJob.Status.REMOVED,
        chunk_count=0,
        finished_at=now,
        updated_at=now,
    )
