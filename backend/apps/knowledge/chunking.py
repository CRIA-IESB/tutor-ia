"""Divisão do texto dos materiais em trechos para o RAG."""

import re

# Cerca de 500 tokens por trecho (1 token ≈ 4 caracteres em português)
CHUNK_SIZE = 2000
# Sobreposição entre trechos vizinhos, para não perder o contexto no corte
CHUNK_OVERLAP = 200


def split_into_chunks(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Divide o texto em trechos de até `size` caracteres.

    Corta de preferência entre parágrafos; parágrafos maiores que o limite
    são quebrados entre palavras. Cada trecho começa com o fim do anterior
    (até `overlap` caracteres), para manter o contexto.
    """
    if overlap >= size:
        raise ValueError('A sobreposição precisa ser menor que o trecho.')

    pieces = []
    for paragraph in re.split(r'\n\s*\n', text):
        paragraph = paragraph.strip()
        while len(paragraph) > size:
            cut = paragraph.rfind(' ', 0, size)
            if cut <= 0:
                cut = size
            pieces.append(paragraph[:cut].strip())
            paragraph = paragraph[cut:].strip()
        if paragraph:
            pieces.append(paragraph)

    chunks = []
    current = ''
    for piece in pieces:
        candidate = f'{current}\n\n{piece}' if current else piece
        if len(candidate) <= size:
            current = candidate
            continue
        chunks.append(current)
        # A sobreposição começa numa palavra inteira
        tail = current[-overlap:] if overlap else ''
        if ' ' in tail:
            tail = tail[tail.index(' ') + 1 :]
        current = f'{tail}\n\n{piece}' if tail else piece
        if len(current) > size:
            current = piece
    if current:
        chunks.append(current)
    return chunks
