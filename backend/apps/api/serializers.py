"""Formato JSON do que a API devolve (o contrato está em docs/api.md)."""

from django.conf import settings

from apps.chat.message_store import Author, InputType
from apps.chat.models import (
    Conversation,
    ReplyFeedback,
    StudyObjective,
    TeacherAlert,
)
from apps.chat.tutor import (
    approved_materials,
    cite_sources,
    credit_period_end,
    remaining_credits,
)

from .responses import iso, user_role


def display_name(user):
    """Nome para a tela: o nome completo, ou o usuário se não houver."""
    return user.get_full_name() or user.username


def choice(choices, value):
    """Opção com o código e o nome para a tela."""
    return {'value': value, 'label': dict(choices.choices).get(value, value)}


def session_body(user):
    """Quem está na sessão (ninguém, se não entrou)."""
    if not user.is_authenticated:
        return {'authenticated': False, 'user': None}
    return {
        'authenticated': True,
        'user': {
            'id': user.pk,
            'name': display_name(user),
            'role': user_role(user),
        },
    }


def credits_body(student):
    """Saldo de créditos do aluno e quando renovam."""
    return {
        'remaining': remaining_credits(student.pk),
        'limit': settings.TUTOR_CREDIT_LIMIT,
        'period': settings.TUTOR_CREDIT_PERIOD,
        'renews_at': iso(credit_period_end()),
    }


def subject_body(classroom):
    """Matéria do aluno com a turma e o que ela habilita.

    Objetivos e modos saem na ordem dos cartões da tela inicial; modo
    que foi desligado no código (Conversation.Mode) não aparece.
    """
    subject = classroom.subject
    return {
        'id': subject.pk,
        'code': subject.code,
        'name': subject.name,
        'classroom': {
            'id': classroom.pk,
            'period': classroom.period,
            'code': classroom.code,
            'teacher_name': display_name(classroom.teacher),
        },
        'objectives': [
            choice(StudyObjective, value)
            for value in StudyObjective.values
            if value in classroom.enabled_objectives
        ],
        'modes': [
            choice(Conversation.Mode, value)
            for value in Conversation.Mode.values
            if value in classroom.enabled_modes
        ],
    }


def conversation_body(conversation):
    """Conversa sem as mensagens, como na lista."""
    return {
        'id': conversation.pk,
        'title': conversation.title,
        'objective': choice(StudyObjective, conversation.objective),
        'mode': choice(Conversation.Mode, conversation.mode),
        'created_at': iso(conversation.created_at),
        'updated_at': iso(conversation.updated_at),
    }


def message_body(message, approved=None, rating=None):
    """Mensagem da conversa; as do tutor trazem as fontes e a avaliação."""
    body = {
        'id': message['id'],
        'author': message['author'],
        'content': message['content'],
    }
    if message['author'] == Author.STUDENT:
        body['input_type'] = message.get('input_type', InputType.TEXT)
    body['created_at'] = iso(message['created_at'])
    if message['author'] == Author.TUTOR:
        body['sources'] = cite_sources(message.get('sources', []), approved)
        body['rating'] = rating
    return body


def alert_body(alert):
    """Aviso na fila do professor, sem os textos da troca."""
    conversation = alert.conversation
    classroom = alert.classroom
    return {
        'id': alert.pk,
        'reason': choice(TeacherAlert.Reason, alert.reason),
        'status': choice(TeacherAlert.Status, alert.status),
        'student_name': display_name(conversation.student),
        # O título da conversa é o começo da primeira pergunta
        'topic': conversation.title,
        'mode': choice(Conversation.Mode, conversation.mode),
        'classroom': {
            'id': classroom.pk,
            'subject_name': classroom.subject.name,
            'period': classroom.period,
            'code': classroom.code,
        }
        if classroom
        else None,
        'created_at': iso(alert.created_at),
        'handled_at': iso(alert.handled_at) if alert.handled_at else None,
    }


def alert_detail_body(alert, exchange):
    """Aviso com a troca que o gerou e a resposta do professor, se houver.

    A resposta do tutor some do MongoDB depois do prazo de retenção: aí
    pergunta e resposta vêm null.
    """
    body = alert_body(alert)
    question = exchange['question']
    answer = exchange['answer']
    body['question'] = message_body(question) if question else None
    if answer:
        body['answer'] = message_body(answer)
        body['answer']['grounded'] = bool(answer.get('sources'))
    else:
        body['answer'] = None
    reply = exchange['teacher_reply']
    body['teacher_reply'] = message_body(reply) if reply else None
    return body


def conversation_detail_body(conversation, messages):
    """Conversa com o histórico, as fontes e as avaliações do aluno.

    Avaliações e materiais são consultados uma vez para todas as
    mensagens.
    """
    tutor_ids = [m['id'] for m in messages if m['author'] == Author.TUTOR]
    ratings = dict(
        ReplyFeedback.objects.filter(
            conversation=conversation, message_id__in=tutor_ids
        ).values_list('message_id', 'rating')
    )
    approved = approved_materials(
        {
            chunk['material_id']
            for message in messages
            for chunk in message.get('sources', [])
        }
    )
    subject = conversation.subject
    body = conversation_body(conversation)
    body['subject'] = {
        'id': subject.pk,
        'code': subject.code,
        'name': subject.name,
    }
    body['messages'] = [
        # Pedido de ajuda sem avaliação fica com rating vazio: sai null
        message_body(message, approved, ratings.get(message['id']) or None)
        for message in messages
    ]
    return body
