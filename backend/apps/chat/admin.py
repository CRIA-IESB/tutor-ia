from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from .message_store import Author, list_messages
from .models import (
    Conversation,
    ConversationAccessLog,
    InteractionUsage,
    ReplyFeedback,
    TeacherAlert,
)
from .usage import usage_summary


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """Administrador consulta as conversas para refinar o modelo (LGPD)."""

    list_display = [
        '__str__',
        'student',
        'subject',
        'mode',
        'objective',
        'updated_at',
    ]
    list_filter = ['subject', 'mode', 'objective']
    search_fields = ['title', 'student__username']
    readonly_fields = [
        'student',
        'subject',
        'title',
        'mode',
        'objective',
        'exam',
        'exam_topics',
        'created_at',
        'updated_at',
        'conversation_messages',
    ]

    # Conversas são criadas pelo aluno, nunca pelo painel
    def has_add_permission(self, request):
        return False

    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Registra quem abriu a conversa antes de mostrá-la (LGPD)."""
        conversation = self.get_object(request, object_id)
        if (
            request.method == 'GET'
            and conversation is not None
            and self.has_view_permission(request, conversation)
        ):
            ConversationAccessLog.objects.create(
                conversation=conversation, viewer=request.user
            )
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.display(description='mensagens')
    def conversation_messages(self, obj):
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


@admin.register(ConversationAccessLog)
class ConversationAccessLogAdmin(admin.ModelAdmin):
    """Rastro de acesso: só consulta, ninguém cria, altera ou apaga."""

    list_display = ['viewed_at', 'viewer', 'conversation']
    # Filtro por data em vez de date_hierarchy: este depende de conversão de
    # fuso horário no SQL Server, que usa nomes de fuso diferentes do Django
    list_filter = ['viewer', 'viewed_at']
    search_fields = ['viewer__username', 'conversation__student__username']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReplyFeedback)
class ReplyFeedbackAdmin(admin.ModelAdmin):
    """Avaliações das respostas: só consulta, quem avalia é o aluno."""

    list_display = [
        'created_at',
        'conversation',
        'rating',
        'report_to_teacher',
    ]
    list_filter = ['rating', 'report_to_teacher', 'conversation__subject']
    search_fields = ['comment', 'conversation__student__username']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TeacherAlert)
class TeacherAlertAdmin(admin.ModelAdmin):
    """Avisos ao professor: só consulta, quem abre é o tutor.

    O professor trata os avisos pela API (S3-03). A maior relevância de
    cada recusa ajuda a calibrar a nota mínima.
    """

    list_display = [
        'created_at',
        'conversation',
        'classroom',
        'reason',
        'status',
        'handled_by',
        'best_score',
        'min_relevance',
    ]
    list_filter = ['status', 'reason', 'classroom', 'created_at']
    search_fields = ['conversation__student__username']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InteractionUsage)
class InteractionUsageAdmin(admin.ModelAdmin):
    """Tokens e custo por interação: só consulta, com os totais no topo."""

    list_display = [
        'created_at',
        'conversation',
        'model',
        'input_tokens',
        'output_tokens',
        'cost_usd',
    ]
    list_filter = ['model', 'conversation__subject', 'created_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        """Mostra os totais de todas as interações acima da lista."""
        summary = usage_summary()
        self.message_user(
            request,
            f'{summary["interactions"]} interações, '
            f'US$ {summary["total_cost_usd"]:.4f} no total, '
            f'US$ {summary["avg_cost_usd"]:.6f} em média por interação.',
        )
        return super().changelist_view(request, extra_context)
