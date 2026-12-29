import json
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import httpx
from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Consent, User
from apps.accounts.profiles import STUDENT_GROUP, TEACHER_GROUP
from apps.chat.alerts import open_alert, resolve_alert
from apps.chat.conversations import TITLE_LENGTH, title_from_question
from apps.chat.llm import ChatCompletion
from apps.chat.message_store import (
    Author,
    InputType,
    add_message,
    get_collection,
    list_messages,
)
from apps.chat.models import (
    Conversation,
    ConversationAccessLog,
    ReplyFeedback,
    StudyObjective,
    TeacherAlert,
)
from apps.chat.tutor import credit_period_end
from apps.materials.models import Classroom, Enrollment, Subject

# Banco separado no MongoDB, apagado ao fim dos testes
TEST_MONGO_DATABASE = 'tutor_test_api'
PASSWORD = 'senha-de-teste-123'
BRASILIA = ZoneInfo('America/Sao_Paulo')

CHUNKS = [
    {
        'title': 'Aula 3 - Leis de Newton',
        'text': 'Inércia é a tendência de um corpo manter seu estado.',
        'material_id': 999,
        'score': 0.8,
    }
]
COMPLETION = ChatCompletion('Vamos por partes.', 'modelo-teste', 1200, 80)


def make_user(username, group, **fields):
    user = User.objects.create_user(username, password=PASSWORD, **fields)
    user.groups.add(Group.objects.get(name=group))
    return user


@override_settings(
    MONGO_DATABASE=TEST_MONGO_DATABASE,
    # Hash rápido: o padrão leva quase um segundo por senha
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
    TUTOR_TEST_LOGIN=True,
    TUTOR_CREDIT_LIMIT=100,
    TUTOR_CREDIT_PERIOD='month',
)
class ApiTestCase(TestCase):
    """Base: um aluno matriculado numa turma de Física I, já com sessão."""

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
        self.student = make_user(
            'aluno1', STUDENT_GROUP, first_name='Ana', last_name='Teste'
        )
        self.teacher = make_user(
            'prof1', TEACHER_GROUP, first_name='Helena', last_name='Teste'
        )
        self.subject = Subject.objects.create(code='FIS101', name='Física I')
        self.classroom = Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.2',
            code='A',
        )
        Enrollment.objects.create(
            classroom=self.classroom, student=self.student
        )
        Consent.objects.create(
            user=self.student,
            purpose=Consent.Purpose.SERVICE_USE,
            terms_version='1.0',
        )
        self.client.force_login(self.student)

    def send(self, method, url, data):
        return getattr(self.client, method)(
            url, json.dumps(data), content_type='application/json'
        )

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()['error']['code'], code)
        self.assertTrue(response.json()['error']['message'])

    def new_conversation(self, student=None, subject=None):
        return Conversation.objects.create(
            student=student or self.student, subject=subject or self.subject
        )


class SessionTests(ApiTestCase):
    def test_session_without_login_sets_csrf_cookie(self):
        self.client.logout()
        response = self.client.get(reverse('api:session'))
        self.assertEqual(
            response.json(), {'authenticated': False, 'user': None}
        )
        self.assertIn('csrftoken', response.cookies)

    def test_session_shows_name_and_role(self):
        response = self.client.get(reverse('api:session'))
        self.assertEqual(
            response.json(),
            {
                'authenticated': True,
                'user': {
                    'id': self.student.pk,
                    'name': 'Ana Teste',
                    'role': 'student',
                },
            },
        )

    def test_login_and_logout(self):
        self.client.logout()
        response = self.send(
            'post',
            reverse('api:login'),
            {'username': 'aluno1', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['user']['role'], 'student')
        session = self.client.get(reverse('api:session')).json()
        self.assertTrue(session['authenticated'])

        response = self.client.post(reverse('api:logout'))
        self.assertEqual(response.status_code, 204)
        session = self.client.get(reverse('api:session')).json()
        self.assertFalse(session['authenticated'])

    def test_login_with_wrong_password(self):
        self.client.logout()
        response = self.send(
            'post',
            reverse('api:login'),
            {'username': 'aluno1', 'password': 'errada'},
        )
        self.assert_error(response, 400, 'invalid_request')

    def test_login_without_fields(self):
        response = self.send('post', reverse('api:login'), {})
        self.assert_error(response, 400, 'invalid_request')

    @override_settings(TUTOR_TEST_LOGIN=False)
    def test_login_is_off_without_the_setting(self):
        response = self.send(
            'post',
            reverse('api:login'),
            {'username': 'aluno1', 'password': PASSWORD},
        )
        self.assert_error(response, 404, 'not_found')

    def test_login_needs_the_csrf_header(self):
        client = Client(enforce_csrf_checks=True)
        body = json.dumps({'username': 'aluno1', 'password': PASSWORD})
        response = client.post(
            reverse('api:login'), body, content_type='application/json'
        )
        self.assert_error(response, 403, 'csrf_failed')

        token = client.get(reverse('api:session')).cookies['csrftoken']
        response = client.post(
            reverse('api:login'),
            body,
            content_type='application/json',
            headers={'X-CSRFToken': token.value},
        )
        self.assertEqual(response.status_code, 200)

    def test_invalid_json(self):
        response = self.client.post(
            reverse('api:login'), 'não é json', content_type='application/json'
        )
        self.assert_error(response, 400, 'invalid_request')

    def test_wrong_method(self):
        response = self.client.get(reverse('api:login'))
        self.assert_error(response, 405, 'method_not_allowed')
        self.assertEqual(response['Allow'], 'POST')


class AccessTests(ApiTestCase):
    def test_student_routes_need_a_session(self):
        self.client.logout()
        response = self.client.get(reverse('api:subjects'))
        self.assert_error(response, 401, 'not_authenticated')

    def test_student_routes_are_only_for_students(self):
        self.client.force_login(self.teacher)
        for url in (
            reverse('api:subjects'),
            reverse('api:credits'),
            reverse('api:conversation', args=[self.new_conversation().pk]),
        ):
            with self.subTest(url=url):
                self.assert_error(self.client.get(url), 403, 'forbidden')


class SubjectTests(ApiTestCase):
    def test_lists_the_enrolled_subjects_with_the_classroom(self):
        Subject.objects.create(code='QUI101', name='Química I')
        self.classroom.enabled_objectives = [
            StudyObjective.TEST_KNOWLEDGE,
            StudyObjective.ASK_QUESTIONS,
        ]
        self.classroom.save()

        response = self.client.get(reverse('api:subjects'))
        self.assertEqual(
            response.json(),
            [
                {
                    'id': self.subject.pk,
                    'code': 'FIS101',
                    'name': 'Física I',
                    'classroom': {
                        'id': self.classroom.pk,
                        'period': '2026.2',
                        'code': 'A',
                        'teacher_name': 'Helena Teste',
                    },
                    # Na ordem dos cartões, não na ordem gravada
                    'objectives': [
                        {'value': 'ask_questions', 'label': 'Tirar dúvidas'},
                        {
                            'value': 'test_knowledge',
                            'label': 'Testar conhecimentos',
                        },
                    ],
                    'modes': [{'value': 'socratic', 'label': 'Socrático'}],
                }
            ],
        )

    def test_one_entry_per_subject_with_the_latest_period(self):
        old = Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.1',
            code='A',
        )
        Enrollment.objects.create(classroom=old, student=self.student)
        response = self.client.get(reverse('api:subjects'))
        [subject] = response.json()
        self.assertEqual(subject['classroom']['id'], self.classroom.pk)

    def test_enrollment_is_unique_per_classroom(self):
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(
                classroom=self.classroom, student=self.student
            )


class ConversationTests(ApiTestCase):
    def url(self, subject=None):
        subject = subject or self.subject
        return reverse('api:subject-conversations', args=[subject.pk])

    def test_start_a_conversation(self):
        response = self.send(
            'post',
            self.url(),
            {'objective': 'test_knowledge', 'mode': 'socratic'},
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        conversation = Conversation.objects.get(pk=body['id'])
        self.assertEqual(conversation.student, self.student)
        self.assertEqual(conversation.objective, 'test_knowledge')
        self.assertEqual(body['title'], '')
        self.assertEqual(
            body['objective'],
            {'value': 'test_knowledge', 'label': 'Testar conhecimentos'},
        )
        self.assertEqual(body['messages'], [])

    def test_objective_must_be_enabled_in_the_classroom(self):
        self.classroom.enabled_objectives = [StudyObjective.ASK_QUESTIONS]
        self.classroom.save()
        response = self.send(
            'post',
            self.url(),
            {'objective': 'test_knowledge', 'mode': 'socratic'},
        )
        self.assert_error(response, 403, 'forbidden')
        self.assertFalse(Conversation.objects.exists())

    def test_unknown_objective_or_mode(self):
        for data in (
            {'objective': 'nada', 'mode': 'socratic'},
            {'objective': 'ask_questions', 'mode': 'evaluator'},
            {'objective': 'ask_questions'},
        ):
            with self.subTest(data=data):
                response = self.send('post', self.url(), data)
                self.assert_error(response, 400, 'invalid_request')

    def test_subject_without_enrollment_is_not_found(self):
        other = Subject.objects.create(code='QUI101', name='Química I')
        response = self.send(
            'post',
            self.url(other),
            {'objective': 'ask_questions', 'mode': 'socratic'},
        )
        self.assert_error(response, 404, 'not_found')
        self.assert_error(self.client.get(self.url(other)), 404, 'not_found')

    def test_list_shows_only_own_conversations_in_the_subject(self):
        mine = self.new_conversation()
        other_student = make_user('aluno2', STUDENT_GROUP)
        self.new_conversation(student=other_student)
        other_subject = Subject.objects.create(code='QUI101', name='Química')
        self.new_conversation(subject=other_subject)

        response = self.client.get(self.url())
        self.assertEqual([c['id'] for c in response.json()], [mine.pk])

    def test_conversation_of_another_student_is_not_found(self):
        other_student = make_user('aluno2', STUDENT_GROUP)
        conversation = self.new_conversation(student=other_student)
        response = self.client.get(
            reverse('api:conversation', args=[conversation.pk])
        )
        self.assert_error(response, 404, 'not_found')

    def test_history_with_sources_and_rating(self):
        conversation = self.new_conversation()
        add_message(
            conversation, Author.STUDENT, 'O que é inércia?', InputType.AUDIO
        )
        reply_id = str(
            add_message(
                conversation, Author.TUTOR, 'Vamos por partes.', sources=CHUNKS
            )
        )
        ReplyFeedback.objects.create(
            conversation=conversation, message_id=reply_id, rating='useful'
        )

        response = self.client.get(
            reverse('api:conversation', args=[conversation.pk])
        )
        body = response.json()
        self.assertEqual(
            body['subject'],
            {'id': self.subject.pk, 'code': 'FIS101', 'name': 'Física I'},
        )
        question, reply = body['messages']
        self.assertEqual(question['author'], 'student')
        self.assertEqual(question['input_type'], 'audio')
        self.assertNotIn('sources', question)
        self.assertEqual(reply['id'], reply_id)
        self.assertEqual(reply['rating'], 'useful')
        # Material que não está aprovado é citado sem link
        self.assertEqual(
            reply['sources'],
            [
                {
                    'material_id': 999,
                    'title': 'Aula 3 - Leis de Newton',
                    'url': None,
                }
            ],
        )
        self.assertTrue(reply['created_at'].endswith('-03:00'))


@patch('apps.chat.tutor.complete_chat', return_value=COMPLETION)
@patch('apps.chat.tutor.search_chunks', return_value=CHUNKS)
@patch('apps.chat.tutor.embed_texts', return_value=[[0.1, 0.2]])
class QuestionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.conversation = self.new_conversation()
        self.url = reverse('api:questions', args=[self.conversation.pk])

    def test_ask_and_get_the_reply_with_sources_and_credits(
        self, embed, search, complete
    ):
        question = 'Qual a diferença entre atrito estático e dinâmico?'
        response = self.send('post', self.url, {'question': question})
        self.assertEqual(response.status_code, 201)
        body = response.json()
        saved_question, saved_reply = list_messages(self.conversation)
        self.assertEqual(body['question']['id'], saved_question['id'])
        self.assertEqual(body['question']['content'], question)
        self.assertEqual(body['reply']['id'], saved_reply['id'])
        self.assertEqual(body['reply']['content'], 'Vamos por partes.')
        self.assertEqual(body['reply']['rating'], None)
        self.assertTrue(body['reply']['grounded'])
        self.assertEqual(
            [s['title'] for s in body['reply']['sources']],
            ['Aula 3 - Leis de Newton'],
        )
        self.assertEqual(body['credits']['remaining'], 99)
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, question)

    def test_title_comes_from_the_first_question_only(
        self, embed, search, complete
    ):
        self.send('post', self.url, {'question': 'Primeira pergunta'})
        self.send('post', self.url, {'question': 'Segunda pergunta'})
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, 'Primeira pergunta')

    def test_greeting_is_not_the_title(self, embed, search, complete):
        response = self.send('post', self.url, {'question': 'oi'})
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body['reply']['grounded'])
        self.assertEqual(body['reply']['sources'], [])
        self.assertEqual(body['credits']['remaining'], 100)
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, '')

        self.send('post', self.url, {'question': 'O que é inércia?'})
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, 'O que é inércia?')

    def test_reply_without_chunks_is_not_grounded(
        self, embed, search, complete
    ):
        search.return_value = []
        response = self.send('post', self.url, {'question': 'Algo?'})
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json()['reply']['grounded'])
        self.assertEqual(response.json()['reply']['sources'], [])
        # Recusa do próprio tutor (S3-02): o modelo não é chamado
        complete.assert_not_called()

    def test_empty_question(self, embed, search, complete):
        for data in ({'question': '   '}, {}):
            with self.subTest(data=data):
                response = self.send('post', self.url, data)
                self.assert_error(response, 400, 'invalid_request')
        self.assertEqual(list_messages(self.conversation), [])

    def test_student_without_consent(self, embed, search, complete):
        Consent.objects.filter(user=self.student).delete()
        response = self.send('post', self.url, {'question': 'Algo?'})
        self.assert_error(response, 403, 'consent_required')

    @override_settings(TUTOR_CREDIT_LIMIT=0)
    def test_no_credits_left(self, embed, search, complete):
        response = self.send('post', self.url, {'question': 'Algo?'})
        self.assert_error(response, 429, 'credit_limit_reached')
        self.assertIn('deste mês', response.json()['error']['message'])
        complete.assert_not_called()

    def test_tutor_unavailable(self, embed, search, complete):
        complete.side_effect = httpx.ConnectError('fora do ar')
        response = self.send('post', self.url, {'question': 'Algo?'})
        self.assert_error(response, 503, 'tutor_unavailable')
        self.assertEqual(list_messages(self.conversation), [])

    def test_conversation_of_another_student(self, embed, search, complete):
        other = self.new_conversation(
            student=make_user('aluno2', STUDENT_GROUP)
        )
        response = self.send(
            'post',
            reverse('api:questions', args=[other.pk]),
            {'question': 'Algo?'},
        )
        self.assert_error(response, 404, 'not_found')
        complete.assert_not_called()


class RatingTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.conversation = self.new_conversation()
        self.question_id = str(
            add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        )
        self.reply_id = str(
            add_message(self.conversation, Author.TUTOR, 'Vamos por partes.')
        )

    def url(self, message_id=None, conversation=None):
        conversation = conversation or self.conversation
        return reverse(
            'api:rating', args=[conversation.pk, message_id or self.reply_id]
        )

    def test_rate_and_change_the_rating(self):
        response = self.send('put', self.url(), {'rating': 'useful'})
        self.assertEqual(
            response.json(),
            {'message_id': self.reply_id, 'rating': 'useful'},
        )
        self.send('put', self.url(), {'rating': 'not_useful'})
        feedback = ReplyFeedback.objects.get()
        self.assertEqual(feedback.rating, 'not_useful')

    def test_rating_keeps_the_help_request(self):
        ReplyFeedback.objects.create(
            conversation=self.conversation,
            message_id=self.reply_id,
            report_to_teacher=True,
            comment='Não entendi.',
        )
        self.send('put', self.url(), {'rating': 'useful'})
        feedback = ReplyFeedback.objects.get()
        self.assertTrue(feedback.report_to_teacher)
        self.assertEqual(feedback.comment, 'Não entendi.')

    def test_invalid_rating(self):
        response = self.send('put', self.url(), {'rating': 'ótima'})
        self.assert_error(response, 400, 'invalid_request')

    def test_only_tutor_replies_can_be_rated(self):
        for message_id in (self.question_id, 'id-que-nao-existe'):
            with self.subTest(message_id=message_id):
                response = self.send(
                    'put', self.url(message_id), {'rating': 'useful'}
                )
                self.assert_error(response, 404, 'not_found')

    def test_conversation_of_another_student(self):
        other = self.new_conversation(
            student=make_user('aluno2', STUDENT_GROUP)
        )
        response = self.send(
            'put', self.url(conversation=other), {'rating': 'useful'}
        )
        self.assert_error(response, 404, 'not_found')


class HelpRequestTests(ApiTestCase):
    """O aluno pede ajuda ao professor sobre uma resposta (S3-03)."""

    def setUp(self):
        super().setUp()
        self.conversation = self.new_conversation()
        add_message(self.conversation, Author.STUDENT, 'O que é inércia?')
        self.reply_id = str(
            add_message(self.conversation, Author.TUTOR, 'Vamos por partes.')
        )
        self.url = reverse(
            'api:help', args=[self.conversation.pk, self.reply_id]
        )

    def test_help_request_opens_one_alert(self):
        response = self.send('post', self.url, {'comment': 'Não entendi.'})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                'message_id': self.reply_id,
                'rating': None,
                'help_requested': True,
            },
        )
        # Pedir de novo não duplica o aviso
        self.send('post', self.url, {})
        alert = TeacherAlert.objects.get()
        self.assertEqual(alert.reason, TeacherAlert.Reason.HELP_REQUEST)
        self.assertEqual(alert.classroom, self.classroom)

    def test_rating_after_the_teacher_reply_is_not_a_new_request(self):
        """Marcar "útil" depois de ler o professor não volta para a fila."""
        self.send('post', self.url, {})
        resolve_alert(TeacherAlert.objects.get(), self.teacher)
        rating_url = reverse(
            'api:rating', args=[self.conversation.pk, self.reply_id]
        )
        for value in ('useful', 'not_useful'):
            self.send('put', rating_url, {'rating': value})
        self.assertEqual(TeacherAlert.objects.count(), 1)
        # Pedir ajuda de novo, sim
        self.send('post', self.url, {})
        self.assertEqual(TeacherAlert.objects.count(), 2)

    def test_comment_limit(self):
        response = self.send('post', self.url, {'comment': 'a' * 1001})
        self.assert_error(response, 400, 'invalid_request')
        self.assertFalse(TeacherAlert.objects.exists())

    def test_help_request_keeps_the_rating(self):
        self.send(
            'put',
            reverse('api:rating', args=[self.conversation.pk, self.reply_id]),
            {'rating': 'useful'},
        )
        response = self.send('post', self.url, {})
        self.assertEqual(response.json()['rating'], 'useful')
        self.assertTrue(ReplyFeedback.objects.get().report_to_teacher)

    def test_not_useful_rating_opens_an_alert(self):
        self.send(
            'put',
            reverse('api:rating', args=[self.conversation.pk, self.reply_id]),
            {'rating': 'not_useful'},
        )
        self.assertEqual(
            TeacherAlert.objects.get().reason,
            TeacherAlert.Reason.NOT_UNDERSTOOD,
        )

    def test_conversation_of_another_student(self):
        other = self.new_conversation(
            student=make_user('aluno2', STUDENT_GROUP)
        )
        response = self.send(
            'post', reverse('api:help', args=[other.pk, self.reply_id]), {}
        )
        self.assert_error(response, 404, 'not_found')
        self.assertFalse(TeacherAlert.objects.exists())


class TeacherAlertTests(ApiTestCase):
    """Fila de dúvidas do professor: ver, abrir, responder e resolver."""

    def setUp(self):
        super().setUp()
        self.conversation = self.new_conversation()
        # O título é o da primeira pergunta; o aviso é sobre a segunda
        Conversation.objects.filter(pk=self.conversation.pk).update(
            title='O que é uma força?'
        )
        self.first_reply_id = self.add_exchange('O que é uma força?')
        self.reply_id = self.add_exchange('O que é inércia?')
        self.alert, _ = open_alert(
            self.conversation, TeacherAlert.Reason.HELP_REQUEST, self.reply_id
        )
        self.add_exchange('E o atrito?')
        self.client.force_login(self.teacher)

    def add_exchange(self, question):
        """Grava pergunta e resposta do tutor; devolve o ID da resposta."""
        add_message(self.conversation, Author.STUDENT, question)
        return str(
            add_message(self.conversation, Author.TUTOR, 'Vamos por partes.')
        )

    def url(self, name='api:teacher-alert', alert=None):
        return reverse(name, args=[(alert or self.alert).pk])

    def other_teacher_alert(self):
        """Aviso de outra turma, de outro professor."""
        other_teacher = make_user('prof2', TEACHER_GROUP)
        classroom = Classroom.objects.create(
            subject=self.subject,
            teacher=other_teacher,
            period='2026.2',
            code='B',
        )
        student = make_user('aluno2', STUDENT_GROUP)
        Enrollment.objects.create(classroom=classroom, student=student)
        conversation = self.new_conversation(student=student)
        reply_id = str(add_message(conversation, Author.TUTOR, 'Olá.'))
        alert, _ = open_alert(
            conversation, TeacherAlert.Reason.HELP_REQUEST, reply_id
        )
        return alert

    def test_queue_has_only_the_teacher_classrooms(self):
        self.other_teacher_alert()
        response = self.client.get(reverse('api:teacher-alerts'))
        body = response.json()
        self.assertEqual([a['id'] for a in body], [self.alert.pk])
        self.assertEqual(
            body[0]['reason'],
            {'value': 'help_request', 'label': 'Pedido de ajuda'},
        )
        self.assertEqual(body[0]['status']['value'], 'open')
        self.assertEqual(body[0]['student_name'], 'Ana Teste')
        self.assertEqual(body[0]['topic'], 'O que é inércia?')
        self.assertEqual(body[0]['classroom']['subject_name'], 'Física I')
        # Abrir a fila não registra acesso: lá só há o começo da pergunta
        self.assertFalse(ConversationAccessLog.objects.exists())

    def test_queue_filtered_by_status(self):
        url = reverse('api:teacher-alerts')
        self.assertEqual(
            len(self.client.get(url, {'status': 'open'}).json()), 1
        )
        self.assertEqual(
            self.client.get(url, {'status': 'resolved'}).json(), []
        )
        response = self.client.get(url, {'status': 'todos'})
        self.assert_error(response, 400, 'invalid_request')

    def test_detail_shows_the_exchange_and_logs_access(self):
        body = self.client.get(self.url()).json()
        self.assertEqual(body['question']['content'], 'O que é inércia?')
        self.assertEqual(body['answer']['content'], 'Vamos por partes.')
        self.assertFalse(body['answer']['grounded'])
        self.assertIsNone(body['teacher_reply'])
        self.assertEqual(
            ConversationAccessLog.objects.get().viewer, self.teacher
        )

    def test_topic_is_empty_after_the_retention(self):
        get_collection().delete_many({})
        url = reverse('api:teacher-alerts')
        self.assertEqual(self.client.get(url).json()[0]['topic'], '')
        body = self.client.get(self.url()).json()
        self.assertEqual(body['topic'], '')
        self.assertIsNone(body['question'])
        self.assertIsNone(body['answer'])

    def test_detail_shows_the_comment_and_the_other_doubts(self):
        body = self.client.get(self.url()).json()
        self.assertEqual(body['topic'], 'O que é inércia?')
        self.assertIsNone(body['comment'])
        self.assertEqual(body['other_exchanges'], [])

        self.client.force_login(self.student)
        self.send(
            'post',
            reverse(
                'api:help', args=[self.conversation.pk, self.first_reply_id]
            ),
            {'comment': '  <b>Não</b> entendi. '},
        )
        self.client.force_login(self.teacher)
        body = self.client.get(self.url()).json()
        self.assertEqual(body['topic'], 'O que é uma força?')
        self.assertEqual(body['comment'], '<b>Não</b> entendi.')
        other = body['other_exchanges'][0]
        self.assertEqual(other['reason']['value'], 'help_request')
        self.assertEqual(other['question']['content'], 'O que é inércia?')
        self.assertEqual(other['answer']['id'], self.reply_id)
        self.assertIsNone(other['comment'])

    def test_reply_shows_up_in_the_student_history(self):
        response = self.send(
            'post',
            self.url('api:teacher-alert-reply'),
            {'text': 'Veja o slide 4 da aula 3.'},
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body['status']['value'], 'replied')
        self.assertEqual(body['teacher_reply']['author'], 'teacher')

        self.client.force_login(self.student)
        history = self.client.get(
            reverse('api:conversation', args=[self.conversation.pk])
        ).json()['messages']
        self.assertEqual(
            (history[-1]['author'], history[-1]['content']),
            ('teacher', 'Veja o slide 4 da aula 3.'),
        )

    def test_handled_alert_cannot_be_replied(self):
        self.client.post(self.url('api:teacher-alert-resolve'))
        response = self.send(
            'post', self.url('api:teacher-alert-reply'), {'text': 'Oi'}
        )
        self.assert_error(response, 409, 'alert_closed')

    def test_resolve(self):
        response = self.client.post(self.url('api:teacher-alert-resolve'))
        self.assertEqual(response.json()['status']['value'], 'resolved')
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.handled_by, self.teacher)
        self.assertEqual(self.alert.reply_message_id, '')

    def test_empty_reply(self):
        response = self.send(
            'post', self.url('api:teacher-alert-reply'), {'text': '  '}
        )
        self.assert_error(response, 400, 'invalid_request')

    def test_alert_of_another_teacher(self):
        other = self.other_teacher_alert()
        for name in (
            'api:teacher-alert',
            'api:teacher-alert-reply',
            'api:teacher-alert-resolve',
        ):
            with self.subTest(route=name):
                if name == 'api:teacher-alert':
                    response = self.client.get(self.url(name, other))
                else:
                    response = self.send(
                        'post', self.url(name, other), {'text': 'Oi'}
                    )
                self.assert_error(response, 404, 'not_found')
        other.refresh_from_db()
        self.assertEqual(other.status, TeacherAlert.Status.OPEN)

    def test_students_cannot_see_the_queue(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('api:teacher-alerts'))
        self.assert_error(response, 403, 'forbidden')
        self.client.logout()
        response = self.client.get(reverse('api:teacher-alerts'))
        self.assert_error(response, 401, 'not_authenticated')


class CreditsTests(ApiTestCase):
    def test_balance_and_renewal(self):
        conversation = self.new_conversation()
        add_message(conversation, Author.STUDENT, 'O que é inércia?')
        response = self.client.get(reverse('api:credits'))
        self.assertEqual(
            response.json(),
            {
                'remaining': 99,
                'limit': 100,
                'period': 'month',
                'renews_at': credit_period_end().isoformat(),
            },
        )

    @patch('apps.chat.tutor.timezone.localtime')
    def test_renewal_date_for_each_period(self, localtime):
        localtime.return_value = datetime(
            2026, 12, 14, 10, 30, tzinfo=BRASILIA
        )
        cases = {
            'month': datetime(2027, 1, 1, tzinfo=BRASILIA),
            'day': datetime(2026, 12, 15, tzinfo=BRASILIA),
        }
        for period, expected in cases.items():
            with (
                self.subTest(period=period),
                override_settings(TUTOR_CREDIT_PERIOD=period),
            ):
                self.assertEqual(credit_period_end(), expected)


class TitleTests(SimpleTestCase):
    def test_title_is_the_question_in_one_line(self):
        self.assertEqual(
            title_from_question('  O que é\n inércia? '), 'O que é inércia?'
        )

    def test_long_question_is_cut(self):
        title = title_from_question('palavra ' * 30)
        self.assertEqual(len(title), TITLE_LENGTH)
        self.assertTrue(title.endswith('…'))
