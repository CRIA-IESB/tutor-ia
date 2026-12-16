"""Avisos ao professor: a fila de dúvidas da turma (S3-03).

Os gatilhos são a recusa por falta de fonte (tutor.py), a avaliação "não
útil" e o pedido de ajuda (feedback.py). Tema sensível espera a regra de
detecção. Cada conversa tem no máximo um aviso aberto: enquanto ele não é
respondido ou resolvido, um gatilho novo na mesma conversa não entra de
novo na fila. O professor responde (a resposta entra no histórico do
aluno como dele) ou marca como resolvido. O aviso fica só no painel: o
e-mail espera a TI liberar o SMTP.
"""

import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.materials.classrooms import student_classroom

from .message_store import Author, add_message, get_message, question_before
from .models import ConversationAccessLog, TeacherAlert

logger = logging.getLogger(__name__)

MAX_TEACHER_REPLY_LENGTH = 4000


class AlertClosedError(Exception):
    """O aviso já foi respondido ou resolvido."""


def open_alert(conversation, reason, message_id, **details):
    """Abre o aviso da resposta do tutor, sem duplicar na fila.

    Devolve o aviso e se ele foi criado agora. Não cria quando a mesma
    resposta já gerou um aviso ou quando a conversa já tem um aberto:
    nesses casos devolve o que já existe. details leva a maior nota e a
    nota mínima da recusa por falta de fonte.
    """
    existing = TeacherAlert.objects.filter(message_id=message_id).first()
    if existing is None:
        existing = TeacherAlert.objects.filter(
            conversation=conversation, status=TeacherAlert.Status.OPEN
        ).first()
    if existing is not None:
        logger.info(
            'Gatilho %s na conversa %s ficou no aviso %s, já na fila.',
            reason,
            conversation.pk,
            existing.pk,
        )
        return existing, False
    try:
        with transaction.atomic():
            alert = TeacherAlert.objects.create(
                conversation=conversation,
                classroom=student_classroom(
                    conversation.student, conversation.subject_id
                ),
                reason=reason,
                message_id=message_id,
                **details,
            )
    except IntegrityError:
        # Outro gatilho da mesma conversa abriu um aviso ao mesmo tempo
        return (
            TeacherAlert.objects.filter(conversation=conversation)
            .order_by('-created_at')
            .first(),
            False,
        )
    return alert, True


def teacher_alerts(teacher):
    """Avisos das turmas do professor, dos mais novos para os mais antigos."""
    return TeacherAlert.objects.filter(
        classroom__teacher=teacher
    ).select_related('conversation__student', 'classroom__subject')


def alert_exchange(alert, viewer):
    """A troca que gerou o aviso: a pergunta do aluno e a resposta do tutor.

    O professor vê só essa troca, não a conversa inteira. O acesso fica
    registrado, como na consulta das conversas pelo painel (LGPD).
    """
    conversation = alert.conversation
    answer = get_message(conversation, alert.message_id)
    question = question_before(conversation, answer) if answer else None
    teacher_reply = (
        get_message(conversation, alert.reply_message_id)
        if alert.reply_message_id
        else None
    )
    ConversationAccessLog.objects.create(
        conversation=conversation, viewer=viewer
    )
    return {
        'question': question,
        'answer': answer,
        'teacher_reply': teacher_reply,
    }


def reply_to_alert(alert, teacher, text):
    """O professor responde: a resposta entra no histórico do aluno.

    Só o aviso aberto pode ser respondido. Devolve o ID da mensagem.
    """
    text = text.strip()
    if not text:
        raise ValueError('A resposta está vazia.')
    if len(text) > MAX_TEACHER_REPLY_LENGTH:
        raise ValueError(
            f'A resposta passa de {MAX_TEACHER_REPLY_LENGTH} caracteres.'
        )
    with transaction.atomic():
        alert = lock_open_alert(alert)
        message_id = str(add_message(alert.conversation, Author.TEACHER, text))
        alert.reply_message_id = message_id
        close_alert(alert, teacher, TeacherAlert.Status.REPLIED)
    return message_id


def resolve_alert(alert, user):
    """Marca o aviso aberto como resolvido, sem resposta ao aluno."""
    with transaction.atomic():
        close_alert(lock_open_alert(alert), user, TeacherAlert.Status.RESOLVED)


def lock_open_alert(alert):
    """Relê o aviso com trava: dois cliques não tratam o mesmo aviso."""
    alert = TeacherAlert.objects.select_for_update().get(pk=alert.pk)
    if alert.status != TeacherAlert.Status.OPEN:
        raise AlertClosedError('Este aviso já foi respondido ou resolvido.')
    return alert


def close_alert(alert, user, status):
    """Grava quem tratou o aviso, quando e como."""
    alert.status = status
    alert.handled_by = user
    alert.handled_at = timezone.now()
    alert.save(
        update_fields=[
            'status',
            'handled_by',
            'handled_at',
            'reply_message_id',
        ]
    )
