"""Regras comuns das rotas da API: JSON, formato dos erros e perfis."""

import json
from functools import wraps

from django.http import JsonResponse
from django.utils import timezone
from django.views.csrf import csrf_failure as default_csrf_failure

from apps.accounts.profiles import ADMIN_GROUP, STUDENT_GROUP, TEACHER_GROUP

# Perfis como a API os devolve
STUDENT = 'student'
TEACHER = 'teacher'
ADMIN = 'admin'


class InvalidRequestError(Exception):
    """O corpo da requisição falta ou tem um campo inválido (HTTP 400)."""


def error(status, code, message):
    """Erro no formato único da API, com a mensagem pronta para a tela."""
    return JsonResponse(
        {'error': {'code': code, 'message': message}}, status=status
    )


def read_json(request):
    """Lê o corpo JSON da requisição, que precisa ser um objeto."""
    try:
        data = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InvalidRequestError(
            'O corpo da requisição não é um JSON válido.'
        ) from exc
    if not isinstance(data, dict):
        raise InvalidRequestError(
            'O corpo da requisição precisa ser um objeto JSON.'
        )
    return data


def text_field(data, name):
    """Campo de texto obrigatório do corpo, sem mexer no valor."""
    value = data.get(name)
    if not isinstance(value, str) or not value.strip():
        raise InvalidRequestError(f'Informe o campo {name}.')
    return value


def user_role(user):
    """Perfil do usuário na API: admin, teacher, student ou None."""
    groups = set(user.groups.values_list('name', flat=True))
    if user.is_superuser or ADMIN_GROUP in groups:
        return ADMIN
    if TEACHER_GROUP in groups:
        return TEACHER
    if STUDENT_GROUP in groups:
        return STUDENT
    return None


def api_route(*methods):
    """Rota da API: aceita só esses métodos e responde o corpo inválido."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                response = error(
                    405,
                    'method_not_allowed',
                    'Método não permitido nesta rota.',
                )
                response['Allow'] = ', '.join(methods)
                return response
            try:
                return view(request, *args, **kwargs)
            except InvalidRequestError as exc:
                return error(400, 'invalid_request', str(exc))

        return wrapper

    return decorator


def student_required(view):
    """Só o aluno com sessão usa a rota: 401 sem sessão, 403 outro perfil."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return error(
                401, 'not_authenticated', 'Entre de novo para continuar.'
            )
        if user_role(request.user) != STUDENT:
            return error(403, 'forbidden', 'Esta área é só para alunos.')
        return view(request, *args, **kwargs)

    return wrapper


def teacher_required(view):
    """Só o professor com sessão usa a rota: 401 sem sessão, 403 outro.

    Vale o grupo Professor mesmo para quem acumula outro perfil.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return error(
                401, 'not_authenticated', 'Entre de novo para continuar.'
            )
        if not request.user.groups.filter(name=TEACHER_GROUP).exists():
            return error(403, 'forbidden', 'Esta área é só para professores.')
        return view(request, *args, **kwargs)

    return wrapper


def csrf_failure(request, reason=''):
    """Falha de CSRF: nas rotas da API, volta no formato de erro dela."""
    if request.path.startswith('/api/'):
        return error(
            403,
            'csrf_failed',
            'A sessão expirou. Recarregue a página e tente de novo.',
        )
    return default_csrf_failure(request, reason=reason)


def iso(value):
    """Data em ISO 8601, no fuso de Brasília."""
    return timezone.localtime(value).isoformat(timespec='seconds')
