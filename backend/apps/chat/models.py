from django.conf import settings
from django.db import models

from apps.accounts.profiles import STUDENT_GROUP


class Conversation(models.Model):
    """Conversa de um aluno com o tutor em uma matéria.

    Aqui ficam só os dados da conversa; as mensagens ficam no MongoDB
    (ver message_store.py).
    """

    class Mode(models.TextChoices):
        """Modo de estudo que o aluno escolhe ao abrir a conversa.

        Os outros modos dos requisitos (Avaliador, Facilitador e Gerador
        de Prompts) entram aqui quando tiverem as regras no tutor.
        """

        SOCRATIC = 'socratic', 'Socrático'

    # PROTECT: conversas são guardadas pelo prazo de retenção (LGPD)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='conversations',
        limit_choices_to={'groups__name': STUDENT_GROUP},
        verbose_name='aluno',
    )
    subject = models.ForeignKey(
        'materials.Subject',
        on_delete=models.PROTECT,
        related_name='conversations',
        verbose_name='matéria',
    )
    title = models.CharField('título', max_length=200, blank=True)
    # db_default: os scripts de dados fictícios inserem conversas direto
    # por SQL, sem informar o modo
    mode = models.CharField(
        'modo de estudo',
        max_length=20,
        choices=Mode,
        default=Mode.SOCRATIC,
        db_default=Mode.SOCRATIC,
    )
    created_at = models.DateTimeField('iniciada em', auto_now_add=True)
    updated_at = models.DateTimeField('última mensagem em', auto_now=True)

    class Meta:
        verbose_name = 'conversa'
        verbose_name_plural = 'conversas'
        ordering = ['-updated_at']
        indexes = [
            # Lista de conversas do aluno, da mais recente para a mais antiga
            models.Index(
                fields=['student', '-updated_at'],
                name='conversation_student_idx',
            ),
        ]

    def __str__(self):
        return self.title or f'Conversa #{self.pk}'


class ConversationAccessLog(models.Model):
    """Quem abriu cada conversa no painel e quando (rastro da LGPD)."""

    # PROTECT: o rastro de acesso não pode sumir junto com a conversa
    # ou com a pessoa
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        related_name='access_logs',
        verbose_name='conversa',
    )
    viewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='conversation_views',
        verbose_name='acessado por',
    )
    viewed_at = models.DateTimeField('acessado em', auto_now_add=True)

    class Meta:
        verbose_name = 'acesso a conversa'
        verbose_name_plural = 'acessos a conversas'
        ordering = ['-viewed_at']

    def __str__(self):
        return f'{self.viewer} abriu {self.conversation}'
