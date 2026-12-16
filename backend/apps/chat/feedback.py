"""Avaliação das respostas do tutor pelo aluno (útil / não útil) e pedido
de ajuda ao professor."""

from django.core.exceptions import ObjectDoesNotExist

from .alerts import open_alert
from .message_store import Author, get_message
from .models import ReplyFeedback, TeacherAlert

MAX_COMMENT_LENGTH = 1000


def rate_reply(
    conversation, message_id, rating='', report_to_teacher=False, comment=''
):
    """Grava a avaliação do aluno sobre uma resposta do tutor da conversa.

    O aluno pode avaliar de novo: a avaliação anterior é substituída.
    Pedir ajuda ao professor vale mesmo sem dizer se a resposta foi útil.
    O pedido de ajuda e a avaliação "não útil" abrem um aviso ao professor
    (S3-03); com os dois, o aviso é o de pedido de ajuda.
    """
    if rating and rating not in ReplyFeedback.Rating.values:
        raise ValueError(f'Avaliação inválida: {rating}')
    if not rating and not report_to_teacher:
        raise ValueError('Diga se a resposta foi útil ou peça ajuda.')
    comment = comment.strip()
    if len(comment) > MAX_COMMENT_LENGTH:
        raise ValueError(
            f'O comentário passa de {MAX_COMMENT_LENGTH} caracteres.'
        )

    message = get_message(conversation, message_id)
    if message is None or message['author'] != Author.TUTOR:
        raise ObjectDoesNotExist('Resposta do tutor não encontrada.')

    feedback, _ = ReplyFeedback.objects.update_or_create(
        message_id=message['id'],
        defaults={
            'conversation': conversation,
            'rating': rating,
            'report_to_teacher': report_to_teacher,
            'comment': comment,
        },
    )
    if report_to_teacher:
        reason = TeacherAlert.Reason.HELP_REQUEST
    elif rating == ReplyFeedback.Rating.NOT_USEFUL:
        reason = TeacherAlert.Reason.NOT_UNDERSTOOD
    else:
        return feedback
    open_alert(conversation, reason, message['id'])
    return feedback
