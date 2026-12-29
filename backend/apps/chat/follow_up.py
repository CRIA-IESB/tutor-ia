"""Falas do aluno que continuam a conversa, em vez de abrir outro assunto.

No modo Socrático o aluno responde às perguntas do tutor com falas curtas
("não sei", "2000 N", "a loja"). Sozinhas, elas quase nunca chegam à nota
mínima de relevância e seriam recusadas por falta de fonte (S3-02). Aqui
se decide se a fala continua a conversa; se continua, a busca no material
usa também a troca anterior.

A nota da busca não separa os dois casos: juntar a troca anterior faz até
"Quem descobriu o Brasil?" passar da nota mínima. Por isso quem decide é o
modelo, numa chamada curta, só quando a fala seria recusada no meio da
conversa. A pergunta que abre a conversa segue recusada só pelo código.
"""

import logging
import re
from dataclasses import dataclass

from .llm import InvalidCompletionError, complete_chat
from .message_store import Author

logger = logging.getLogger(__name__)

NEW_TOPIC = 'NOVA'
# Cabe a palavra da resposta, com folga
MAX_TOKENS = 10

PROMPT = """\
Você classifica a fala de um aluno numa conversa com o tutor.
Responda só com uma palavra:
CONTINUA - a fala responde à pergunta do tutor (certa ou errada, mesmo \
curta), diz que não sabe, pede a resposta, dica, exemplo ou outra \
explicação, fala de um termo da matéria, ou só faz sentido junto da \
conversa.
NOVA - a fala é uma pergunta ou um pedido completo sobre outro assunto, \
fora da matéria, que se entende sem a conversa."""

# A matéria e a fala anterior do aluno dizem ao modelo do que se trata: sem
# elas, "execução de contrato" parecia assunto novo numa conversa de LGPD
SITUATION = """\
Matéria: {subject}
Antes, o aluno disse: {before}
Tutor: {tutor}
Aluno: {student}"""

# Exemplos (matéria, fala anterior do aluno, fala do tutor, fala do aluno,
# classificação), de assuntos que não são os das matérias de teste
EXAMPLES = [
    (
        'Ciências',
        'por que o gelo boia?',
        'O gelo é mais ou menos denso que a água?',
        'sei lá',
        'CONTINUA',
    ),
    (
        'Ciências',
        'o que é fotossíntese?',
        'Que gás a planta absorve?',
        'quem inventou o avião?',
        NEW_TOPIC,
    ),
    (
        'Geometria',
        'o que é um polígono?',
        'Quantos lados tem essa figura?',
        'ângulo reto',
        'CONTINUA',
    ),
    (
        'Literatura',
        'quem é o narrador?',
        'Quem narra o conto?',
        'faz uma música pra mim',
        NEW_TOPIC,
    ),
]

SENTENCE_END = re.compile(r'(?<=[.!?])\s+')
# Fala sem pergunta: basta o fim dela para classificar
TUTOR_TAIL = 300


@dataclass(frozen=True)
class Exchange:
    """Uma troca da conversa: o que o aluno disse e o que ouviu de volta."""

    student: str
    reply: str
    # Quem respondeu: o tutor ou, num aviso, o professor
    author: str


def previous_exchange(history):
    """A troca que a fala do aluno pode continuar, ou None.

    É a última fala do tutor ou do professor, com a do aluno que veio
    antes dela (vazia se não houver). Pula as recusas por falta de fonte e
    as respostas a "oi" e "obrigado" (gravadas com a lista de fontes vazia),
    que não puxam assunto.
    """
    for position in range(len(history) - 1, -1, -1):
        message = history[position]
        if message['author'] == Author.STUDENT or message.get('sources') == []:
            continue
        before = history[position - 1] if position else None
        asked = before is not None and before['author'] == Author.STUDENT
        return Exchange(
            student=before['content'] if asked else '',
            reply=message['content'],
            author=message['author'],
        )
    return None


def last_questions(text):
    """As duas últimas perguntas da fala do tutor, ou o fim dela.

    O tutor às vezes emenda duas ("Qual base legal se aplica? Por quê?"), e
    o aluno pode responder só à primeira.
    """
    questions = [
        sentence
        for sentence in SENTENCE_END.split(text.strip())
        if sentence.endswith('?')
    ]
    return ' '.join(questions[-2:]) or text[-TUTOR_TAIL:]


def pending_question(history):
    """A pergunta do tutor que o aluno está respondendo, ou vazio."""
    exchange = previous_exchange(history)
    if exchange is None or exchange.author != Author.TUTOR:
        return ''
    question = last_questions(exchange.reply)
    return question if question.endswith('?') else ''


def describe(subject, before, tutor, student):
    """A situação que o modelo classifica, em texto."""
    return SITUATION.format(
        subject=subject, before=before or '-', tutor=tutor, student=student
    )


def check_follow_up(subject, exchange, question):
    """Pergunta ao modelo se a fala continua a conversa.

    Devolve a decisão e a resposta do modelo, para registrar os tokens. Se
    o modelo não disser claramente que o assunto é novo, vale como
    continuação: recusar a resposta de um aluno é pior do que deixar o
    tutor tratar um desvio, e a fala ainda precisa de trecho do material.
    """
    messages = [{'role': 'system', 'content': PROMPT}]
    for *situation, label in EXAMPLES:
        messages.append({'role': 'user', 'content': describe(*situation)})
        messages.append({'role': 'assistant', 'content': label})
    content = describe(
        subject, exchange.student, last_questions(exchange.reply), question
    )
    messages.append({'role': 'user', 'content': content})
    try:
        completion = complete_chat(
            messages, temperature=0, max_tokens=MAX_TOKENS
        )
    except InvalidCompletionError as error:
        logger.warning('Classificação da fala sem resposta: %s', error)
        return True, None
    return not completion.text.upper().startswith(NEW_TOPIC), completion


def search_text(exchange, question):
    """Texto da busca de uma fala que continua a conversa."""
    parts = (exchange.student, exchange.reply, question)
    return '\n'.join(part for part in parts if part)
