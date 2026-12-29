"""Conversas do aluno: abrir uma conversa na matéria e dar título a ela."""

from django.core.exceptions import ObjectDoesNotExist, PermissionDenied

from apps.materials.classrooms import is_enabled, student_classroom

from .models import Conversation, StudyObjective
from .small_talk import small_talk_kind

# Tamanho do título tirado da primeira pergunta
TITLE_LENGTH = 60


def start_conversation(student, subject_id, objective, mode):
    """Abre uma conversa do aluno numa matéria em que ele está matriculado.

    O objetivo e o modo precisam existir e estar habilitados na turma.
    """
    if objective not in StudyObjective.values:
        raise ValueError(f'Objetivo inválido: {objective}')
    if mode not in Conversation.Mode.values:
        raise ValueError(f'Modo de estudo inválido: {mode}')
    classroom = student_classroom(student, subject_id)
    if classroom is None:
        raise ObjectDoesNotExist('Matéria não encontrada.')
    if not is_enabled(classroom, objective=objective, mode=mode):
        raise PermissionDenied(
            'Esse objetivo ou modo de estudo não está habilitado na sua turma.'
        )
    return Conversation.objects.create(
        student=student,
        subject=classroom.subject,
        objective=objective,
        mode=mode,
    )


def title_from_question(question):
    """Título da conversa: o começo da pergunta, numa linha só."""
    title = ' '.join(question.split())
    if len(title) <= TITLE_LENGTH:
        return title
    return title[: TITLE_LENGTH - 1].rstrip() + '…'


def name_after_first_question(conversation, question):
    """Conversa ainda sem título ganha o começo da primeira pergunta.

    "Oi" não é pergunta: o título espera a próxima.
    """
    if conversation.title or small_talk_kind(question, opening=True):
        return
    title = title_from_question(question)
    # O filtro pelo título vazio evita trocar um título que já foi dado
    Conversation.objects.filter(pk=conversation.pk, title='').update(
        title=title
    )
    conversation.title = title
