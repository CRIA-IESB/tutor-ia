from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.profiles import ADMIN_GROUP, TEACHER_GROUP
from apps.knowledge.models import IngestionJob

from .models import Material, Subject
from .services import review_material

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
