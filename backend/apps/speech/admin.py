from django.contrib import admin

from .models import Transcription


@admin.register(Transcription)
class TranscriptionAdmin(admin.ModelAdmin):
    """Acompanhamento das transcrições das gravações de aula."""

    list_display = ['material', 'status', 'model_name', 'updated_at']
    list_filter = ['status']
    search_fields = ['material__title']
    readonly_fields = [
        'material',
        'status',
        'text',
        'model_name',
        'duration_seconds',
        'error',
        'created_at',
        'updated_at',
        'finished_at',
    ]

    def has_add_permission(self, request):
        return False
