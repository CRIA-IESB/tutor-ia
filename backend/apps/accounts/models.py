from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Usuário do Tutor: aluno, professor ou administrador."""

    # Por enquanto é igual ao usuário padrão do Django.
    # Os campos de perfil e de identificação do SSO do IESB entram aqui depois.

    class Meta:
        verbose_name = 'usuário'
        verbose_name_plural = 'usuários'


class ConsentQuerySet(models.QuerySet):
    def active(self):
        """Aceites em vigor, ou seja, ainda não revogados."""
        return self.filter(revoked_at__isnull=True)


class Consent(models.Model):
    """Aceite dos termos (LGPD): prova do consentimento por finalidade."""

    class Purpose(models.TextChoices):
        SERVICE_USE = 'service_use', 'Uso do tutor'
        MODEL_TRAINING = 'model_training', 'Refinamento do modelo'

    # PROTECT: o registro é a prova do consentimento e não pode sumir
    # junto com o usuário
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='consents',
        verbose_name='usuário',
    )
    purpose = models.CharField(
        'finalidade', max_length=30, choices=Purpose.choices
    )
    terms_version = models.CharField('versão dos termos', max_length=20)
    accepted_at = models.DateTimeField('aceito em', auto_now_add=True)
    revoked_at = models.DateTimeField('revogado em', null=True, blank=True)

    objects = ConsentQuerySet.as_manager()

    class Meta:
        verbose_name = 'consentimento'
        verbose_name_plural = 'consentimentos'
        ordering = ['-accepted_at']
        constraints = [
            # No máximo um aceite ativo (não revogado) por pessoa e finalidade
            models.UniqueConstraint(
                fields=['user', 'purpose'],
                condition=models.Q(revoked_at__isnull=True),
                name='unique_active_consent_per_purpose',
            ),
        ]

    def __str__(self):
        purpose = self.get_purpose_display()
        return f'{self.user} - {purpose} ({self.terms_version})'
