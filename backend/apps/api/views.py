"""Rotas da API do aluno (S3-01). O contrato está em docs/api.md."""

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie

from apps.chat.conversations import (
    name_after_first_question,
    start_conversation,
)
from apps.chat.feedback import rate_reply
from apps.chat.message_store import get_message, list_messages
from apps.chat.models import Conversation, ReplyFeedback
from apps.chat.tutor import (
    CreditLimitReachedError,
    TutorUnavailableError,
    answer_question,
)
from apps.materials.classrooms import student_classroom, student_classrooms

from .responses import (
    InvalidRequestError,
    api_route,
    error,
    read_json,
    student_required,
    text_field,
)
from .serializers import (
    conversation_body,
    conversation_detail_body,
    credits_body,
    message_body,
    session_body,
    subject_body,
)

# Mensagens mais recentes que o histórico da conversa traz
HISTORY_LIMIT = 100


def not_found(message='Não encontrado.'):
    return error(404, 'not_found', message)


def own_conversation(student, conversation_id):
    """Conversa do aluno, ou None: a de outro aluno também não aparece."""
    return (
        Conversation.objects.select_related('subject')
        .filter(pk=conversation_id, student=student)
        .first()
    )


@api_route('GET')
@ensure_csrf_cookie
def session(request):
    """Quem está na sessão; cria o cookie csrftoken para o front."""
    return JsonResponse(session_body(request.user))


@api_route('POST')
def login_view(request):
    """Entrada de teste com usuário e senha (só com TUTOR_TEST_LOGIN)."""
    if not settings.TUTOR_TEST_LOGIN:
        return not_found()
    data = read_json(request)
    user = authenticate(
        request,
        username=text_field(data, 'username'),
        password=text_field(data, 'password'),
    )
    if user is None:
        return error(400, 'invalid_request', 'Usuário ou senha incorretos.')
    login(request, user)
    return JsonResponse(session_body(user))


@api_route('POST')
def logout_view(request):
    logout(request)
    return HttpResponse(status=204)


@api_route('GET')
@student_required
def credits(request):
    return JsonResponse(credits_body(request.user))


@api_route('GET')
@student_required
def subjects(request):
    """Matérias em que o aluno está matriculado."""
    return JsonResponse(
        [subject_body(c) for c in student_classrooms(request.user)],
        safe=False,
    )


@api_route('GET', 'POST')
@student_required
def subject_conversations(request, subject_id):
    """Lista as conversas do aluno na matéria (GET) ou abre uma (POST)."""
    if request.method == 'POST':
        return create_conversation(request, subject_id)
    if student_classroom(request.user, subject_id) is None:
        return not_found('Matéria não encontrada.')
    conversations = Conversation.objects.filter(
        student=request.user, subject_id=subject_id
    )
    return JsonResponse(
        [conversation_body(c) for c in conversations], safe=False
    )


def create_conversation(request, subject_id):
    data = read_json(request)
    try:
        conversation = start_conversation(
            request.user,
            subject_id,
            objective=text_field(data, 'objective'),
            mode=text_field(data, 'mode'),
        )
    except ValueError as exc:
        raise InvalidRequestError(str(exc)) from exc
    except ObjectDoesNotExist as exc:
        return not_found(str(exc))
    except PermissionDenied as exc:
        return error(403, 'forbidden', str(exc))
    body = conversation_body(conversation)
    body['messages'] = []
    return JsonResponse(body, status=201)


@api_route('GET')
@student_required
def conversation_detail(request, conversation_id):
    """Conversa do aluno com o histórico."""
    conversation = own_conversation(request.user, conversation_id)
    if conversation is None:
        return not_found('Conversa não encontrada.')
    messages = list_messages(conversation, limit=HISTORY_LIMIT)
    return JsonResponse(conversation_detail_body(conversation, messages))


@api_route('POST')
@student_required
def questions(request, conversation_id):
    """Pergunta ao tutor; volta a pergunta, a resposta e o saldo."""
    conversation = own_conversation(request.user, conversation_id)
    if conversation is None:
        return not_found('Conversa não encontrada.')
    question = read_json(request).get('question')
    if not isinstance(question, str):
        raise InvalidRequestError('Informe o campo question.')
    try:
        reply = answer_question(conversation, question)
    except ValueError as exc:
        raise InvalidRequestError(str(exc)) from exc
    except PermissionDenied as exc:
        return error(403, 'consent_required', str(exc))
    except CreditLimitReachedError as exc:
        return error(429, 'credit_limit_reached', str(exc))
    except TutorUnavailableError as exc:
        return error(503, 'tutor_unavailable', str(exc))

    name_after_first_question(conversation, question)
    # A pergunta é a mensagem do aluno gravada logo antes da resposta
    saved_question = list_messages(conversation, limit=2)[0]
    reply_body = message_body(get_message(conversation, reply.message_id))
    # Falso na recusa por falta de fonte no material (S3-02)
    reply_body['grounded'] = reply.grounded
    return JsonResponse(
        {
            'question': message_body(saved_question),
            'reply': reply_body,
            'credits': credits_body(request.user),
        },
        status=201,
    )


@api_route('PUT')
@student_required
def rating(request, conversation_id, message_id):
    """Avaliação do aluno (útil ou não útil) sobre uma resposta do tutor."""
    conversation = own_conversation(request.user, conversation_id)
    if conversation is None:
        return not_found('Conversa não encontrada.')
    value = read_json(request).get('rating')
    if value not in ReplyFeedback.Rating.values:
        raise InvalidRequestError(
            'A avaliação precisa ser useful ou not_useful.'
        )
    # Trocar a avaliação não pode apagar um pedido de ajuda já feito
    previous = ReplyFeedback.objects.filter(
        conversation=conversation, message_id=message_id
    ).first()
    try:
        feedback = rate_reply(
            conversation,
            message_id,
            rating=value,
            report_to_teacher=bool(previous and previous.report_to_teacher),
            comment=previous.comment if previous else '',
        )
    except ObjectDoesNotExist:
        return not_found('Resposta não encontrada.')
    return JsonResponse(
        {'message_id': feedback.message_id, 'rating': feedback.rating}
    )


@api_route('POST')
@student_required
def help_request(request, conversation_id, message_id):
    """Pedido de ajuda ao professor sobre uma resposta do tutor (S3-03).

    Abre um aviso na fila do professor, sem duplicar na mesma conversa. A
    avaliação que o aluno já tinha dado continua valendo.
    """
    conversation = own_conversation(request.user, conversation_id)
    if conversation is None:
        return not_found('Conversa não encontrada.')
    comment = read_json(request).get('comment', '')
    if not isinstance(comment, str):
        raise InvalidRequestError('O comentário precisa ser um texto.')
    previous = ReplyFeedback.objects.filter(
        conversation=conversation, message_id=message_id
    ).first()
    try:
        feedback = rate_reply(
            conversation,
            message_id,
            rating=previous.rating if previous else '',
            report_to_teacher=True,
            comment=comment,
        )
    except ValueError as exc:
        raise InvalidRequestError(str(exc)) from exc
    except ObjectDoesNotExist:
        return not_found('Resposta não encontrada.')
    return JsonResponse(
        {
            'message_id': feedback.message_id,
            'rating': feedback.rating or None,
            'help_requested': True,
        },
        status=201,
    )
