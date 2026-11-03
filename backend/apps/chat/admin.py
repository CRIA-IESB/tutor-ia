from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from .message_store import Author, list_messages
from .models import Conversation


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """Administrador consulta as conversas para refinar o modelo (LGPD)."""

    list_display = ['__str__', 'student', 'subject', 'updated_at']
    list_filter = ['subject']
    search_fields = ['title', 'student__username']
    readonly_fields = [
        'student',
        'subject',
        'title',
        'created_at',
        'updated_at',
        'messages',
    ]

    # Conversas são criadas pelo aluno, nunca pelo painel
    def has_add_permission(self, request):
        return False

    @admin.display(description='mensagens')
    def messages(self, obj):
        """Mostra as mensagens da conversa, lidas do MongoDB."""
        rows = list_messages(obj, limit=200)
        if not rows:
            return 'Nenhuma mensagem.'
        items = format_html_join(
            '',
            '<li style="white-space: pre-wrap">'
            '<strong>{}</strong> ({}): {}</li>',
            (
                (
                    Author(row['author']).label,
                    timezone.localtime(row['created_at']).strftime(
                        '%d/%m/%Y %H:%M'
                    ),
                    row['content'],
                )
                for row in rows
            ),
        )
        return format_html('<ol>{}</ol>', items)
