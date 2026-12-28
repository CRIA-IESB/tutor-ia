"""Divisão do texto dos materiais em trechos para o RAG.

Cada trecho fica com um assunto só: um slide, ou um título com o texto
dele. Um trecho grande, com vários assuntos, dá nota de relevância baixa
para todos eles, e o tutor recusa pergunta que está no material.
"""

import re

# Cerca de 175 tokens por trecho (1 token ≈ 4 caracteres em português)
CHUNK_SIZE = 700
# Sobreposição entre trechos vizinhos, para não perder o contexto no corte
CHUNK_OVERLAP = 100

BLANK_LINE = re.compile(r'\n\s*\n')
# O MarkItDown marca o começo de cada slide assim
SLIDE_MARKER = re.compile(r'<!-- Slide number: \d+ -->')
PAGE_BREAK = '\f'
CODE_FENCE = '```'
HEADING = re.compile(r'#{1,6} \S')
# Título sem marcação, como sai do PDF: "Medidas de dispersão", "2.1 Moda"
PLAIN_TITLE = re.compile(r'(\d+(\.\d+)*\.? +)?[^\W\d_]')
MAX_TITLE_LENGTH = 80


def split_into_chunks(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Divide o texto em trechos de até `size` caracteres.

    Um trecho nunca junta duas seções (ver split_into_sections). A seção
    maior que o limite vira vários trechos, e cada um começa com o fim do
    anterior (até `overlap` caracteres), para manter o contexto.
    """
    if overlap >= size:
        raise ValueError('A sobreposição precisa ser menor que o trecho.')
    return [
        chunk
        for section in split_into_sections(text)
        for chunk in split_section(section, size, overlap)
    ]


def split_into_sections(text):
    """Separa o texto por slide ou, se não houver slides, por título.

    Títulos seguidos, sem texto entre eles, ficam na mesma seção. Texto sem
    nenhum título é uma seção só.
    """
    if SLIDE_MARKER.search(text):
        slides = SLIDE_MARKER.split(text)
        return [slide.strip() for slide in slides if slide.strip()]

    sections = [[]]
    has_body = False
    in_code = False
    # A quebra de página do PDF vem colada no começo da página seguinte
    text = text.replace(PAGE_BREAK, '\n\n')
    for block in BLANK_LINE.split(text):
        if not block.strip():
            continue
        title = not in_code and is_title(block)
        if block.count(CODE_FENCE) % 2:
            in_code = not in_code
        if title and has_body:
            sections.append([])
            has_body = False
        # O texto pode vir logo abaixo do título, sem linha em branco
        if not title or '\n' in block.strip():
            has_body = True
        sections[-1].append(block)
    return ['\n\n'.join(blocks).strip() for blocks in sections if blocks]


def is_title(block):
    """Diz se o bloco começa uma seção: título marcado ou linha curta.

    O PDF e o Word sem estilos não marcam os títulos: vale a linha curta,
    sozinha, que começa com maiúscula e não termina como frase. Código e
    itens de lista ficam de fora.
    """
    if HEADING.match(block):
        return True
    # Título em negrito no Word vira **Título**
    line = block.rstrip().strip('*')
    match = PLAIN_TITLE.match(line)
    return (
        match is not None
        and line[match.end() - 1].isupper()
        and '\n' not in line
        and len(line) <= MAX_TITLE_LENGTH
        and line[-1] not in '.:;,!?'
    )


def split_section(text, size, overlap):
    """Divide uma seção em trechos, todos com o título dela no começo.

    Sem o título, o segundo trecho de uma lista longa não diz do que ela
    trata, e o título podia sobrar sozinho num trecho.
    """
    if len(text) <= size:
        return [text]
    blocks = BLANK_LINE.split(text)
    titles = []
    while len(blocks) > 1 and is_title(blocks[0]) and '\n' not in blocks[0]:
        titles.append(blocks.pop(0))
    heading = '\n\n'.join(titles)
    room = size - len(heading) - 2
    # Título grande demais para repetir: a seção é dividida como está
    if not heading or room < size // 2 or room <= overlap:
        return pack_paragraphs(text, size, overlap)
    body = '\n\n'.join(blocks)
    return [
        f'{heading}\n\n{part}' for part in pack_paragraphs(body, room, overlap)
    ]


def pack_paragraphs(text, size, overlap):
    """Junta os parágrafos em trechos de até `size` caracteres.

    Corta de preferência entre parágrafos; parágrafos maiores que o limite
    são quebrados entre palavras.
    """
    pieces = []
    for paragraph in BLANK_LINE.split(text):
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
