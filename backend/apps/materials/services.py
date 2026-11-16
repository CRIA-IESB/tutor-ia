from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.knowledge.models import IngestionJob
from apps.knowledge.tasks import ingest_material, remove_material_from_index

from .models import Material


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
        # As tarefas só vão para a fila depois que a revisão estiver gravada
        if status == Material.Status.APPROVED:
            job, _ = IngestionJob.objects.update_or_create(
                material=material,
                defaults={'status': IngestionJob.Status.QUEUED, 'error': ''},
            )
            transaction.on_commit(lambda: ingest_material.delay(job.pk))
        elif IngestionJob.objects.filter(material=material).exists():
            transaction.on_commit(
                lambda: remove_material_from_index.delay(material.pk)
            )
