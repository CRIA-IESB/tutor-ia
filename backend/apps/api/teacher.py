"""Rotas do professor: a fila de dúvidas da turma (S3-03).

O professor vê os avisos das turmas dele, abre a troca que gerou cada
um (o acesso fica registrado), responde ao aluno ou marca como
resolvido. O contrato está em docs/api.md.
"""

from django.http import JsonResponse

from apps.chat.alerts import (
    AlertClosedError,
    alert_exchange,
    reply_to_alert,
    resolve_alert,
    teacher_alerts,
)
from apps.chat.message_store import questions_before
from apps.chat.models import TeacherAlert

from .responses import (
    InvalidRequestError,
    api_route,
    error,
    read_json,
    teacher_required,
    text_field,
)
from .serializers import alert_body, alert_detail_body

# Avisos mais recentes que a fila traz de uma vez
QUEUE_LIMIT = 200


def own_alert(teacher, alert_id):
    """Aviso de uma turma do professor, ou None: o de outra não aparece."""
    return teacher_alerts(teacher).filter(pk=alert_id).first()


def alert_not_found():
    return error(404, 'not_found', 'Aviso não encontrado.')


@api_route('GET')
@teacher_required
def alerts(request):
    """Fila de avisos; ?status=open traz só os novos."""
    queue = teacher_alerts(request.user)
    status = request.GET.get('status')
    if status:
        if status not in TeacherAlert.Status.values:
            raise InvalidRequestError(
                'status precisa ser open, replied ou resolved.'
            )
        queue = queue.filter(status=status)
    queue = list(queue[:QUEUE_LIMIT])
    questions = questions_before([alert.message_id for alert in queue])
    return JsonResponse(
        [
            alert_body(alert, questions.get(alert.message_id, ''))
            for alert in queue
        ],
        safe=False,
    )


@api_route('GET')
@teacher_required
def alert_detail(request, alert_id):
    """O aviso com a pergunta, a resposta do tutor e o comentário."""
    alert = own_alert(request.user, alert_id)
    if alert is None:
        return alert_not_found()
    exchange = alert_exchange(alert, request.user)
    return JsonResponse(alert_detail_body(alert, exchange))


@api_route('POST')
@teacher_required
def alert_reply(request, alert_id):
    """Resposta do professor: entra no histórico do aluno como dele."""
    alert = own_alert(request.user, alert_id)
    if alert is None:
        return alert_not_found()
    text = text_field(read_json(request), 'text')
    try:
        reply_to_alert(alert, request.user, text)
    except ValueError as exc:
        raise InvalidRequestError(str(exc)) from exc
    except AlertClosedError as exc:
        return error(409, 'alert_closed', str(exc))
    alert.refresh_from_db()
    exchange = alert_exchange(alert, request.user)
    return JsonResponse(alert_detail_body(alert, exchange), status=201)


@api_route('POST')
@teacher_required
def alert_resolve(request, alert_id):
    """Marca o aviso como resolvido, sem resposta ao aluno."""
    alert = own_alert(request.user, alert_id)
    if alert is None:
        return alert_not_found()
    try:
        resolve_alert(alert, request.user)
    except AlertClosedError as exc:
        return error(409, 'alert_closed', str(exc))
    alert.refresh_from_db()
    questions = questions_before([alert.message_id])
    return JsonResponse(alert_body(alert, questions.get(alert.message_id, '')))
