from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.profiles import ADMIN_GROUP, STUDENT_GROUP, TEACHER_GROUP
from apps.chat.models import Conversation, StudyObjective
from apps.knowledge.models import IngestionJob

from .classrooms import (
    copy_from_previous,
    copy_tutor_settings,
    is_enabled,
    previous_classroom,
)
from .models import Classroom, Enrollment, Material, Subject
from .services import browser_file_url, review_material

# Nos testes os arquivos ficam em memória, sem gravar no RustFS
IN_MEMORY_STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class ReviewMaterialTests(TestCase):
    def setUp(self):
        self.reviewer = User.objects.create(username='administrador')
        teacher = User.objects.create(username='professor')
        subject = Subject.objects.create(code='MAT101', name='Cálculo I')
        self.material = Material.objects.create(
            subject=subject,
            teacher=teacher,
            title='Lista de exercícios 1',
            kind=Material.Kind.ACTIVITY,
            file=SimpleUploadedFile('lista.pdf', b'%PDF-1.4'),
        )

    def test_new_material_starts_pending(self):
        self.assertEqual(self.material.status, Material.Status.PENDING)
        self.assertTrue(self.material.active)
        self.assertEqual(
            self.material.availability, Material.Availability.AWAITING_REVIEW
        )

    def test_availability_follows_review_ingestion_and_active(self):
        review_material(self.material, self.reviewer, Material.Status.APPROVED)
        job = IngestionJob.objects.get(material=self.material)
        cases = [
            (IngestionJob.Status.QUEUED, 'Na fila'),
            (IngestionJob.Status.EXTRACTING, 'Processando'),
            (IngestionJob.Status.INDEXED, 'Disponível'),
            (IngestionJob.Status.FAILED, 'Erro'),
        ]
        for job_status, label in cases:
            with self.subTest(job_status=job_status):
                IngestionJob.objects.filter(pk=job.pk).update(
                    status=job_status
                )
                material = Material.objects.get(pk=self.material.pk)
                self.assertEqual(material.availability.label, label)

        Material.objects.filter(pk=self.material.pk).update(active=False)
        material = Material.objects.get(pk=self.material.pk)
        self.assertEqual(material.availability.label, 'Desativado')

    def test_rejected_material_shows_rejected(self):
        review_material(
            self.material, self.reviewer, Material.Status.REJECTED, 'Ilegível.'
        )
        self.assertEqual(
            self.material.availability, Material.Availability.REJECTED
        )

    def test_approval_records_review_and_queues_ingestion(self):
        """Aprovar registra quem revisou e coloca o material na fila do RAG."""
        review_material(self.material, self.reviewer, Material.Status.APPROVED)
        self.material.refresh_from_db()
        self.assertEqual(self.material.status, Material.Status.APPROVED)
        self.assertEqual(self.material.reviewed_by, self.reviewer)
        self.assertIsNotNone(self.material.reviewed_at)
        job = IngestionJob.objects.get(material=self.material)
        self.assertEqual(job.status, IngestionJob.Status.QUEUED)

    def test_rejection_requires_reason(self):
        with self.assertRaises(ValidationError):
            review_material(
                self.material, self.reviewer, Material.Status.REJECTED, '  '
            )

    def test_rejection_stores_reason_without_queueing(self):
        review_material(
            self.material,
            self.reviewer,
            Material.Status.REJECTED,
            'Arquivo ilegível.',
        )
        self.material.refresh_from_db()
        self.assertEqual(self.material.rejection_reason, 'Arquivo ilegível.')
        self.assertFalse(
            IngestionJob.objects.filter(material=self.material).exists()
        )

    def test_review_must_approve_or_reject(self):
        with self.assertRaises(ValueError):
            review_material(
                self.material, self.reviewer, Material.Status.PENDING
            )

    def test_database_blocks_approval_without_reviewer(self):
        """A regra também vale no banco, mesmo sem passar pelo serviço."""
        with self.assertRaises(IntegrityError), transaction.atomic():
            Material.objects.filter(pk=self.material.pk).update(
                status=Material.Status.APPROVED
            )


class BrowserFileUrlTests(SimpleTestCase):
    """Link do material para o navegador (assinar não chama o S3)."""

    def setUp(self):
        self.material = Material(file='materials/2026/12/aula05.pdf')

    @override_settings(STORAGE_PUBLIC_ENDPOINT_URL='http://127.0.0.1:9100')
    def test_link_uses_the_address_the_browser_reaches(self):
        url = browser_file_url(self.material)

        self.assertTrue(url.startswith('http://127.0.0.1:9100/'))
        self.assertIn('/materials/2026/12/aula05.pdf?', url)
        self.assertIn('X-Amz-Signature=', url)

    @override_settings(STORAGE_PUBLIC_ENDPOINT_URL='')
    def test_without_public_address_the_link_is_the_storage_one(self):
        url = browser_file_url(self.material)

        self.assertEqual(
            url.split('?')[0], self.material.file.url.split('?')[0]
        )
        self.assertIn('X-Amz-Signature=', url)

    @override_settings(
        STORAGES=IN_MEMORY_STORAGES,
        STORAGE_PUBLIC_ENDPOINT_URL='http://127.0.0.1:9100',
    )
    def test_storage_that_is_not_s3_keeps_its_own_link(self):
        self.assertEqual(
            browser_file_url(self.material), self.material.file.url
        )


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class MaterialAdminTests(TestCase):
    """Revisão pelo painel, feita por um administrador sem superusuário."""

    def setUp(self):
        self.admin = User.objects.create(username='adm', is_staff=True)
        self.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.client.force_login(self.admin)
        self.teacher = User.objects.create(username='professor')
        self.teacher.groups.add(Group.objects.get(name=TEACHER_GROUP))
        self.subject = Subject.objects.create(code='QUI101', name='Química')
        self.material = Material.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            title='Prova 1',
            kind=Material.Kind.EXAM,
            file=SimpleUploadedFile('prova.pdf', b'%PDF-1.4'),
        )
        self.change_url = reverse(
            'admin:materials_material_change', args=[self.material.pk]
        )

    def form_data(self, **changes):
        """Dados do formulário de edição do material, com as mudanças."""
        data = {
            'subject': self.subject.pk,
            'teacher': self.teacher.pk,
            'title': self.material.title,
            'kind': self.material.kind,
            'status': Material.Status.PENDING,
            'rejection_reason': '',
            'guidance-TOTAL_FORMS': '0',
            'guidance-INITIAL_FORMS': '0',
            'guidance-MIN_NUM_FORMS': '0',
            'guidance-MAX_NUM_FORMS': '1',
        }
        data.update(changes)
        return data

    def test_bulk_approval_action(self):
        response = self.client.post(
            reverse('admin:materials_material_changelist'),
            {
                'action': 'approve_selected',
                '_selected_action': [self.material.pk],
            },
        )
        self.assertEqual(response.status_code, 302)
        self.material.refresh_from_db()
        self.assertEqual(self.material.status, Material.Status.APPROVED)
        self.assertEqual(self.material.reviewed_by, self.admin)
        self.assertTrue(
            IngestionJob.objects.filter(material=self.material).exists()
        )

    def test_deactivate_and_reactivate_actions(self):
        url = reverse('admin:materials_material_changelist')
        for action, active in [
            ('deactivate_selected', False),
            ('reactivate_selected', True),
        ]:
            with self.subTest(action=action):
                response = self.client.post(
                    url,
                    {'action': action, '_selected_action': [self.material.pk]},
                )
                self.assertEqual(response.status_code, 302)
                self.material.refresh_from_db()
                self.assertEqual(self.material.active, active)

    def test_changelist_shows_availability(self):
        response = self.client.get(
            reverse('admin:materials_material_changelist')
        )
        self.assertContains(response, 'Aguardando revisão')

    def test_rejection_without_reason_is_blocked(self):
        response = self.client.post(
            self.change_url, self.form_data(status=Material.Status.REJECTED)
        )
        self.assertContains(response, 'Informe o motivo da recusa.')
        self.material.refresh_from_db()
        self.assertEqual(self.material.status, Material.Status.PENDING)

    def test_rejection_with_reason_records_review(self):
        response = self.client.post(
            self.change_url,
            self.form_data(
                status=Material.Status.REJECTED,
                rejection_reason='Faltam as páginas 3 e 4.',
            ),
        )
        self.assertEqual(response.status_code, 302)
        self.material.refresh_from_db()
        self.assertEqual(self.material.status, Material.Status.REJECTED)
        self.assertEqual(self.material.reviewed_by, self.admin)


class ClassroomTests(TestCase):
    """Configuração do tutor por turma: objetivos e modos habilitados."""

    def setUp(self):
        self.teacher = User.objects.create(username='professor')
        self.subject = Subject.objects.create(code='FIS101', name='Física I')

    def classroom(self, period='2026.2', code='A', teacher=None, **fields):
        return Classroom.objects.create(
            subject=fields.pop('subject', self.subject),
            teacher=teacher or self.teacher,
            period=period,
            code=code,
            **fields,
        )

    def test_only_socratic_mode_is_active(self):
        """Decisão do time: os outros modos ficam comentados por enquanto."""
        self.assertEqual(Conversation.Mode.values, ['socratic'])

    def test_new_classroom_enables_everything(self):
        classroom = self.classroom()
        self.assertEqual(classroom.enabled_objectives, StudyObjective.values)
        self.assertEqual(classroom.enabled_modes, Conversation.Mode.values)

    def test_settings_need_known_options_and_at_least_one(self):
        cases = {
            'vazio': {'enabled_modes': []},
            'inexistente': {'enabled_objectives': ['ask_questions', 'xadrez']},
            'não é lista': {'enabled_modes': 'socratic'},
        }
        for name, fields in cases.items():
            with self.subTest(name):
                classroom = Classroom(
                    subject=self.subject,
                    teacher=self.teacher,
                    period='2026.2',
                    code='A',
                    **fields,
                )
                with self.assertRaises(ValidationError):
                    classroom.full_clean()

    def test_period_format(self):
        classroom = Classroom(
            subject=self.subject,
            teacher=self.teacher,
            period='2026-2',
            code='A',
        )
        with self.assertRaises(ValidationError) as error:
            classroom.full_clean()
        self.assertIn('period', error.exception.message_dict)

    def test_same_subject_period_and_code_is_unique(self):
        self.classroom()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.classroom()

    def test_is_enabled(self):
        classroom = self.classroom(
            enabled_objectives=['ask_questions'], enabled_modes=['socratic']
        )
        self.assertTrue(is_enabled(classroom, 'ask_questions', 'socratic'))
        self.assertFalse(is_enabled(classroom, mode='evaluator'))
        self.assertFalse(is_enabled(classroom, objective='study_plan'))

    def test_copy_to_other_classrooms(self):
        source = self.classroom(
            enabled_objectives=['test_knowledge'], enabled_modes=['socratic']
        )
        b = self.classroom(code='B')
        c = self.classroom(code='C')

        copied = copy_tutor_settings(source, [b, c, source])

        self.assertEqual(copied, 2)
        for target in (b, c):
            target.refresh_from_db()
            self.assertEqual(target.enabled_objectives, ['test_knowledge'])
            self.assertEqual(target.enabled_modes, ['socratic'])
        # A cópia é independente: mudar a origem não muda as outras
        source.enabled_objectives.append('study_plan')
        source.save()
        b.refresh_from_db()
        self.assertEqual(b.enabled_objectives, ['test_knowledge'])

    def test_previous_is_latest_earlier_period_of_same_teacher(self):
        other_teacher = User.objects.create(username='outro')
        other_subject = Subject.objects.create(code='QUI101', name='Química')
        oldest = self.classroom(period='2025.1')
        previous = self.classroom(
            period='2025.2', enabled_objectives=['study_plan']
        )
        self.classroom(period='2026.1', teacher=other_teacher)
        self.classroom(period='2026.1', code='B', subject=other_subject)
        current = self.classroom(period='2026.2')
        self.classroom(period='2027.1')

        self.assertEqual(previous_classroom(current), previous)
        self.assertEqual(previous_classroom(previous), oldest)
        self.assertIsNone(previous_classroom(oldest))

        self.assertEqual(copy_from_previous(current), previous)
        current.refresh_from_db()
        self.assertEqual(current.enabled_objectives, ['study_plan'])

    def test_copy_from_previous_without_previous(self):
        with self.assertRaises(ObjectDoesNotExist):
            copy_from_previous(self.classroom())


class ClassroomAdminTests(TestCase):
    """Turmas pelo painel, feitas por um administrador sem superusuário."""

    def setUp(self):
        self.admin = User.objects.create(username='adm', is_staff=True)
        self.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.client.force_login(self.admin)
        self.teacher = User.objects.create(username='professor')
        self.teacher.groups.add(Group.objects.get(name=TEACHER_GROUP))
        self.subject = Subject.objects.create(code='FIS101', name='Física I')

    def form_data(self, **changes):
        data = {
            'subject': self.subject.pk,
            'teacher': self.teacher.pk,
            'period': '2026.2',
            'code': 'A',
            'enabled_objectives': ['ask_questions', 'test_knowledge'],
            'enabled_modes': ['socratic'],
            # Formulário das matrículas (inline), vazio
            'enrollments-TOTAL_FORMS': '0',
            'enrollments-INITIAL_FORMS': '0',
        }
        data.update(changes)
        return data

    def test_create_with_checkboxes(self):
        response = self.client.post(
            reverse('admin:materials_classroom_add'), self.form_data()
        )
        self.assertEqual(response.status_code, 302)
        classroom = Classroom.objects.get()
        self.assertEqual(
            classroom.enabled_objectives, ['ask_questions', 'test_knowledge']
        )
        self.assertEqual(classroom.enabled_modes, ['socratic'])

    def test_enroll_students_in_the_classroom(self):
        student = User.objects.create(username='aluno')
        student.groups.add(Group.objects.get(name=STUDENT_GROUP))
        response = self.client.post(
            reverse('admin:materials_classroom_add'),
            self.form_data(
                **{
                    'enrollments-TOTAL_FORMS': '1',
                    'enrollments-0-student': student.pk,
                }
            ),
        )
        self.assertEqual(response.status_code, 302)
        enrollment = Enrollment.objects.get()
        self.assertEqual(enrollment.student, student)
        self.assertEqual(enrollment.classroom, Classroom.objects.get())

    def test_no_mode_checked_is_blocked(self):
        response = self.client.post(
            reverse('admin:materials_classroom_add'),
            self.form_data(enabled_modes=[]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Classroom.objects.exists())

    def test_copy_from_and_copy_to_on_save(self):
        source = Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.1',
            code='A',
            enabled_objectives=['study_plan'],
            enabled_modes=['socratic'],
        )
        other = Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.2',
            code='B',
        )
        response = self.client.post(
            reverse('admin:materials_classroom_add'),
            self.form_data(copy_from=source.pk, copy_to=[other.pk]),
        )
        self.assertEqual(response.status_code, 302)
        new = Classroom.objects.get(period='2026.2', code='A')
        self.assertEqual(new.enabled_objectives, ['study_plan'])
        other.refresh_from_db()
        self.assertEqual(other.enabled_objectives, ['study_plan'])

    def test_bring_previous_action(self):
        Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.1',
            code='A',
            enabled_objectives=['generate_prompts'],
        )
        current = Classroom.objects.create(
            subject=self.subject,
            teacher=self.teacher,
            period='2026.2',
            code='A',
        )
        response = self.client.post(
            reverse('admin:materials_classroom_changelist'),
            {
                'action': 'copy_from_previous_selected',
                '_selected_action': [current.pk],
            },
        )
        self.assertEqual(response.status_code, 302)
        current.refresh_from_db()
        self.assertEqual(current.enabled_objectives, ['generate_prompts'])
