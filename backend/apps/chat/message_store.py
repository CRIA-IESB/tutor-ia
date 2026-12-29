"""Mensagens das conversas, guardadas no MongoDB.

Decisão do kick-off: logs de conversa em banco não relacional, com descarte
automático após o prazo de retenção (MESSAGE_RETENTION_DAYS).
"""

from collections import defaultdict
from datetime import timedelta
from functools import lru_cache

from bson import ObjectId
from bson.errors import InvalidId
from django.conf import settings
from django.db import models
from django.utils import timezone
from pymongo import ASCENDING, DESCENDING, MongoClient

from .models import Conversation

COLLECTION_NAME = 'chat_messages'
# Nome que o MongoDB dá ao índice TTL de created_at
RETENTION_INDEX = 'created_at_1'


class Author(models.TextChoices):
    STUDENT = 'student', 'Aluno'
    TUTOR = 'tutor', 'Tutor'
    # Resposta do professor a um aviso (S3-03), no histórico do aluno
    TEACHER = 'teacher', 'Professor'


class InputType(models.TextChoices):
    TEXT = 'text', 'Texto'
    # Pergunta falada: guardamos só o texto transcrito, nunca o áudio
    AUDIO = 'audio', 'Áudio'


@lru_cache(maxsize=1)
def get_collection():
    """Conecta ao MongoDB uma vez por processo e garante os índices."""
    client = MongoClient(
        host=settings.MONGO_HOST,
        port=settings.MONGO_PORT,
        username=settings.MONGO_USER,
        password=settings.MONGO_PASSWORD,
        authSource='admin',
        tz_aware=True,
    )
    collection = client[settings.MONGO_DATABASE][COLLECTION_NAME]
    collection.create_index(
        [('conversation_id', ASCENDING), ('created_at', ASCENDING)]
    )
    # Contagem das perguntas do aluno no dia (limite diário do tutor)
    collection.create_index(
        [
            ('student_id', ASCENDING),
            ('author', ASCENDING),
            ('created_at', ASCENDING),
        ]
    )
    retention = timedelta(days=settings.MESSAGE_RETENTION_DAYS)
    ensure_retention(collection, int(retention.total_seconds()))
    return collection


def ensure_retention(collection, seconds):
    """Garante o índice TTL que apaga as mensagens mais antigas que o prazo.

    Se o prazo (MESSAGE_RETENTION_DAYS) mudou, ajusta o índice que já
    existe: o create_index recusa o mesmo índice com outro prazo, e o chat
    inteiro pararia na primeira mensagem.
    """
    current = collection.index_information().get(RETENTION_INDEX)
    if current is None:
        collection.create_index('created_at', expireAfterSeconds=seconds)
    elif current.get('expireAfterSeconds') != seconds:
        collection.database.command(
            'collMod',
            collection.name,
            index={'name': RETENTION_INDEX, 'expireAfterSeconds': seconds},
        )


def add_message(
    conversation,
    author,
    content,
    input_type=InputType.TEXT,
    sources=None,
    uses_credit=True,
):
    """Grava uma mensagem na conversa e atualiza a data da conversa.

    As respostas do tutor guardam em sources os trechos dos materiais
    usados para responder (B04). Pergunta gravada com uses_credit=False
    (a recusa por falta de fonte, conforme a configuração) não entra na
    conta dos créditos.
    """
    if author not in Author.values:
        raise ValueError(f'Autor de mensagem inválido: {author}')
    if input_type not in InputType.values:
        raise ValueError(f'Tipo de entrada inválido: {input_type}')

    now = timezone.now()
    document = {
        'conversation_id': conversation.pk,
        # Aluno e matéria repetidos na mensagem para consultas do
        # refinamento e para atender pedidos de exclusão (LGPD)
        'student_id': conversation.student_id,
        'subject_id': conversation.subject_id,
        'author': author,
        'content': content,
        'input_type': input_type,
        'created_at': now,
    }
    if sources is not None:
        document['sources'] = sources
    if not uses_credit:
        document['uses_credit'] = False
    result = get_collection().insert_one(document)
    # update() não dispara o auto_now, por isso a data vai explícita
    Conversation.objects.filter(pk=conversation.pk).update(updated_at=now)
    return result.inserted_id


def list_messages(conversation, limit=100):
    """Retorna as últimas mensagens da conversa, em ordem cronológica.

    Cada mensagem traz o seu ID em texto no campo id (usado para avaliar
    as respostas do tutor).
    """
    cursor = (
        get_collection()
        .find({'conversation_id': conversation.pk})
        .sort([('created_at', DESCENDING), ('_id', DESCENDING)])
        .limit(limit)
    )
    return [with_text_id(message) for message in reversed(list(cursor))]


def count_student_questions(student_id, since):
    """Conta as perguntas do aluno, em todas as conversas, desde a data.

    Não conta as gravadas sem gastar crédito (ver add_message).
    """
    return get_collection().count_documents(
        {
            'student_id': student_id,
            'author': Author.STUDENT,
            'created_at': {'$gte': since},
            'uses_credit': {'$ne': False},
        }
    )


def get_message(conversation, message_id):
    """Retorna a mensagem da conversa com esse ID, ou None se não houver."""
    try:
        object_id = ObjectId(message_id)
    except (InvalidId, TypeError):
        return None
    message = get_collection().find_one(
        {'_id': object_id, 'conversation_id': conversation.pk}
    )
    return with_text_id(message) if message else None


def question_before(conversation, message):
    """A pergunta do aluno que veio logo antes da mensagem, ou None."""
    question = (
        get_collection()
        .find(
            {
                'conversation_id': conversation.pk,
                'author': Author.STUDENT,
                'created_at': {'$lte': message['created_at']},
                '_id': {'$lt': ObjectId(message['id'])},
            }
        )
        .sort([('created_at', DESCENDING), ('_id', DESCENDING)])
        .limit(1)
    )
    found = next(iter(question), None)
    return with_text_id(found) if found else None


def questions_before(message_ids):
    """O texto da pergunta antes de cada resposta: {ID: pergunta}.

    É o question_before() da fila do professor, que precisa de muitas de
    uma vez. Fica de fora a mensagem que passou do prazo de retenção.
    """
    collection = get_collection()
    replies = list(
        collection.find(
            {'_id': {'$in': [ObjectId(value) for value in message_ids]}},
            {'conversation_id': True, 'created_at': True},
        )
    )
    asked = defaultdict(list)
    for question in collection.find(
        {
            'conversation_id': {
                '$in': list({reply['conversation_id'] for reply in replies})
            },
            'author': Author.STUDENT,
        },
        {'conversation_id': True, 'created_at': True, 'content': True},
    ).sort([('created_at', DESCENDING), ('_id', DESCENDING)]):
        asked[question['conversation_id']].append(question)

    questions = {}
    for reply in replies:
        for question in asked[reply['conversation_id']]:
            if (
                question['created_at'] <= reply['created_at']
                and question['_id'] < reply['_id']
            ):
                questions[str(reply['_id'])] = question['content']
                break
    return questions


def with_text_id(message):
    """Troca o _id do MongoDB pelo campo id, em texto."""
    message['id'] = str(message.pop('_id'))
    return message
