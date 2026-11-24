"""Modelo de conversa (LLM) em API compatível com OpenAI.

O mesmo código serve para o Ollama (desenvolvimento e piloto) e para o
vLLM: basta trocar as variáveis LLM_BASE_URL, LLM_MODEL e LLM_API_KEY.
"""

from dataclasses import dataclass

import httpx
from django.conf import settings


@dataclass(frozen=True)
class ChatCompletion:
    """Resposta do modelo e os tokens cobrados pela API."""

    text: str
    model: str
    input_tokens: int
    output_tokens: int


def complete_chat(messages, temperature, max_tokens):
    """Envia a conversa ao modelo e devolve a resposta com os tokens."""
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
    body = response.json()
    # Toda API compatível com OpenAI informa o uso; se faltar, conta zero
    usage = body.get('usage') or {}
    return ChatCompletion(
        text=body['choices'][0]['message']['content'].strip(),
        model=body.get('model') or settings.LLM_MODEL,
        input_tokens=usage.get('prompt_tokens', 0),
        output_tokens=usage.get('completion_tokens', 0),
    )
