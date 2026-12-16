"""Configuração do tutor por turma: objetivos e modos habilitados.

O professor configura uma turma e pode copiar a configuração para outras
turmas ou trazer a da turma anterior (mesma matéria e professor, período
mais recente antes do atual).
"""

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction

from .models import Classroom

# Os dois campos que formam a configuração do tutor na turma
SETTINGS_FIELDS = ('enabled_objectives', 'enabled_modes')


def copy_tutor_settings(source, targets):
    """Copia objetivos e modos de uma turma para outras; devolve quantas.

    A própria turma de origem, se vier na lista, fica de fora.
    """
    copied = 0
    with transaction.atomic():
        for target in targets:
            if target.pk == source.pk:
                continue
            for field in SETTINGS_FIELDS:
                setattr(target, field, list(getattr(source, field)))
            target.save(update_fields=[*SETTINGS_FIELDS, 'updated_at'])
            copied += 1
    return copied


def previous_classroom(classroom):
    """Turma anterior: mesma matéria e professor, último período antes."""
    return (
        Classroom.objects.filter(
            subject_id=classroom.subject_id,
            teacher_id=classroom.teacher_id,
            period__lt=classroom.period,
        )
        .order_by('-period', '-updated_at')
        .first()
    )


def copy_from_previous(classroom):
    """Traz para a turma a configuração da turma anterior; devolve a origem."""
    source = previous_classroom(classroom)
    if source is None:
        raise ObjectDoesNotExist(
            f'{classroom} não tem turma anterior do mesmo professor.'
        )
    copy_tutor_settings(source, [classroom])
    return source


def student_classrooms(student):
    """Turmas do aluno, uma por matéria (a do período mais recente).

    Ordenadas pelo nome da matéria, como a tela inicial mostra.
    """
    classrooms = (
        Classroom.objects.filter(enrollments__student=student)
        .select_related('subject', 'teacher')
        .order_by('subject__name', 'subject_id', '-period', 'code')
    )
    by_subject = {}
    for classroom in classrooms:
        by_subject.setdefault(classroom.subject_id, classroom)
    return list(by_subject.values())


def student_classroom(student, subject_id):
    """Turma do aluno na matéria (período mais recente), ou None."""
    return (
        Classroom.objects.filter(
            subject_id=subject_id, enrollments__student=student
        )
        .select_related('subject', 'teacher')
        .order_by('-period', 'code')
        .first()
    )


def is_enabled(classroom, objective=None, mode=None):
    """Diz se o objetivo e o modo estão habilitados na turma."""
    if objective is not None and objective not in classroom.enabled_objectives:
        return False
    return mode is None or mode in classroom.enabled_modes
