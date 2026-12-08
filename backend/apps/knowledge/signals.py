"""Mantém o índice do RAG em dia quando um material é apagado."""

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.materials.models import Material

from .tasks import remove_material_from_index


@receiver(post_delete, sender=Material)
def remove_deleted_material_from_index(sender, instance, **kwargs):
    """Tira do Qdrant os trechos do material apagado, depois que gravar."""
    # O Django zera o pk da instância logo depois deste aviso
    material_id = instance.pk
    transaction.on_commit(
        lambda: remove_material_from_index.delay(material_id)
    )
