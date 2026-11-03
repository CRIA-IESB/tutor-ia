from django.contrib import admin

from .models import IngestionJob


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

    def has_add_permission(self, request):
        return False
