from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from .models import Consent, User
from .profiles import ADMIN_GROUP, STUDENT_GROUP, TEACHER_GROUP


class ProfileGroupsTests(TestCase):
    def test_profile_groups_exist(self):
        """A migration de dados cria os três grupos de perfil."""
        names = set(Group.objects.values_list('name', flat=True))
        self.assertLessEqual(
            {STUDENT_GROUP, TEACHER_GROUP, ADMIN_GROUP}, names
        )


class AdminGroupPermissionsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create(username='adm', is_staff=True)
        self.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))

    def test_admin_can_review_materials_and_read_conversations(self):
        for permission in [
            'materials.change_material',
            'materials.add_subject',
            'chat.view_conversation',
            'chat.view_conversationaccesslog',
            'accounts.view_consent',
        ]:
            with self.subTest(permission=permission):
                self.assertTrue(self.admin.has_perm(permission))

    def test_admin_cannot_manage_users_or_alter_records(self):
        """Usuários são da TI do IESB (D-08); aceites e rastros, intactos."""
        for permission in [
            'accounts.change_user',
            'accounts.add_consent',
            'chat.delete_conversation',
            'chat.delete_conversationaccesslog',
        ]:
            with self.subTest(permission=permission):
                self.assertFalse(self.admin.has_perm(permission))


class ConsentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username='aluno')

    def accept(self, purpose=Consent.Purpose.SERVICE_USE, version='2026-11'):
        return Consent.objects.create(
            user=self.user, purpose=purpose, terms_version=version
        )

    def test_only_one_active_consent_per_purpose(self):
        """O banco bloqueia dois aceites ativos da mesma finalidade."""
        self.accept()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.accept()

    def test_purposes_are_independent(self):
        """Uso do tutor e refinamento do modelo são aceites separados."""
        self.accept(Consent.Purpose.SERVICE_USE)
        self.accept(Consent.Purpose.MODEL_TRAINING)
        self.assertEqual(self.user.consents.count(), 2)

    def test_new_consent_allowed_after_revocation(self):
        """Depois de revogar, a pessoa pode aceitar uma nova versão."""
        consent = self.accept()
        consent.revoked_at = timezone.now()
        consent.save()
        self.accept(version='2026-12')
        self.assertEqual(self.user.consents.count(), 2)

    def test_user_with_consent_cannot_be_deleted(self):
        """O aceite é prova da LGPD e impede apagar o usuário."""
        self.accept()
        with self.assertRaises(ProtectedError):
            self.user.delete()
