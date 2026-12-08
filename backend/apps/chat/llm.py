"""Modelo de conversa (LLM) em API compatível com OpenAI.

O mesmo código serve para o Ollama (desenvolvimento e piloto) e para o
vLLM: basta trocar as variáveis LLM_BASE_URL, LLM_MODEL e LLM_API_KEY.
"""

from dataclasses import dataclass

import httpx
from django.conf import settings

# Corpo que não é JSON (ValueError) ou JSON sem o caminho até o texto
OUT_OF_FORMAT_ERRORS = (
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    AttributeError,
)


@dataclass(frozen=True)
class ChatCompletion:
    """Resposta do modelo e os tokens cobrados pela API."""

    text: str
    model: str
    input_tokens: int
    output_tokens: int


class InvalidCompletionError(Exception):
    """A API respondeu, mas sem o texto da resposta.

    Acontece quando o modelo gasta todos os tokens pensando, antes de
    escrever, ou quando o servidor devolve algo fora do formato da API.
    """


def complete_chat(messages, temperature, max_tokens):
    """Envia a conversa ao modelo e devolve a resposta com os tokens.

    Resposta sem texto é erro, e não uma resposta vazia: assim o tutor
    não grava a mensagem em branco nem gasta o crédito do aluno.
    """
    headers = {}
    if settings.LLM_API_KEY:
        headers['Authorization'] = f'Bearer {settings.LLM_API_KEY}'

    with httpx.Client(
        base_url=settings.LLM_BASE_URL,
        headers=headers,
        timeout=settings.LLM_TIMEOUT,
    ) as client:
        response = client.post(
            '/chat/completions',
            json={
                'model': settings.LLM_MODEL,
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
            },
        )
        response.raise_for_status()
    try:
        body = response.json()
        choice = body['choices'][0]
        text = (choice['message'].get('content') or '').strip()
    except OUT_OF_FORMAT_ERRORS as exc:
        raise InvalidCompletionError(
            'A resposta do modelo veio fora do formato esperado.'
        ) from exc
    if not text:
        reason = choice.get('finish_reason') or 'não informado'
        raise InvalidCompletionError(
            f'O modelo não escreveu a resposta (motivo do fim: {reason}).'
        )
    # Toda API compatível com OpenAI informa o uso; se faltar, conta zero
    usage = body.get('usage') or {}
    return ChatCompletion(
        text=text,
        model=body.get('model') or settings.LLM_MODEL,
        input_tokens=usage.get('prompt_tokens', 0),
        output_tokens=usage.get('completion_tokens', 0),
    )
