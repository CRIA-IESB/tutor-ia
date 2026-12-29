import json
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import httpx
from django.conf import settings
from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.core.management import call_command
from django.db import IntegrityError, connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Consent, User
from apps.accounts.profiles import ADMIN_GROUP
from apps.materials.models import Classroom, Enrollment, Material, Subject

from .alerts import (
    AlertClosedError,
    alert_exchange,
    open_alert,
    queue_doubt,
    reply_to_alert,
    resolve_alert,
)
from .exam_practice import (
    ExamPracticeError,
    parse_topics,
    start_exam_practice,
)
from .feedback import rate_reply
from .follow_up import last_questions, previous_exchange
from .llm import ChatCompletion, InvalidCompletionError, complete_chat
from .message_store import (
    RETENTION_INDEX,
    Author,
    InputType,
    add_message,
    get_collection,
    list_messages,
)
from .models import (
    Conversation,
    ConversationAccessLog,
    InteractionUsage,
    ReplyFeedback,
    StudyObjective,
    TeacherAlert,
)
from .small_talk import SmallTalk, small_talk_kind
from .tutor import (
    CONTEXT_CHUNKS,
    HISTORY_MESSAGES,
    MAX_QUESTION_LENGTH,
    MODE_CHECKLISTS,
    MODE_RULES,
    NO_SOURCE_REPLY,
    SOCRATIC_CHECKLIST,
    SOCRATIC_RULES,
    TEACHER_PREFIX,
    CreditLimitReachedError,
    TutorUnavailableError,
    answer_question,
    build_messages,
    credit_period_start,
    own_words,
    remaining_credits,
)

# Banco separado no MongoDB, apagado ao fim dos testes
TEST_MONGO_DATABASE = 'tutor_test'


@override_settings(MONGO_DATABASE=TEST_MONGO_DATABASE)
class MongoTestCase(TestCase):
    """Base dos testes que usam o MongoDB: banco próprio e uma conversa."""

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


class MessageStoreTests(MongoTestCase):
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

    def test_changing_retention_adjusts_the_index(self):
        """Mudar MESSAGE_RETENTION_DAYS não derruba o chat."""

        def retention_seconds():
            indexes = get_collection().index_information()
            return indexes[RETENTION_INDEX]['expireAfterSeconds']

        default = retention_seconds()
        self.addCleanup(get_collection.cache_clear)
        with override_settings(MESSAGE_RETENTION_DAYS=30):
            get_collection.cache_clear()
            add_message(self.conversation, Author.STUDENT, 'Olá')
            self.assertEqual(retention_seconds(), 30 * 24 * 60 * 60)
        get_collection.cache_clear()
        self.assertEqual(retention_seconds(), default)


class ReplyFeedbackTests(MongoTestCase):
    """Avaliação das respostas do tutor pelo aluno."""

    def setUp(self):
        super().setUp()
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        self.reply_id = str(
            add_message(self.conversation, Author.TUTOR, 'Vamos por partes.')
        )

    def test_rating_is_saved_and_linked_to_the_reply(self):
        rate_reply(
            self.conversation, self.reply_id, ReplyFeedback.Rating.USEFUL
        )
        feedback = ReplyFeedback.objects.get()
        self.assertEqual(feedback.message_id, self.reply_id)
        self.assertEqual(feedback.conversation, self.conversation)
        self.assertEqual(feedback.rating, ReplyFeedback.Rating.USEFUL)
        self.assertFalse(feedback.report_to_teacher)

    def test_rating_again_replaces_the_previous_one(self):
        rate_reply(
            self.conversation, self.reply_id, ReplyFeedback.Rating.USEFUL
        )
        rate_reply(
            self.conversation,
            self.reply_id,
            ReplyFeedback.Rating.NOT_USEFUL,
            report_to_teacher=True,
            comment='  A fórmula está diferente da aula. ',
        )
        feedback = ReplyFeedback.objects.get()
        self.assertEqual(feedback.rating, ReplyFeedback.Rating.NOT_USEFUL)
        self.assertTrue(feedback.report_to_teacher)
        self.assertEqual(feedback.comment, 'A fórmula está diferente da aula.')

    def test_student_can_ask_for_help_without_rating(self):
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        self.assertTrue(ReplyFeedback.objects.get().report_to_teacher)

    def test_feedback_needs_rating_or_report(self):
        for rating in ['', 'otima']:
            with self.subTest(rating=rating):
                with self.assertRaises(ValueError):
                    rate_reply(self.conversation, self.reply_id, rating)
        self.assertFalse(ReplyFeedback.objects.exists())

    def test_only_tutor_replies_of_the_conversation_can_be_rated(self):
        question_id = list_messages(self.conversation)[0]['id']
        other = Conversation.objects.create(
            student=self.conversation.student,
            subject=self.conversation.subject,
        )
        cases = [
            (self.conversation, question_id),
            (self.conversation, 'nao-e-um-id'),
            (other, self.reply_id),
        ]
        for conversation, message_id in cases:
            with self.subTest(message_id=message_id):
                with self.assertRaises(ObjectDoesNotExist):
                    rate_reply(
                        conversation, message_id, ReplyFeedback.Rating.USEFUL
                    )
        self.assertFalse(ReplyFeedback.objects.exists())


class ConversationAdminTests(MongoTestCase):
    """Painel de conversas: leitura pelo administrador e rastro de acesso."""

    def setUp(self):
        super().setUp()
        self.admin = User.objects.create(username='adm', is_staff=True)
        self.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.url = reverse(
            'admin:chat_conversation_change', args=[self.conversation.pk]
        )

    def test_opening_conversation_records_access(self):
        add_message(self.conversation, Author.STUDENT, 'Dúvida sobre a lista')
        self.client.force_login(self.admin)
        response = self.client.get(self.url)
        self.assertContains(response, 'Dúvida sobre a lista')
        log = ConversationAccessLog.objects.get()
        self.assertEqual(log.viewer, self.admin)
        self.assertEqual(log.conversation, self.conversation)

    def test_user_without_permission_is_denied_and_not_logged(self):
        outsider = User.objects.create(username='sem_permissao', is_staff=True)
        self.client.force_login(outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(ConversationAccessLog.objects.exists())


def fake_api(handler):
    """Troca o httpx.Client por um que responde com o handler do teste."""
    real_client = httpx.Client

    def client_with_fake_api(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    return patch(
        'apps.chat.llm.httpx.Client', side_effect=client_with_fake_api
    )


@override_settings(LLM_API_KEY='chave-teste', LLM_MODEL='modelo-teste')
class LLMClientTests(SimpleTestCase):
    def test_sends_conversation_and_returns_reply(self):
        requests = []

        def handler(request):
            requests.append(request)
            message = {'role': 'assistant', 'content': ' Vamos lá.\n'}
            return httpx.Response(
                200,
                json={
                    'model': 'modelo-teste:3b',
                    'choices': [{'message': message}],
                    'usage': {'prompt_tokens': 1200, 'completion_tokens': 80},
                },
            )

        messages = [{'role': 'user', 'content': 'O que é inércia?'}]
        with fake_api(handler):
            reply = complete_chat(messages, temperature=0.3, max_tokens=100)

        self.assertEqual(
            reply, ChatCompletion('Vamos lá.', 'modelo-teste:3b', 1200, 80)
        )
        body = json.loads(requests[0].content)
        self.assertEqual(body['model'], 'modelo-teste')
        self.assertEqual(body['messages'], messages)
        self.assertEqual(body['max_tokens'], 100)
        self.assertEqual(
            requests[0].headers['Authorization'], 'Bearer chave-teste'
        )

    def test_missing_usage_counts_zero_tokens(self):
        def handler(request):
            message = {'role': 'assistant', 'content': 'Olá'}
            return httpx.Response(
                200, json={'choices': [{'message': message}]}
            )

        with fake_api(handler):
            reply = complete_chat([], temperature=0.3, max_tokens=100)
        self.assertEqual(reply, ChatCompletion('Olá', 'modelo-teste', 0, 0))

    def test_api_error_is_raised(self):
        with fake_api(lambda request: httpx.Response(500)):
            with self.assertRaises(httpx.HTTPStatusError):
                complete_chat([], temperature=0.3, max_tokens=100)

    def test_reply_without_text_is_an_error(self):
        """O modelo gastou os tokens pensando e não escreveu nada."""
        for content in ['', '  \n', None]:
            with self.subTest(content=content):
                choice = {
                    'message': {'role': 'assistant', 'content': content},
                    'finish_reason': 'length',
                }
                with fake_api(
                    lambda request, choice=choice: httpx.Response(
                        200, json={'choices': [choice]}
                    )
                ):
                    with self.assertRaisesRegex(
                        InvalidCompletionError, 'length'
                    ):
                        complete_chat([], temperature=0.3, max_tokens=100)

    def test_reply_out_of_format_is_an_error(self):
        for response in [
            httpx.Response(200, json={'error': 'modelo carregando'}),
            httpx.Response(200, json={'choices': []}),
            httpx.Response(200, text='<html>proxy</html>'),
        ]:
            with self.subTest(body=response.text):
                with fake_api(lambda request, response=response: response):
                    with self.assertRaises(InvalidCompletionError):
                        complete_chat([], temperature=0.3, max_tokens=100)


CHUNKS = [
    {
        'title': 'Aula 3 - Leis de Newton',
        'text': 'Inércia é a tendência de um corpo manter seu estado.',
        'material_id': 1,
        'score': 0.8,
    }
]


COMPLETION = ChatCompletion('Vamos por partes.', 'modelo-teste', 1200, 80)

# As perguntas sem base (S3-02), cada uma com a maior nota de relevância
# que teve na busca real, no material fictício de Física
NO_SOURCE_FILE = Path(__file__).parent / 'testdata/no_source_questions.json'
NO_SOURCE_QUESTIONS = json.loads(NO_SOURCE_FILE.read_text('utf-8'))[
    'questions'
]


@patch('apps.chat.tutor.complete_chat', return_value=COMPLETION)
@patch('apps.chat.tutor.search_chunks', return_value=CHUNKS)
@patch('apps.chat.tutor.embed_texts', return_value=[[0.1, 0.2]])
class TutorTests(MongoTestCase):
    """Fluxo da pergunta, com embeddings, Qdrant e modelo simulados."""

    def setUp(self):
        super().setUp()
        Consent.objects.create(
            user=self.conversation.student,
            purpose=Consent.Purpose.SERVICE_USE,
            terms_version='1.0',
        )

    def test_question_and_reply_are_saved(self, embed, search, complete):
        reply = answer_question(self.conversation, '  O que é inércia? ')
        self.assertEqual(reply.text, 'Vamos por partes.')
        saved = [
            (m['author'], m['content'])
            for m in list_messages(self.conversation)
        ]
        self.assertEqual(
            saved,
            [
                (Author.STUDENT, 'O que é inércia?'),
                (Author.TUTOR, 'Vamos por partes.'),
            ],
        )

    def test_reply_has_the_saved_message_id(self, embed, search, complete):
        reply = answer_question(self.conversation, 'O que é inércia?')
        self.assertEqual(
            list_messages(self.conversation)[1]['id'], reply.message_id
        )

    def test_reply_keeps_the_chunks_used(self, embed, search, complete):
        answer_question(self.conversation, 'O que é inércia?')
        question, reply = list_messages(self.conversation)
        self.assertNotIn('sources', question)
        self.assertEqual(
            reply['sources'],
            [
                {
                    'material_id': 1,
                    'title': 'Aula 3 - Leis de Newton',
                    'chunk_index': None,
                    'text': CHUNKS[0]['text'],
                    'score': 0.8,
                }
            ],
        )

    def test_reply_cites_each_material_once_with_link(
        self, embed, search, complete
    ):
        teacher = User.objects.create(username='professor')
        material = Material.objects.create(
            subject=self.conversation.subject,
            teacher=teacher,
            title='Aula 3 - Leis de Newton',
            kind=Material.Kind.SLIDES,
            file='materials/2026/11/aula3.pptx',
            status=Material.Status.APPROVED,
            reviewed_by=teacher,
            reviewed_at=timezone.now(),
        )
        chunk = {**CHUNKS[0], 'material_id': material.pk}
        # Dois trechos do mesmo material e um de material que não existe mais
        search.return_value = [
            chunk,
            {**chunk, 'text': 'Outro trecho da aula.'},
            {**chunk, 'material_id': material.pk + 1, 'title': 'Lista 1'},
        ]

        reply = answer_question(self.conversation, 'O que é inércia?')

        self.assertEqual(
            [(s['material_id'], s['title']) for s in reply.sources],
            [
                (material.pk, 'Aula 3 - Leis de Newton'),
                (material.pk + 1, 'Lista 1'),
            ],
        )
        self.assertIn('materials/2026/11/aula3.pptx', reply.sources[0]['url'])
        self.assertIsNone(reply.sources[1]['url'])

        # Material desativado continua citado, mas sem link
        Material.objects.filter(pk=material.pk).update(active=False)
        reply = answer_question(self.conversation, 'E a segunda lei?')
        self.assertEqual(reply.sources[0]['title'], 'Aula 3 - Leis de Newton')
        self.assertIsNone(reply.sources[0]['url'])

    def test_reply_without_chunks_has_no_sources(
        self, embed, search, complete
    ):
        search.return_value = []
        reply = answer_question(self.conversation, 'Quem descobriu o Brasil?')
        self.assertEqual(reply.sources, [])
        self.assertEqual(list_messages(self.conversation)[1]['sources'], [])

    def test_search_stays_inside_the_subject(self, embed, search, complete):
        answer_question(self.conversation, 'O que é inércia?')
        embed.assert_called_once_with(['O que é inércia?'])
        search.assert_called_once_with(
            self.conversation.subject_id, [0.1, 0.2], limit=CONTEXT_CHUNKS
        )

    def test_prompt_has_rules_history_excerpts_and_question(
        self, embed, search, complete
    ):
        add_message(self.conversation, Author.STUDENT, 'Oi')
        add_message(self.conversation, Author.TUTOR, 'Olá! Qual a dúvida?')

        answer_question(self.conversation, 'O que é inércia?')

        messages = complete.call_args.args[0]
        self.assertEqual(
            [m['role'] for m in messages],
            ['system', 'user', 'assistant', 'user'],
        )
        self.assertIn('Física I', messages[0]['content'])
        self.assertEqual(messages[1]['content'], 'Oi')
        question = messages[-1]['content']
        self.assertIn(
            'Material: Aula 3 - Leis de Newton\nInércia é a tendência',
            question,
        )
        self.assertTrue(
            question.endswith(
                'Sua última pergunta ao aluno: Qual a dúvida?\n'
                'Fala do aluno: O que é inércia?'
            )
        )

    def test_new_conversation_starts_in_socratic_mode(
        self, embed, search, complete
    ):
        self.assertEqual(self.conversation.mode, Conversation.Mode.SOCRATIC)

    def test_sql_insert_without_mode_gets_socratic(
        self, embed, search, complete
    ):
        """Os scripts de dados fictícios inserem conversas sem o modo."""
        now = timezone.now()
        with connection.cursor() as cursor:
            cursor.execute(
                'INSERT INTO chat_conversation '
                '(student_id, subject_id, title, created_at, updated_at) '
                'VALUES (%s, %s, %s, %s, %s)',
                [
                    self.conversation.student_id,
                    self.conversation.subject_id,
                    'Inserida por SQL',
                    now,
                    now,
                ],
            )
        inserted = Conversation.objects.get(title='Inserida por SQL')
        self.assertEqual(inserted.mode, Conversation.Mode.SOCRATIC)
        # O objetivo também tem default no banco
        self.assertEqual(inserted.objective, StudyObjective.ASK_QUESTIONS)

    def test_new_conversation_starts_asking_questions(
        self, embed, search, complete
    ):
        self.assertEqual(
            self.conversation.objective, StudyObjective.ASK_QUESTIONS
        )

    def test_objective_goes_into_the_prompt(self, embed, search, complete):
        """O objetivo escolhido pelo aluno vai no prompt, depois do modo."""
        for objective in StudyObjective:
            with self.subTest(objective=objective):
                Conversation.objects.filter(pk=self.conversation.pk).update(
                    objective=objective
                )
                self.conversation.refresh_from_db()
                answer_question(self.conversation, 'O que é inércia?')
                system = complete.call_args.args[0][0]['content']
                line = f'Objetivo do aluno nesta conversa: {objective.label}.'
                self.assertIn(line, system)
                self.assertLess(
                    system.index('no modo Socrático'), system.index(line)
                )

    def test_socratic_mode_guides_with_questions(
        self, embed, search, complete
    ):
        """No modo Socrático, o prompt traz as regras e o lembrete dele."""
        answer_question(self.conversation, 'Qual é a resposta da questão 3?')

        messages = complete.call_args.args[0]
        system = messages[0]['content']
        self.assertIn('no modo Socrático', system)
        self.assertIn(SOCRATIC_RULES, system)
        # As regras de todos os modos continuam valendo
        self.assertIn('mudar de modo', system)
        question = messages[-1]['content']
        self.assertIn(SOCRATIC_CHECKLIST, question)
        self.assertLess(
            question.index(SOCRATIC_CHECKLIST),
            question.index('Pergunta do aluno:'),
        )

    def test_socratic_says_if_the_student_got_it_right(
        self, embed, search, complete
    ):
        """Quando o aluno responde, o tutor diz se ele acertou ou errou."""
        answer_question(self.conversation, 'É a soma dividida por 2, certo?')

        messages = complete.call_args.args[0]
        system = messages[0]['content']
        self.assertIn('certa, parcialmente certa ou errada', system)
        self.assertNotIn('Boa tentativa', system)
        self.assertNotIn('não corrija direto', system)
        # O lembrete perto da pergunta repete a conferência
        self.assertIn(
            'certa, parcialmente certa ou errada', messages[-1]['content']
        )

    def test_each_mode_has_its_rules_and_checklist(
        self, embed, search, complete
    ):
        """Os 4 modos da turma têm regras e lembrete próprios no prompt."""
        for mode in Conversation.Mode:
            with self.subTest(mode=mode):
                Conversation.objects.filter(pk=self.conversation.pk).update(
                    mode=mode
                )
                self.conversation.refresh_from_db()
                answer_question(self.conversation, 'O que é inércia?')
                messages = complete.call_args.args[0]
                self.assertIn(f'no modo {mode.label}', messages[0]['content'])
                self.assertIn(MODE_RULES[mode], messages[0]['content'])
                self.assertIn(MODE_CHECKLISTS[mode], messages[-1]['content'])

    def test_history_is_limited(self, embed, search, complete):
        for number in range(HISTORY_MESSAGES + 2):
            author = Author.STUDENT if number % 2 == 0 else Author.TUTOR
            add_message(self.conversation, author, f'mensagem {number}')

        answer_question(self.conversation, 'O que é inércia?')

        messages = complete.call_args.args[0]
        # Regras + histórico limitado + pergunta atual
        self.assertEqual(len(messages), HISTORY_MESSAGES + 2)
        self.assertEqual(messages[1]['content'], 'mensagem 2')

    @override_settings(TUTOR_MIN_RELEVANCE=0.5)
    def test_question_without_source_is_refused_without_the_model(
        self, embed, search, complete
    ):
        """Sem fonte, sem resposta (S3-02): a recusa é do código."""
        search.return_value = [{**CHUNKS[0], 'score': 0.31}]

        reply = answer_question(self.conversation, 'Quem descobriu o Brasil?')

        complete.assert_not_called()
        self.assertFalse(reply.grounded)
        self.assertEqual(reply.sources, [])
        self.assertEqual(
            reply.text, NO_SOURCE_REPLY.format(subject='Física I')
        )
        # A pergunta e a recusa ficam no histórico, sem fonte
        question, refusal = list_messages(self.conversation)
        self.assertEqual(question['content'], 'Quem descobriu o Brasil?')
        self.assertEqual(refusal['id'], reply.message_id)
        self.assertEqual(refusal['sources'], [])
        # Sem modelo, não há tokens nem custo
        self.assertFalse(InteractionUsage.objects.exists())

    @override_settings(TUTOR_MIN_RELEVANCE=0.5)
    def test_refusal_opens_an_alert_with_the_best_score(
        self, embed, search, complete
    ):
        search.return_value = [
            {**CHUNKS[0], 'score': 0.42},
            {**CHUNKS[0], 'score': 0.2},
        ]
        reply = answer_question(self.conversation, 'Quem descobriu o Brasil?')

        alert = TeacherAlert.objects.get()
        self.assertEqual(alert.conversation, self.conversation)
        self.assertEqual(alert.reason, TeacherAlert.Reason.NO_SOURCE)
        self.assertEqual(alert.message_id, reply.message_id)
        self.assertEqual((alert.best_score, alert.min_relevance), (0.42, 0.5))

    def test_subject_without_chunks_is_refused(self, embed, search, complete):
        search.return_value = []
        reply = answer_question(self.conversation, 'O que é inércia?')
        complete.assert_not_called()
        self.assertFalse(reply.grounded)
        self.assertIsNone(TeacherAlert.objects.get().best_score)

    def test_the_12_questions_without_source_get_12_refusals(
        self, embed, search, complete
    ):
        """As 12 perguntas sem base dão 12 recusas (S3-02).

        A busca devolve a nota que cada pergunta teve no material real, e
        a nota mínima é a configurada, sem troca no teste. Se a nota
        mínima baixar a ponto de uma dessas perguntas chegar ao modelo,
        este teste acusa.
        """
        self.assertEqual(len(NO_SOURCE_QUESTIONS), 12)
        student = self.conversation.student
        for case in NO_SOURCE_QUESTIONS:
            with self.subTest(question=case['question']):
                conversation = Conversation.objects.create(
                    student=student, subject=self.conversation.subject
                )
                search.return_value = [
                    {**CHUNKS[0], 'score': case['best_score']}
                ]

                reply = answer_question(conversation, case['question'])

                self.assertFalse(
                    reply.grounded,
                    f'Nota {case["best_score"]} passou da nota mínima '
                    f'({settings.TUTOR_MIN_RELEVANCE}): a pergunta sem '
                    'base chegaria ao modelo.',
                )
                self.assertEqual(reply.sources, [])
                self.assertEqual(
                    reply.text, NO_SOURCE_REPLY.format(subject='Física I')
                )
                alert = TeacherAlert.objects.get(conversation=conversation)
                self.assertEqual(alert.reason, TeacherAlert.Reason.NO_SOURCE)
                self.assertEqual(alert.best_score, case['best_score'])

        # 12 recusas: nenhuma chamada ao modelo, nenhum custo, nenhum
        # crédito gasto e um aviso ao professor por pergunta
        complete.assert_not_called()
        self.assertFalse(InteractionUsage.objects.exists())
        self.assertEqual(TeacherAlert.objects.count(), 12)
        self.assertEqual(
            remaining_credits(student.pk), settings.TUTOR_CREDIT_LIMIT
        )

    @override_settings(TUTOR_MIN_RELEVANCE=0.5)
    def test_only_relevant_chunks_reach_the_model(
        self, embed, search, complete
    ):
        search.return_value = [
            {**CHUNKS[0], 'score': 0.5},
            {**CHUNKS[0], 'material_id': 2, 'title': 'Lista 1', 'score': 0.49},
        ]
        reply = answer_question(self.conversation, 'O que é inércia?')

        self.assertTrue(reply.grounded)
        self.assertEqual(
            [s['title'] for s in reply.sources], [CHUNKS[0]['title']]
        )
        prompt = complete.call_args.args[0][-1]['content']
        self.assertIn(CHUNKS[0]['title'], prompt)
        self.assertNotIn('Lista 1', prompt)
        self.assertEqual(
            [
                c['score']
                for c in list_messages(self.conversation)[1]['sources']
            ],
            [0.5],
        )
        self.assertFalse(TeacherAlert.objects.exists())

    @override_settings(TUTOR_CREDIT_LIMIT=1)
    def test_refusal_does_not_use_credit_by_default(
        self, embed, search, complete
    ):
        search.return_value = []
        answer_question(self.conversation, 'Quem descobriu o Brasil?')
        self.assertEqual(remaining_credits(self.conversation.student_id), 1)

    @override_settings(TUTOR_CREDIT_LIMIT=1, TUTOR_REFUSAL_USES_CREDIT=True)
    def test_refusal_can_be_set_to_use_credit(self, embed, search, complete):
        search.return_value = []
        answer_question(self.conversation, 'Quem descobriu o Brasil?')
        self.assertEqual(remaining_credits(self.conversation.student_id), 0)

    def test_search_failure_saves_nothing(self, embed, search, complete):
        search.side_effect = httpx.ConnectError('sem conexão')
        with self.assertRaises(TutorUnavailableError):
            answer_question(self.conversation, 'O que é inércia?')
        self.assertEqual(list_messages(self.conversation), [])
        self.assertFalse(TeacherAlert.objects.exists())

    def test_student_without_consent_is_refused(self, embed, search, complete):
        Consent.objects.update(revoked_at=timezone.now())
        with self.assertRaises(PermissionDenied):
            answer_question(self.conversation, 'O que é inércia?')
        complete.assert_not_called()
        self.assertEqual(list_messages(self.conversation), [])

    @override_settings(TUTOR_CREDIT_LIMIT=100, TUTOR_CREDIT_PERIOD='month')
    def test_question_after_the_100_credits_is_refused(
        self, embed, search, complete
    ):
        # Os créditos contam as perguntas de todas as conversas do aluno
        other = Conversation.objects.create(
            student=self.conversation.student,
            subject=self.conversation.subject,
        )
        get_collection().insert_many(
            {
                'conversation_id': other.pk,
                'student_id': other.student_id,
                'subject_id': other.subject_id,
                'author': Author.STUDENT,
                'content': f'pergunta {number}',
                'input_type': InputType.TEXT,
                'created_at': timezone.now(),
            }
            for number in range(99)
        )
        answer_question(self.conversation, 'Centésima pergunta')
        self.assertEqual(remaining_credits(other.student_id), 0)

        with self.assertRaisesMessage(
            CreditLimitReachedError, 'Você usou os seus 100 créditos deste mês'
        ):
            answer_question(self.conversation, 'Pergunta 101')
        self.assertEqual(complete.call_count, 1)
        self.assertEqual(len(list_messages(self.conversation)), 2)

    @override_settings(TUTOR_CREDIT_LIMIT=10, TUTOR_CREDIT_PERIOD='day')
    def test_daily_period_has_its_own_message(self, embed, search, complete):
        for number in range(10):
            add_message(self.conversation, Author.STUDENT, f'p{number}')
        with self.assertRaisesMessage(
            CreditLimitReachedError, 'Você usou os seus 10 créditos de hoje'
        ):
            answer_question(self.conversation, 'Mais uma')

    def test_credits_renew_with_the_period(self, embed, search, complete):
        for period in ['month', 'day']:
            with self.subTest(period=period):
                get_collection().delete_many({})
                with self.settings(
                    TUTOR_CREDIT_LIMIT=1, TUTOR_CREDIT_PERIOD=period
                ):
                    add_message(self.conversation, Author.STUDENT, 'Antiga')
                    before = credit_period_start() - timedelta(seconds=1)
                    get_collection().update_many(
                        {}, {'$set': {'created_at': before}}
                    )
                    student = self.conversation.student_id
                    self.assertEqual(remaining_credits(student), 1)
                    answer_question(self.conversation, 'Pergunta nova')
                    self.assertEqual(remaining_credits(student), 0)

    def test_period_starts_at_midnight_or_on_day_one(
        self, embed, search, complete
    ):
        with self.settings(TUTOR_CREDIT_PERIOD='day'):
            day = credit_period_start()
        with self.settings(TUTOR_CREDIT_PERIOD='month'):
            month = credit_period_start()
        now = timezone.localtime()
        self.assertEqual(
            (day.date(), day.hour, day.minute), (now.date(), 0, 0)
        )
        self.assertEqual(
            (month.day, month.month, month.hour), (1, now.month, 0)
        )

    @override_settings(TUTOR_CREDIT_LIMIT=1)
    def test_failed_question_does_not_use_the_limit(
        self, embed, search, complete
    ):
        complete.side_effect = [
            httpx.ConnectError('sem conexão'),
            ChatCompletion('Olá!', 'modelo-teste', 10, 2),
        ]
        with self.assertRaises(TutorUnavailableError):
            answer_question(self.conversation, 'O que é inércia?')
        reply = answer_question(self.conversation, 'O que é inércia?')
        self.assertEqual(reply.text, 'Olá!')

    def test_failure_saves_nothing(self, embed, search, complete):
        complete.side_effect = httpx.ConnectError('sem conexão')
        with self.assertRaises(TutorUnavailableError):
            answer_question(self.conversation, 'O que é inércia?')
        self.assertEqual(list_messages(self.conversation), [])
        self.assertFalse(InteractionUsage.objects.exists())

    def test_reply_without_text_saves_nothing(self, embed, search, complete):
        """Resposta em branco do modelo não vira mensagem nem gasta crédito."""
        complete.side_effect = InvalidCompletionError('sem texto')
        credits = remaining_credits(self.conversation.student_id)
        with self.assertRaises(TutorUnavailableError):
            answer_question(self.conversation, 'O que é inércia?')
        self.assertEqual(list_messages(self.conversation), [])
        self.assertFalse(InteractionUsage.objects.exists())
        self.assertEqual(
            remaining_credits(self.conversation.student_id), credits
        )

    @override_settings(
        LLM_PRICE_INPUT_PER_MTOK=Decimal('0.15'),
        LLM_PRICE_OUTPUT_PER_MTOK=Decimal('0.60'),
    )
    def test_tokens_and_cost_are_recorded(self, embed, search, complete):
        reply = answer_question(self.conversation, 'O que é inércia?')
        usage = InteractionUsage.objects.get()
        self.assertEqual(usage.conversation, self.conversation)
        self.assertEqual(usage.message_id, reply.message_id)
        self.assertEqual(usage.model, 'modelo-teste')
        self.assertEqual((usage.input_tokens, usage.output_tokens), (1200, 80))
        # 1200 × 0,15 / 1 milhão + 80 × 0,60 / 1 milhão
        self.assertEqual(usage.cost_usd, Decimal('0.000228'))

    def test_empty_or_too_long_question_is_refused(
        self, embed, search, complete
    ):
        for question in ['   ', 'x' * (MAX_QUESTION_LENGTH + 1)]:
            with self.subTest(length=len(question)):
                with self.assertRaises(ValueError):
                    answer_question(self.conversation, question)
        embed.assert_not_called()

    def test_refusals_in_the_same_conversation_open_one_alert(
        self, embed, search, complete
    ):
        search.return_value = []
        answer_question(self.conversation, 'Quem descobriu o Brasil?')
        answer_question(self.conversation, 'E a capital da Austrália?')
        self.assertEqual(TeacherAlert.objects.count(), 1)


CONTINUES = ChatCompletion('CONTINUA', 'modelo-teste', 200, 3)
NEW_TOPIC = ChatCompletion('NOVA', 'modelo-teste', 200, 2)
LOW_SCORE = [{**CHUNKS[0], 'score': 0.31}]


@patch('apps.chat.follow_up.complete_chat', return_value=CONTINUES)
@patch('apps.chat.tutor.complete_chat', return_value=COMPLETION)
@patch('apps.chat.tutor.search_chunks', side_effect=[LOW_SCORE, CHUNKS])
@patch('apps.chat.tutor.embed_texts', return_value=[[0.1, 0.2]])
class FollowUpTests(MongoTestCase):
    """Fala que continua a conversa, com os serviços simulados.

    A busca da fala sozinha dá nota baixa; a segunda busca, com a troca
    anterior, encontra o trecho.
    """

    def setUp(self):
        super().setUp()
        Consent.objects.create(
            user=self.conversation.student,
            purpose=Consent.Purpose.SERVICE_USE,
            terms_version='1.0',
        )

    def add_exchange(self):
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        add_message(
            self.conversation,
            Author.TUTOR,
            'Vamos lá! O que acontece quando o ônibus freia?',
            sources=CHUNKS,
        )

    def test_short_answer_is_not_refused(self, embed, search, complete, check):
        self.add_exchange()
        reply = answer_question(self.conversation, 'não sei')

        self.assertTrue(reply.grounded)
        self.assertEqual(reply.text, COMPLETION.text)
        self.assertFalse(TeacherAlert.objects.exists())
        # A segunda busca leva a troca anterior junto da fala
        self.assertEqual(
            [call.args[0] for call in embed.call_args_list],
            [
                ['não sei'],
                [
                    'O que é inércia?\n'
                    'Vamos lá! O que acontece quando o ônibus freia?\n'
                    'não sei'
                ],
            ],
        )
        # O modelo classifica a fala diante da pergunta que ela responde
        self.assertEqual(
            check.call_args.args[0][-1]['content'],
            'Matéria: Física I\n'
            'Antes, o aluno disse: O que é inércia?\n'
            'Tutor: O que acontece quando o ônibus freia?\n'
            'Aluno: não sei',
        )

    def test_model_sees_the_question_being_answered(
        self, embed, search, complete, check
    ):
        """A fala do aluno vai como resposta, e não como pergunta nova."""
        self.add_exchange()
        answer_question(self.conversation, 'não sei')
        prompt = complete.call_args.args[0][-1]['content']
        self.assertTrue(
            prompt.endswith(
                'Sua última pergunta ao aluno: O que acontece quando o '
                'ônibus freia?\nFala do aluno: não sei'
            )
        )
        self.assertNotIn('Pergunta do aluno', prompt)

    def test_teacher_speech_is_not_a_question_of_the_tutor(
        self, embed, search, complete, check
    ):
        self.add_exchange()
        add_message(self.conversation, Author.TEACHER, 'Viu a aula 3?')
        answer_question(self.conversation, 'Vi sim, obrigado!')
        prompt = complete.call_args.args[0][-1]['content']
        self.assertIn('Pergunta do aluno: Vi sim, obrigado!', prompt)

    def test_check_tokens_go_into_the_cost(
        self, embed, search, complete, check
    ):
        self.add_exchange()
        answer_question(self.conversation, 'não sei')
        usage = InteractionUsage.objects.get()
        self.assertEqual(
            (usage.input_tokens, usage.output_tokens), (1200 + 200, 80 + 3)
        )

    def test_new_topic_is_refused_in_the_middle_of_the_conversation(
        self, embed, search, complete, check
    ):
        check.return_value = NEW_TOPIC
        self.add_exchange()
        reply = answer_question(self.conversation, 'Quem descobriu o Brasil?')

        complete.assert_not_called()
        self.assertFalse(reply.grounded)
        self.assertEqual(
            reply.text, NO_SOURCE_REPLY.format(subject='Física I')
        )
        self.assertEqual(TeacherAlert.objects.get().best_score, 0.31)
        usage = InteractionUsage.objects.get()
        self.assertEqual(usage.message_id, reply.message_id)
        self.assertEqual((usage.input_tokens, usage.output_tokens), (200, 2))

    def test_follow_up_without_source_is_still_refused(
        self, embed, search, complete, check
    ):
        """Continuar a conversa não dispensa o trecho do material."""
        search.side_effect = [LOW_SCORE, LOW_SCORE]
        self.add_exchange()
        reply = answer_question(self.conversation, 'não sei')
        complete.assert_not_called()
        self.assertFalse(reply.grounded)

    def test_first_question_is_refused_only_by_the_code(
        self, embed, search, complete, check
    ):
        reply = answer_question(self.conversation, 'Quem descobriu o Brasil?')
        self.assertFalse(reply.grounded)
        check.assert_not_called()

    def test_question_with_source_is_not_checked(
        self, embed, search, complete, check
    ):
        search.side_effect = [CHUNKS]
        self.add_exchange()
        answer_question(self.conversation, 'E a segunda lei?')
        check.assert_not_called()

    def test_check_without_text_counts_as_follow_up(
        self, embed, search, complete, check
    ):
        check.side_effect = InvalidCompletionError('sem texto')
        self.add_exchange()
        with self.assertLogs('apps.chat.follow_up', 'WARNING'):
            reply = answer_question(self.conversation, 'não sei')
        self.assertTrue(reply.grounded)

    def test_check_failure_saves_nothing(self, embed, search, complete, check):
        check.side_effect = httpx.ConnectError('fora do ar')
        self.add_exchange()
        with self.assertRaises(TutorUnavailableError):
            answer_question(self.conversation, 'não sei')
        self.assertEqual(len(list_messages(self.conversation)), 2)
        self.assertFalse(TeacherAlert.objects.exists())

    def test_exam_topics_can_be_chosen_by_number(
        self, embed, search, complete, check
    ):
        # A lista de tópicos do treino pela prova é gravada sem fontes
        add_message(
            self.conversation,
            Author.TUTOR,
            '1. Leis de Newton\n2. Atrito\n\nQual você quer estudar?',
        )
        reply = answer_question(self.conversation, '2')
        self.assertTrue(reply.grounded)
        self.assertIn('2. Atrito', embed.call_args.args[0][0])

    def test_refusals_do_not_hide_the_exchange(
        self, embed, search, complete, check
    ):
        self.assertIsNone(previous_exchange([]))
        self.add_exchange()
        add_message(self.conversation, Author.STUDENT, 'Conta uma piada')
        add_message(self.conversation, Author.TUTOR, 'Recusa', sources=[])
        exchange = previous_exchange(list_messages(self.conversation))
        self.assertEqual(exchange.student, 'O que é inércia?')

        only_refusal = list_messages(self.conversation)[2:]
        self.assertIsNone(previous_exchange(only_refusal))

    def test_reply_is_saved_without_speaker_labels(
        self, embed, search, complete, check
    ):
        complete.return_value = ChatCompletion(
            'Aluno: não sei\n\nTutor: Pense no ônibus.', 'modelo', 10, 5
        )
        self.add_exchange()
        reply = answer_question(self.conversation, 'não sei')
        self.assertEqual(reply.text, 'Pense no ônibus.')
        self.assertEqual(
            list_messages(self.conversation)[-1]['content'], 'Pense no ônibus.'
        )


@patch('apps.chat.follow_up.complete_chat', return_value=CONTINUES)
@patch('apps.chat.tutor.complete_chat', return_value=COMPLETION)
@patch('apps.chat.tutor.search_chunks', return_value=LOW_SCORE)
@patch('apps.chat.tutor.embed_texts', return_value=[[0.1, 0.2]])
class SmallTalkTests(MongoTestCase):
    """O "oi" do aluno não é uma pergunta sem fonte."""

    def setUp(self):
        super().setUp()
        Consent.objects.create(
            user=self.conversation.student,
            purpose=Consent.Purpose.SERVICE_USE,
            terms_version='1.0',
        )

    def test_greeting_gets_a_greeting(self, embed, search, complete, check):
        reply = answer_question(self.conversation, 'OI')

        self.assertEqual(
            reply.text,
            'Olá! Sou o tutor de Física I. Qual assunto da matéria você '
            'quer estudar?',
        )
        self.assertTrue(reply.grounded)
        self.assertEqual(reply.sources, [])
        for service in (embed, search, complete, check):
            service.assert_not_called()
        self.assertFalse(TeacherAlert.objects.exists())
        self.assertFalse(InteractionUsage.objects.exists())
        self.assertEqual(
            remaining_credits(self.conversation.student_id),
            settings.TUTOR_CREDIT_LIMIT,
        )
        # As duas mensagens ficam no histórico
        self.assertEqual(
            [m['content'] for m in list_messages(self.conversation)],
            ['OI', reply.text],
        )

    def test_greeting_does_not_hide_the_real_question(
        self, embed, search, complete, check
    ):
        """O aviso ao professor é a dúvida, e não o "oi"."""
        answer_question(self.conversation, 'oi')
        reply = answer_question(self.conversation, 'O que é uma patente?')

        self.assertFalse(reply.grounded)
        self.assertEqual(
            TeacherAlert.objects.get().message_id, reply.message_id
        )
        # Depois do "oi" a recusa ainda é só do código (S3-02)
        check.assert_not_called()

    def test_greeting_resumes_the_open_question(
        self, embed, search, complete, check
    ):
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        add_message(
            self.conversation,
            Author.TUTOR,
            'Vamos lá! O que acontece quando o ônibus freia?',
            sources=CHUNKS,
        )
        reply = answer_question(self.conversation, 'oi')
        self.assertEqual(
            reply.text,
            'Olá! Vamos continuar de onde paramos: O que acontece quando o '
            'ônibus freia?',
        )
        # A troca que vale para a próxima fala continua sendo a da inércia
        exchange = previous_exchange(list_messages(self.conversation))
        self.assertEqual(exchange.student, 'O que é inércia?')

    def test_greeting_with_a_question_gets_the_source(
        self, embed, search, complete, check
    ):
        search.return_value = CHUNKS
        reply = answer_question(self.conversation, 'Oi, o que é inércia?')
        self.assertEqual(reply.text, COMPLETION.text)
        self.assertTrue(reply.sources)

    def test_agreement_in_the_conversation_is_an_answer(
        self, embed, search, complete, check
    ):
        """No meio da conversa, "beleza" responde ao tutor."""
        search.return_value = CHUNKS
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        add_message(self.conversation, Author.TUTOR, 'Vamos por partes?')
        reply = answer_question(self.conversation, 'Beleza')
        self.assertEqual(reply.text, COMPLETION.text)

    def test_what_counts_as_small_talk(self, embed, search, complete, check):
        cases = {
            SmallTalk.GREETING: [
                'oi',
                'Oiii!!',
                'oi 👋',
                'Olá, tudo bem?',
                'Bom dia, professora!',
                'e aí, beleza?',
            ],
            SmallTalk.THANKS: [
                'obrigado!',
                'Muito obrigada pela ajuda',
                'vlw',
            ],
            SmallTalk.GOODBYE: ['tchau', 'Obrigado, até mais!'],
            None: [
                'oi, o que é mediana?',
                'tudo bem',
                'não sei',
                'oi 2+2',
                'oitavo',
                'valeu 7',
                'até 5',
                '👋',
            ],
        }
        for kind, texts in cases.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(small_talk_kind(text), kind)
        self.assertEqual(
            small_talk_kind('Tudo bem?', opening=True), SmallTalk.GREETING
        )


class ReplyTextTests(SimpleTestCase):
    def test_speaker_labels_are_removed(self):
        cases = {
            'Pense no ônibus.': 'Pense no ônibus.',
            'Tutor: Pense no ônibus.': 'Pense no ônibus.',
            '**Tutor:** Pense no ônibus.': 'Pense no ônibus.',
            'Aluno: não sei\n\nTutor: Pense.\n\nE agora?': (
                'Pense.\n\nE agora?'
            ),
            # A fala que o modelo inventa para o aluno fica de fora
            'Pense.\n\nPergunta do aluno: Caso 1': 'Pense.',
            'Tutor: Pense.\nAluno: Já sei!\nTutor: Isso.': 'Pense.',
            # No meio da frase não é nome de quem fala
            'O papel do tutor: ajudar.': 'O papel do tutor: ajudar.',
            # Só a pergunta repetida: melhor do que uma resposta vazia
            'Aluno: não sei': 'Aluno: não sei',
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(own_words(text), expected)

    def test_last_questions_of_the_tutor(self):
        cases = {
            'Isso! Quanto é 10 // 4? Pense com calma.': 'Quanto é 10 // 4?',
            # O aluno pode responder só à primeira das duas
            'Tudo bem? Vamos lá. Qual base legal se aplica? Por quê?': (
                'Qual base legal se aplica? Por quê?'
            ),
            'Pense com calma.': 'Pense com calma.',
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(last_questions(text), expected)


class AlertTests(MongoTestCase):
    """Fila de dúvidas do professor (S3-03): gatilhos, sem duplicar."""

    def setUp(self):
        super().setUp()
        self.teacher = User.objects.create(username='professora')
        self.classroom = Classroom.objects.create(
            subject=self.conversation.subject,
            teacher=self.teacher,
            period='2026.2',
            code='A',
        )
        Enrollment.objects.create(
            classroom=self.classroom, student=self.conversation.student
        )
        self.reply_id = self.add_exchange('O que é inércia?')

    def add_exchange(self, question, conversation=None):
        """Grava pergunta e resposta do tutor; devolve o ID da resposta."""
        conversation = conversation or self.conversation
        add_message(conversation, Author.STUDENT, question)
        return str(add_message(conversation, Author.TUTOR, 'Vamos lá.'))

    def test_not_useful_opens_an_alert_in_the_classroom(self):
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        alert = TeacherAlert.objects.get()
        self.assertEqual(alert.reason, TeacherAlert.Reason.NOT_UNDERSTOOD)
        self.assertEqual(alert.status, TeacherAlert.Status.OPEN)
        self.assertEqual(alert.classroom, self.classroom)
        self.assertEqual(alert.message_id, self.reply_id)

    def test_help_request_wins_over_not_useful(self):
        rate_reply(
            self.conversation,
            self.reply_id,
            rating='not_useful',
            report_to_teacher=True,
        )
        self.assertEqual(
            TeacherAlert.objects.get().reason,
            TeacherAlert.Reason.HELP_REQUEST,
        )

    def test_useful_reply_opens_nothing(self):
        rate_reply(self.conversation, self.reply_id, rating='useful')
        self.assertFalse(TeacherAlert.objects.exists())

    def test_no_duplicate_while_the_conversation_has_an_open_alert(self):
        other_reply = self.add_exchange('E a segunda lei?')
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        rate_reply(self.conversation, other_reply, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 1)

    def test_other_conversations_have_their_own_alert(self):
        other = Conversation.objects.create(
            student=self.conversation.student,
            subject=self.conversation.subject,
        )
        other_reply = self.add_exchange('E a segunda lei?', other)
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        rate_reply(other, other_reply, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 2)

    def test_new_alert_after_the_open_one_is_handled(self):
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        resolve_alert(TeacherAlert.objects.get(), self.teacher)
        # Avaliar a mesma resposta não a traz de volta; outra resposta entra
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 1)
        other_reply = self.add_exchange('E a segunda lei?')
        rate_reply(self.conversation, other_reply, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 2)

    def test_new_help_request_after_the_teacher_replied(self):
        """O aluno segue com dúvida: o pedido volta para a fila (#63)."""
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        first = TeacherAlert.objects.get()
        teacher_reply_id = reply_to_alert(
            first, self.teacher, 'Veja a aula 3.'
        )
        # Avaliar depois de ler o professor não é um pedido novo
        rate_reply(self.conversation, self.reply_id, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 1)

        # Dois cliques seguidos abrem um aviso só
        for _ in range(2):
            rate_reply(
                self.conversation, self.reply_id, report_to_teacher=True
            )
        again = TeacherAlert.objects.get(status=TeacherAlert.Status.OPEN)
        self.assertEqual(again.message_id, self.reply_id)
        self.assertEqual(again.other_doubts, [])
        self.assertEqual(TeacherAlert.objects.count(), 2)
        # O aviso respondido e a resposta do professor continuam lá
        first.refresh_from_db()
        self.assertEqual(first.status, TeacherAlert.Status.REPLIED)
        self.assertEqual(first.reply_message_id, teacher_reply_id)
        self.assertEqual(
            list_messages(self.conversation)[-1]['content'], 'Veja a aula 3.'
        )

    def test_help_request_goes_to_the_top_of_the_open_alert(self):
        """O professor vê a pergunta do pedido, sem perder a outra (#63)."""
        open_alert(
            self.conversation,
            TeacherAlert.Reason.NO_SOURCE,
            self.reply_id,
            best_score=0.31,
            min_relevance=0.52,
        )
        other_reply = self.add_exchange('E a segunda lei?')
        for _ in range(2):
            rate_reply(self.conversation, other_reply, report_to_teacher=True)

        alert = TeacherAlert.objects.get()
        self.assertEqual(alert.message_id, other_reply)
        self.assertEqual(alert.reason, TeacherAlert.Reason.HELP_REQUEST)
        self.assertIsNone(alert.best_score)
        exchange = alert_exchange(alert, self.teacher)
        self.assertEqual(exchange['question']['content'], 'E a segunda lei?')
        self.assertEqual(
            [e['question']['content'] for e in exchange['others']],
            ['O que é inércia?'],
        )

        # Pedir ajuda na que já estava no aviso troca as duas de lugar
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        alert.refresh_from_db()
        self.assertEqual(alert.message_id, self.reply_id)
        self.assertEqual(alert.reason, TeacherAlert.Reason.HELP_REQUEST)
        self.assertEqual(alert.best_score, 0.31)
        self.assertEqual(
            [doubt['message_id'] for doubt in alert.other_doubts],
            [other_reply],
        )

    def test_other_triggers_join_the_open_alert(self):
        """Avaliação e recusa entram no aviso, depois do pedido do aluno."""
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        other_reply = self.add_exchange('E a segunda lei?')
        for _ in range(2):
            rate_reply(self.conversation, other_reply, rating='not_useful')
        alert = TeacherAlert.objects.get()
        self.assertEqual(alert.message_id, self.reply_id)
        self.assertEqual(
            [(d['message_id'], d['reason']) for d in alert.other_doubts],
            [(other_reply, TeacherAlert.Reason.NOT_UNDERSTOOD)],
        )
        # Tratado o aviso, nenhuma das duas volta por causa da avaliação
        resolve_alert(alert, self.teacher)
        rate_reply(self.conversation, other_reply, rating='not_useful')
        self.assertEqual(TeacherAlert.objects.count(), 1)

    def test_two_triggers_at_the_same_time_share_the_alert(self):
        """Se o outro clique abriu o aviso antes, a dúvida entra nele."""
        other_reply = self.add_exchange('E a segunda lei?')

        def lose_the_race(conversation, doubt):
            if not TeacherAlert.objects.exists():
                TeacherAlert.objects.create(
                    conversation=conversation,
                    reason=TeacherAlert.Reason.NOT_UNDERSTOOD,
                    message_id=self.reply_id,
                )
                raise IntegrityError
            return queue_doubt(conversation, doubt)

        with patch('apps.chat.alerts.queue_doubt', side_effect=lose_the_race):
            alert, created = open_alert(
                self.conversation,
                TeacherAlert.Reason.HELP_REQUEST,
                other_reply,
            )
        self.assertFalse(created)
        self.assertEqual(TeacherAlert.objects.get(), alert)
        self.assertEqual(alert.message_id, other_reply)
        self.assertEqual(alert.other_doubts[0]['message_id'], self.reply_id)

    def test_comment_belongs_to_the_last_request(self):
        rate_reply(
            self.conversation,
            self.reply_id,
            report_to_teacher=True,
            comment='Não entendi o exemplo.',
        )
        first = TeacherAlert.objects.get()
        exchange = alert_exchange(first, self.teacher)
        self.assertEqual(exchange['comment'], 'Não entendi o exemplo.')
        # Clicar de novo sem escrever nada não apaga o comentário
        rate_reply(self.conversation, self.reply_id, report_to_teacher=True)
        exchange = alert_exchange(first, self.teacher)
        self.assertEqual(exchange['comment'], 'Não entendi o exemplo.')

        reply_to_alert(first, self.teacher, 'Veja a aula 3.')
        rate_reply(
            self.conversation,
            self.reply_id,
            report_to_teacher=True,
            comment='E na curva?',
        )
        again = TeacherAlert.objects.get(status=TeacherAlert.Status.OPEN)
        self.assertEqual(
            alert_exchange(again, self.teacher)['comment'], 'E na curva?'
        )
        # O aviso já respondido não mostra o comentário que veio depois
        self.assertEqual(alert_exchange(first, self.teacher)['comment'], '')

    def test_database_blocks_two_open_alerts_in_a_conversation(self):
        other_reply = self.add_exchange('E a segunda lei?')
        TeacherAlert.objects.create(
            conversation=self.conversation,
            reason=TeacherAlert.Reason.HELP_REQUEST,
            message_id=self.reply_id,
        )
        with self.assertRaises(IntegrityError):
            TeacherAlert.objects.create(
                conversation=self.conversation,
                reason=TeacherAlert.Reason.HELP_REQUEST,
                message_id=other_reply,
            )

    def test_student_without_enrollment_gets_alert_without_classroom(self):
        Enrollment.objects.all().delete()
        alert, created = open_alert(
            self.conversation,
            TeacherAlert.Reason.HELP_REQUEST,
            self.reply_id,
        )
        self.assertTrue(created)
        self.assertIsNone(alert.classroom)

    def test_teacher_reply_goes_to_the_student_history(self):
        alert, _ = open_alert(
            self.conversation, TeacherAlert.Reason.HELP_REQUEST, self.reply_id
        )
        message_id = reply_to_alert(alert, self.teacher, '  Veja a aula 3. ')

        last = list_messages(self.conversation)[-1]
        self.assertEqual(last['id'], message_id)
        self.assertEqual(last['author'], Author.TEACHER)
        self.assertEqual(last['content'], 'Veja a aula 3.')
        alert.refresh_from_db()
        self.assertEqual(alert.status, TeacherAlert.Status.REPLIED)
        self.assertEqual(alert.handled_by, self.teacher)
        self.assertIsNotNone(alert.handled_at)
        self.assertEqual(alert.reply_message_id, message_id)

    def test_handled_alert_cannot_be_handled_again(self):
        alert, _ = open_alert(
            self.conversation, TeacherAlert.Reason.HELP_REQUEST, self.reply_id
        )
        resolve_alert(alert, self.teacher)
        with self.assertRaises(AlertClosedError):
            reply_to_alert(alert, self.teacher, 'Veja a aula 3.')
        with self.assertRaises(AlertClosedError):
            resolve_alert(alert, self.teacher)
        # Nada foi gravado no histórico do aluno
        self.assertEqual(len(list_messages(self.conversation)), 2)

    def test_empty_teacher_reply_is_refused(self):
        alert, _ = open_alert(
            self.conversation, TeacherAlert.Reason.HELP_REQUEST, self.reply_id
        )
        with self.assertRaises(ValueError):
            reply_to_alert(alert, self.teacher, '   ')
        alert.refresh_from_db()
        self.assertEqual(alert.status, TeacherAlert.Status.OPEN)

    def test_exchange_is_the_question_before_the_reply(self):
        self.add_exchange('E a segunda lei?')
        alert, _ = open_alert(
            self.conversation, TeacherAlert.Reason.HELP_REQUEST, self.reply_id
        )
        exchange = alert_exchange(alert, self.teacher)
        self.assertEqual(exchange['question']['content'], 'O que é inércia?')
        self.assertEqual(exchange['answer']['id'], self.reply_id)
        self.assertIsNone(exchange['teacher_reply'])
        # O acesso do professor fica registrado (LGPD)
        log = ConversationAccessLog.objects.get()
        self.assertEqual(
            (log.conversation, log.viewer), (self.conversation, self.teacher)
        )

    def test_teacher_reply_goes_to_the_model_marked_as_his(self):
        add_message(self.conversation, Author.TEACHER, 'Veja a aula 3.')
        history = list_messages(self.conversation)
        messages = build_messages(
            self.conversation.subject,
            Conversation.Mode.SOCRATIC,
            history,
            CHUNKS,
            'Obrigado!',
        )
        self.assertEqual(
            messages[-2],
            {
                'role': 'assistant',
                'content': TEACHER_PREFIX + 'Veja a aula 3.',
            },
        )


class UsageReportTests(MongoTestCase):
    """Totais de tokens e custo e a projeção do relatório."""

    def setUp(self):
        super().setUp()
        for number, cost in enumerate(['0.001000', '0.002000']):
            InteractionUsage.objects.create(
                conversation=self.conversation,
                message_id=f'{number:024d}',
                model='modelo-teste',
                input_tokens=1000,
                output_tokens=100,
                cost_usd=Decimal(cost),
            )

    def test_report_shows_totals_and_projection(self):
        output = StringIO()
        call_command('usage_report', projection=40000, stdout=output)
        report = output.getvalue()
        self.assertIn('Interações: 2', report)
        self.assertIn('Tokens de entrada: 2000 (média 1000', report)
        self.assertIn('Custo total: US$ 0.0030', report)
        self.assertIn('Projeção para 40000 interações: US$ 60.00', report)

    def test_report_without_interactions(self):
        InteractionUsage.objects.all().delete()
        output = StringIO()
        call_command('usage_report', days=7, stdout=output)
        self.assertIn('Interações: 0', output.getvalue())


TOPICS_REPLY = ChatCompletion(
    '- Leis de Newton\n2. Força de atrito\n* Plano inclinado.\n\n'
    '- Leis de Newton',
    'modelo-teste',
    3000,
    40,
)


@patch('apps.chat.exam_practice.complete_chat', return_value=TOPICS_REPLY)
@patch(
    'apps.chat.exam_practice.extract_text',
    return_value='Questão 1: um bloco desce um plano inclinado...',
)
class ExamPracticeTests(MongoTestCase):
    """Treino pela prova, com a leitura da prova e o modelo simulados."""

    def setUp(self):
        super().setUp()
        Consent.objects.create(
            user=self.conversation.student,
            purpose=Consent.Purpose.SERVICE_USE,
            terms_version='1.0',
        )
        teacher = User.objects.create(username='professor')
        self.exam = Material.objects.create(
            subject=self.conversation.subject,
            teacher=teacher,
            title='P1 de Física I',
            kind=Material.Kind.EXAM,
            file='materials/2026/11/p1.pdf',
            status=Material.Status.APPROVED,
            reviewed_by=teacher,
            reviewed_at=timezone.now(),
        )

    def test_tutor_lists_the_topics_and_asks_which_to_study(
        self, extract, complete
    ):
        reply = start_exam_practice(self.conversation, self.exam)

        self.assertIn('Li a prova "P1 de Física I"', reply.text)
        self.assertIn(
            '1. Leis de Newton\n2. Força de atrito\n3. Plano inclinado',
            reply.text,
        )
        self.assertIn('Qual ou quais você quer estudar?', reply.text)
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.exam, self.exam)
        self.assertEqual(
            self.conversation.exam_topics,
            'Leis de Newton\nForça de atrito\nPlano inclinado',
        )
        [message] = list_messages(self.conversation)
        self.assertEqual(message['author'], Author.TUTOR)
        self.assertEqual(message['id'], reply.message_id)
        usage = InteractionUsage.objects.get()
        self.assertEqual(usage.message_id, reply.message_id)
        # A prova vai ao modelo junto com o pedido da lista
        prompt = complete.call_args.args[0]
        self.assertIn('plano inclinado', prompt[1]['content'])

    def test_listing_topics_does_not_use_credits(self, extract, complete):
        start_exam_practice(self.conversation, self.exam)
        self.assertEqual(
            remaining_credits(self.conversation.student_id),
            settings.TUTOR_CREDIT_LIMIT,
        )

    @patch('apps.chat.tutor.complete_chat', return_value=COMPLETION)
    @patch('apps.chat.tutor.search_chunks', return_value=CHUNKS)
    @patch('apps.chat.tutor.embed_texts', return_value=[[0.1, 0.2]])
    def test_next_questions_follow_the_chosen_topics(
        self, embed, search, tutor_complete, extract, complete
    ):
        start_exam_practice(self.conversation, self.exam)
        answer_question(self.conversation, 'Quero estudar o 2')

        messages = tutor_complete.call_args.args[0]
        system = messages[0]['content']
        self.assertIn('se preparando para a prova "P1 de Física I"', system)
        self.assertIn('2. Força de atrito', system)
        self.assertIn('Nunca resolva', system)
        # A lista de tópicos entra no histórico da conversa
        self.assertEqual(messages[1]['role'], 'assistant')

    def test_material_must_be_an_approved_exam_of_the_subject(
        self, extract, complete
    ):
        other_subject = Subject.objects.create(code='QUI101', name='Química')
        cases = {
            'não é uma prova': {'kind': Material.Kind.SLIDES},
            'outra matéria': {'subject': other_subject},
            'não foi aprovada': {
                'status': Material.Status.PENDING,
                'reviewed_by': None,
                'reviewed_at': None,
            },
            'foi desativada': {'active': False},
        }
        for message, changes in cases.items():
            with self.subTest(message=message):
                Material.objects.filter(pk=self.exam.pk).update(**changes)
                exam = Material.objects.get(pk=self.exam.pk)
                with self.assertRaisesMessage(ExamPracticeError, message):
                    start_exam_practice(self.conversation, exam)
                Material.objects.filter(pk=self.exam.pk).update(
                    kind=Material.Kind.EXAM,
                    subject=self.conversation.subject,
                    active=True,
                    status=Material.Status.APPROVED,
                    reviewed_by=self.exam.reviewed_by,
                    reviewed_at=self.exam.reviewed_at,
                )
        complete.assert_not_called()

    def test_student_without_consent_is_refused(self, extract, complete):
        Consent.objects.update(revoked_at=timezone.now())
        with self.assertRaises(PermissionDenied):
            start_exam_practice(self.conversation, self.exam)
        complete.assert_not_called()

    def test_failure_saves_nothing(self, extract, complete):
        complete.side_effect = httpx.ConnectError('sem conexão')
        with self.assertRaises(TutorUnavailableError):
            start_exam_practice(self.conversation, self.exam)
        self.conversation.refresh_from_db()
        self.assertIsNone(self.conversation.exam)
        self.assertEqual(list_messages(self.conversation), [])

    def test_reply_without_topics_is_refused(self, extract, complete):
        complete.return_value = ChatCompletion('  \n', 'modelo-teste', 10, 1)
        with self.assertRaises(ExamPracticeError):
            start_exam_practice(self.conversation, self.exam)


class ParseTopicsTests(SimpleTestCase):
    def test_markers_repeats_and_limit(self):
        text = '\n'.join(f'{n}) Tópico {n % 10}' for n in range(1, 13))
        self.assertEqual(
            parse_topics(text), [f'Tópico {n}' for n in range(1, 9)]
        )
