"""Serve as telas da pasta frontend/ no mesmo endereço da API.

Com a mesma origem, o cookie de sessão e o de CSRF valem para as
chamadas da API sem CORS (ver docs/api.md). A raiz abre o index.html, e
uma pasta abre o index.html dela: /professor/ é frontend/professor/
index.html. Os arquivos saem como estão, sem passar por template.

Serve bem o Docker local e os testes. No piloto, quem entrega os arquivos
pode ser o servidor web na frente do Django; a decisão fica para o
documento de implantação.
"""

from pathlib import Path

from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import Http404, HttpResponseRedirect
from django.utils._os import safe_join
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe
from django.views.static import serve

INDEX = 'index.html'


@require_safe
@ensure_csrf_cookie
def page(request, path=''):
    """Arquivo do front pelo caminho da URL; pasta abre o index.html."""
    root = Path(settings.FRONTEND_DIR)
    try:
        target = Path(safe_join(root, path))
    except SuspiciousFileOperation as exc:
        # Caminho que sai da pasta do front, como ../
        raise Http404('Arquivo não encontrado.') from exc
    if target.is_dir():
        # Sem a barra no fim, os links relativos da página quebram
        if path and not path.endswith('/'):
            return HttpResponseRedirect(f'/{path}/')
        path = f'{path}{INDEX}'
    return serve(request, path, document_root=root)
