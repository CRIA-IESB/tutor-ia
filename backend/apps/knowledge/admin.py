from functools import partial

from django.contrib import admin, messages
from django.db import transaction

from apps.materials.models import Material

from .models import IngestionJob
from .tasks import ingest_material


@admin.register(IngestionJob)
class IngestionJobAdmin(admin.ModelAdmin):
    """Acompanhamento da indexação, criada pelo fluxo de aprovação."""

    list_display = ['material', 'status', 'chunk_count', 'updated_at']
    list_filter = ['status']
    search_fields = ['material__title']
    readonly_fields = [
        'material',
        'status',
        'chunk_count',
        'error',
        'created_at',
        'updated_at',
        'finished_at',
    ]
    actions = ['reindex_selected']

    def has_add_permission(self, request):
        return False

    @admin.action(description='Reindexar selecionados', permissions=['change'])
    def reindex_selected(self, request, queryset):
        """Coloca de novo na fila os materiais aprovados e ativos."""
        jobs = queryset.filter(
            material__status=Material.Status.APPROVED, material__active=True
        )
        requeued = 0
        for job in jobs:
            job.status = IngestionJob.Status.QUEUED
            job.error = ''
            job.save(update_fields=['status', 'error', 'updated_at'])
            transaction.on_commit(partial(ingest_material.delay, job.pk))
            requeued += 1
        self.message_user(
            request,
            f'{requeued} material(is) de volta na fila de indexação.',
            messages.SUCCESS,
        )
