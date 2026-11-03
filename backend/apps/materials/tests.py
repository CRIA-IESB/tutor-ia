from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings

from apps.accounts.models import User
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
