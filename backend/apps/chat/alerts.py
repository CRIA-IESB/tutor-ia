"""Avisos ao professor: a fila de dúvidas da turma (S3-03).

Os gatilhos são a recusa por falta de fonte (tutor.py), a avaliação "não
útil" e o pedido de ajuda (feedback.py). Tema sensível espera a regra de
detecção. Cada conversa tem no máximo um aviso aberto: enquanto ele não é
respondido ou resolvido, as dúvidas novas da mesma conversa entram nele. O
professor responde (a resposta entra no histórico do aluno como dele) ou
marca como resolvido. O aviso fica só no painel: o e-mail espera a TI
liberar o SMTP.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.materials.classrooms import student_classroom

from .message_store import Author, add_message, get_message, question_before
from .models import ConversationAccessLog, ReplyFeedback, TeacherAlert

MAX_TEACHER_REPLY_LENGTH = 4000
# O que identifica cada dúvida. A principal fica nestes campos do aviso; as
# outras da conversa ficam em other_doubts, com as mesmas chaves
DOUBT_FIELDS = ('reason', 'message_id', 'best_score', 'min_relevance')


class AlertClosedError(Exception):
    """O aviso já foi respondido ou resolvido."""


def open_alert(conversation, reason, message_id, **scores):
    """Põe na fila a dúvida sobre uma resposta do tutor.

    Abre um aviso ou, se a conversa já tem um aberto, junta a dúvida nele.
    Devolve o aviso e se ele foi criado agora. scores leva a maior nota e
    a nota mínima da recusa por falta de fonte.
    """
    doubt = dict.fromkeys(DOUBT_FIELDS)
    doubt.update(reason=reason, message_id=message_id, **scores)
    try:
        return queue_doubt(conversation, doubt)
    except IntegrityError:
        # Outro gatilho da conversa abriu um aviso ao mesmo tempo: agora a
        # dúvida entra nele
        return queue_doubt(conversation, doubt)


@transaction.atomic
def queue_doubt(conversation, doubt):
    """Junta a dúvida ao aviso aberto da conversa ou abre um.

    O pedido de ajuda sempre entra na fila, mesmo sobre uma resposta que o
    professor já tratou. A avaliação "não útil" não: ela não traz de volta
    uma dúvida que já esteve na fila.
    """
    alerts = list(
        TeacherAlert.objects.select_for_update().filter(
            conversation=conversation
        )
    )
    if doubt['reason'] != TeacherAlert.Reason.HELP_REQUEST:
        for alert in alerts:
            if doubt['message_id'] in doubt_ids(alert):
                return alert, False
    for alert in alerts:
        if alert.status == TeacherAlert.Status.OPEN:
            add_doubt(alert, doubt)
            return alert, False
    alert = TeacherAlert.objects.create(
        conversation=conversation,
        classroom=student_classroom(
            conversation.student, conversation.subject_id
        ),
        **doubt,
    )
    return alert, True


def alert_doubts(alert):
    """As dúvidas do aviso: a principal e, depois, as outras."""
    main = {field: getattr(alert, field) for field in DOUBT_FIELDS}
    return [main, *alert.other_doubts]


def doubt_ids(alert):
    """IDs das respostas do tutor que estão no aviso."""
    return {doubt['message_id'] for doubt in alert_doubts(alert)}


def add_doubt(alert, doubt):
    """Junta a dúvida ao aviso aberto, sem perder as que já estão nele.

    O pedido de ajuda vira a dúvida principal, a que aparece na fila: foi
    o aluno que chamou o professor. As dos outros gatilhos entram depois.
    """
    main, *others = alert_doubts(alert)
    if doubt['reason'] == TeacherAlert.Reason.HELP_REQUEST:
        others.append(main)
        for known in others:
            if known['message_id'] == doubt['message_id']:
                # Já estava no aviso: muda o motivo e guarda as notas
                others.remove(known)
                doubt = {**known, 'reason': doubt['reason']}
                break
        main = doubt
    else:
        others.append(doubt)
    for field in DOUBT_FIELDS:
        setattr(alert, field, main[field])
    alert.other_doubts = others
    alert.save(update_fields=[*DOUBT_FIELDS, 'other_doubts'])


def teacher_alerts(teacher):
    """Avisos das turmas do professor, dos mais novos para os mais antigos."""
    return TeacherAlert.objects.filter(
        classroom__teacher=teacher
    ).select_related('conversation__student', 'classroom__subject')


def alert_exchange(alert, viewer):
    """A troca de cada dúvida do aviso, com o comentário do aluno.

    Devolve a da dúvida principal, com as outras em others. O professor vê
    só essas trocas, não a conversa inteira. O acesso fica registrado, como
    na consulta das conversas pelo painel (LGPD).
    """
    conversation = alert.conversation
    comments = student_comments(alert)
    exchange, *others = [
        doubt_exchange(conversation, doubt, comments)
        for doubt in alert_doubts(alert)
    ]
    exchange['others'] = others
    exchange['teacher_reply'] = (
        get_message(conversation, alert.reply_message_id)
        if alert.reply_message_id
        else None
    )
    ConversationAccessLog.objects.create(
        conversation=conversation, viewer=viewer
    )
    return exchange


def doubt_exchange(conversation, doubt, comments):
    """A pergunta do aluno, a resposta do tutor e o comentário do aluno."""
    answer = get_message(conversation, doubt['message_id'])
    return {
        'reason': doubt['reason'],
        'question': question_before(conversation, answer) if answer else None,
        'answer': answer,
        'comment': comments.get(doubt['message_id'], ''),
    }


def student_comments(alert):
    """O comentário do aluno em cada resposta do tutor que está no aviso.

    Só há um por resposta, o mais recente. Se o aluno pediu ajuda de novo
    depois deste aviso, o comentário é do aviso novo.
    """
    message_ids = doubt_ids(alert)
    for newer in TeacherAlert.objects.filter(
        conversation=alert.conversation, created_at__gt=alert.created_at
    ):
        message_ids -= doubt_ids(newer)
    return dict(
        ReplyFeedback.objects.filter(message_id__in=message_ids).values_list(
            'message_id', 'comment'
        )
    )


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
