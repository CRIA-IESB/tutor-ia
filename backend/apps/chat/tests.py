from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.materials.models import Subject

from .message_store import (
    Author,
    InputType,
    add_message,
    get_collection,
    list_messages,
)
from .models import Conversation

# Banco separado no MongoDB, apagado ao fim dos testes
TEST_MONGO_DATABASE = 'tutor_test'


@override_settings(MONGO_DATABASE=TEST_MONGO_DATABASE)
class MessageStoreTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        get_collection.cache_clear()

    @classmethod
    def tearDownClass(cls):
        get_collection().database.client.drop_database(TEST_MONGO_DATABASE)
        get_collection.cache_clear()
        super().tearDownClass()

    def setUp(self):
        get_collection().delete_many({})
        student = User.objects.create(username='aluno')
        subject = Subject.objects.create(code='FIS101', name='Física I')
        self.conversation = Conversation.objects.create(
            student=student, subject=subject
        )

    def test_messages_are_listed_in_order(self):
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        add_message(self.conversation, Author.TUTOR, 'Vamos por partes.')
        messages = list_messages(self.conversation)
        self.assertEqual(
            [m['author'] for m in messages], [Author.STUDENT, Author.TUTOR]
        )
        self.assertEqual(messages[0]['content'], 'O que é inércia?')

    def test_list_returns_latest_messages(self):
        """Com limite, vêm as mensagens mais recentes, em ordem."""
        for text in ['primeira', 'segunda', 'terceira']:
            add_message(self.conversation, Author.STUDENT, text)
        messages = list_messages(self.conversation, limit=2)
        self.assertEqual(
            [m['content'] for m in messages], ['segunda', 'terceira']
        )

    def test_audio_question_keeps_only_text(self):
        add_message(
            self.conversation,
            Author.STUDENT,
            'Pergunta transcrita',
            InputType.AUDIO,
        )
        message = list_messages(self.conversation)[0]
        self.assertEqual(message['input_type'], InputType.AUDIO)
        self.assertEqual(message['content'], 'Pergunta transcrita')

    def test_invalid_author_is_rejected(self):
        with self.assertRaises(ValueError):
            add_message(self.conversation, 'professor', 'Olá')

    def test_adding_message_updates_conversation(self):
        before = self.conversation.updated_at
        add_message(self.conversation, Author.STUDENT, 'Olá')
        self.conversation.refresh_from_db()
        self.assertGreater(self.conversation.updated_at, before)
