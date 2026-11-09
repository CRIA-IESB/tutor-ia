"""Geração de embeddings em API compatível com OpenAI.

O mesmo código serve para o Ollama (desenvolvimento), para o provedor em
nuvem (piloto) e para o vLLM (servidor próprio): basta trocar as variáveis
EMBEDDING_BASE_URL, EMBEDDING_MODEL e EMBEDDING_API_KEY.
"""

import httpx
from django.conf import settings


def embed_texts(texts):
    """Devolve um vetor para cada texto, na mesma ordem dos textos."""
    headers = {}
    if settings.EMBEDDING_API_KEY:
        headers['Authorization'] = f'Bearer {settings.EMBEDDING_API_KEY}'

    vectors = []
    batch_size = settings.EMBEDDING_BATCH_SIZE
    with httpx.Client(
        base_url=settings.EMBEDDING_BASE_URL, headers=headers, timeout=120
    ) as client:
        for start in range(0, len(texts), batch_size):
            response = client.post(
                '/embeddings',
                json={
                    'model': settings.EMBEDDING_MODEL,
                    'input': texts[start : start + batch_size],
                },
            )
            response.raise_for_status()
            # A API devolve cada vetor com o índice do texto de origem
            data = sorted(
                response.json()['data'], key=lambda item: item['index']
            )
            vectors.extend(item['embedding'] for item in data)
    return vectors
