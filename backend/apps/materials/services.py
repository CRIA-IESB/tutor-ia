from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from storages.backends.s3 import S3Storage

from apps.knowledge.models import IngestionJob
from apps.knowledge.tasks import ingest_material, remove_material_from_index

from .models import Material


@lru_cache(maxsize=2)
def public_storage(endpoint_url):
    """Armazenamento que assina links no endereço que o navegador abre.

    A assinatura do S3 inclui o endereço, então não dá para trocar o
    endereço de um link já pronto: ele precisa ser assinado de novo.
    Assinar não faz chamada de rede.
    """
    options = settings.STORAGES['default']['OPTIONS']
    return S3Storage(**{**options, 'endpoint_url': endpoint_url})


def browser_file_url(material):
    """Link do arquivo do material, para o navegador do usuário abrir."""
    endpoint_url = settings.STORAGE_PUBLIC_ENDPOINT_URL
    if not endpoint_url or not isinstance(material.file.storage, S3Storage):
        return material.file.url
    return public_storage(endpoint_url).url(material.file.name)


def review_material(material, reviewer, status, reason=''):
    """Registra a revisão do administrador sobre um material.

    Recusa exige motivo. Material aprovado entra (ou volta) na fila de
    indexação, que alimenta o RAG da matéria; material recusado que já
    estava indexado sai do índice.
    """
    if status not in (Material.Status.APPROVED, Material.Status.REJECTED):
        raise ValueError('A revisão precisa aprovar ou recusar o material.')
    reason = reason.strip()
    if status == Material.Status.REJECTED and not reason:
        raise ValidationError('Informe o motivo da recusa.')

    material.status = status
    material.reviewed_by = reviewer
    material.reviewed_at = timezone.now()
    material.rejection_reason = (
        reason if status == Material.Status.REJECTED else ''
    )
    with transaction.atomic():
        material.save()
        # Material desativado só volta para o índice quando for reativado
        if status == Material.Status.APPROVED and material.active:
            queue_ingestion(material)
        elif status == Material.Status.REJECTED:
            remove_from_index(material)


def set_material_active(material, active):
    """Desativa ou reativa um material, sem apagar o arquivo nem a revisão.

    Desativado, o material sai do índice e das respostas do tutor.
    Reativado, volta para a fila de indexação se estiver aprovado.
    """
    material.active = active
    with transaction.atomic():
        material.save(update_fields=['active', 'updated_at'])
        if not active:
            remove_from_index(material)
        elif material.status == Material.Status.APPROVED:
            queue_ingestion(material)


def queue_ingestion(material):
    """Coloca o material na fila de indexação depois que a transação gravar."""
    job, _ = IngestionJob.objects.update_or_create(
        material=material,
        defaults={'status': IngestionJob.Status.QUEUED, 'error': ''},
    )
    # A tarefa só vai para a fila depois que a mudança estiver gravada
    transaction.on_commit(lambda: ingest_material.delay(job.pk))


def remove_from_index(material):
    """Tira do índice os trechos do material, se ele já foi indexado."""
    if IngestionJob.objects.filter(material=material).exists():
        transaction.on_commit(
            lambda: remove_material_from_index.delay(material.pk)
        )
