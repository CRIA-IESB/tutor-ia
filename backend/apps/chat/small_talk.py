"""Saudação, agradecimento e despedida: o tutor responde sem buscar fonte.

"Oi" não tem nada a ver com o material, então a busca o recusava por falta
de fonte (S3-02) e abria um aviso ao professor.

A resposta é um texto fixo, sem chamar o modelo. Só vale para a mensagem
que é inteira de cortesia: "oi, o que é mediana?" segue como pergunta.
"""

import re
import unicodedata
from enum import Enum


class SmallTalk(Enum):
    GREETING = 'greeting'
    THANKS = 'thanks'
    GOODBYE = 'goodbye'


# Expressões como simplify() as deixa: sem acento, em minúsculas e sem letra
# repetida ("oiii" vira "oi", e "professor", "profesor")
PHRASES = {
    SmallTalk.GREETING: (
        'oi|oie|ola|opa|hey|hi|helo|e ai|eai|bom dia|boa tarde|boa noite'
    ),
    SmallTalk.THANKS: (
        '(?:muito )?(?:obrigad[oa]|brigad[oa])|obg|valeu|vlw|agradeco'
    ),
    SmallTalk.GOODBYE: (
        'tchau|xau|ate(?: (?:mais|logo|amanha|a proxima|breve))?|falou|flw'
    ),
}
# Acompanham a cortesia. Sozinhas só contam quando abrem a conversa: no meio
# dela, "tudo bem" e "beleza" podem ser a resposta do aluno ao tutor
FILLERS = (
    'tudo (?:bem|bom)|td (?:bem|bom)|beleza|blz|como vai|com voce|com vc'
    '|como (?:voce|vc) esta|e voce|e vc|tutor|profesora?|prof|pesoal|gente'
    '|por tudo|pela ajuda|mesmo|entendi'
)
EVERY_PHRASE = '|'.join([*PHRASES.values(), FILLERS])
ONLY_SMALL_TALK = re.compile(f'(?:(?:{EVERY_PHRASE})(?: |$))+')

REPLIES = {
    SmallTalk.GREETING: (
        'Olá! Sou o tutor de {subject}. Qual assunto da matéria você quer '
        'estudar?'
    ),
    SmallTalk.THANKS: (
        'De nada! Quando tiver outra dúvida de {subject}, é só mandar.'
    ),
    SmallTalk.GOODBYE: (
        'Até mais! Quando quiser continuar, é só mandar a sua dúvida de '
        '{subject}.'
    ),
}
# Saudação no meio da conversa: o tutor retoma a pergunta que ficou aberta
RESUME_REPLY = 'Olá! Vamos continuar de onde paramos: {question}'


def small_talk_kind(text, opening=False):
    """O tipo de cortesia da mensagem, ou None se ela tem outro conteúdo.

    Com mais de um tipo ("obrigado, tchau"), vale o último que o aluno
    escreveu. opening diz que a mensagem abre a conversa: aí "tudo bem?"
    sozinho também é saudação.
    """
    text = simplify(text)
    if not ONLY_SMALL_TALK.fullmatch(text):
        return None
    last = {
        kind: max(
            (m.end() for m in re.finditer(rf'\b(?:{phrases})\b', text)),
            default=0,
        )
        for kind, phrases in PHRASES.items()
    }
    kind = max(last, key=last.get)
    if last[kind]:
        return kind
    return SmallTalk.GREETING if opening else None


def simplify(text):
    """Só letras minúsculas, sem acento, sem repetição e sem pontuação."""
    text = unicodedata.normalize('NFKD', text.lower())
    text = ''.join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r'([a-z])\1+', r'\1', text)
    # Número e sinal de conta não são cortesia: ficam, para não casar
    text = re.sub(r'[^\w+\-*/=%<>]|_', ' ', text)
    return ' '.join(text.split())


def small_talk_reply(kind, subject, pending_question=''):
    """O texto da resposta à cortesia."""
    if kind is SmallTalk.GREETING and pending_question:
        return RESUME_REPLY.format(question=pending_question)
    return REPLIES[kind].format(subject=subject)
