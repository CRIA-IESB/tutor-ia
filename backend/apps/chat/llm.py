"""Modelo de conversa (LLM) em API compatível com OpenAI.

O mesmo código serve para o Ollama (desenvolvimento e piloto) e para o
vLLM: basta trocar as variáveis LLM_BASE_URL, LLM_MODEL e LLM_API_KEY.
"""

import httpx
from django.conf import settings


def complete_chat(messages, temperature, max_tokens):
    """Envia a conversa ao modelo e devolve o texto da resposta."""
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
    return response.json()['choices'][0]['message']['content'].strip()
