from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import RegexValidator
from django.db import models

from apps.accounts.profiles import STUDENT_GROUP, TEACHER_GROUP
from apps.chat.models import Conversation, StudyObjective


class Subject(models.Model):
    """Matéria do IESB; materiais e conversas são organizados por ela."""

    code = models.CharField('código', max_length=30, unique=True)
    name = models.CharField('nome', max_length=200)

    class Meta:
        verbose_name = 'matéria'
        verbose_name_plural = 'matérias'
        ordering = ['name']

    def __str__(self):
        return f'{self.code} - {self.name}'


def all_objectives():
    """Turma nova começa com todos os objetivos habilitados."""
    return list(StudyObjective.values)


def all_modes():
    """Turma nova começa com todos os modos habilitados."""
    return list(Conversation.Mode.values)


class Classroom(models.Model):
    """Turma: uma matéria dada por um professor num período (ex.: 2026.2, A).

    Guarda a configuração do tutor na turma: quais objetivos e modos de
    estudo os alunos podem escolher. Os dois são listas de códigos
    (StudyObjective e Conversation.Mode) e nunca ficam vazios.
    """

    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name='classrooms',
        verbose_name='matéria',
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='classrooms',
        limit_choices_to={'groups__name': TEACHER_GROUP},
        verbose_name='professor',
    )
    # Ano e semestre, como 2026.2: em texto, a ordem alfabética é a do tempo
    period = models.CharField(
        'período',
        max_length=7,
        validators=[
            RegexValidator(
                r'^\d{4}\.[12]$', 'Use o formato ano.semestre, como 2026.2.'
            )
        ],
    )
    code = models.CharField(
        'turma', max_length=20, help_text='Ex.: A, B, Noturno.'
    )
    enabled_objectives = models.JSONField(
        'objetivos habilitados', default=all_objectives
    )
    enabled_modes = models.JSONField('modos habilitados', default=all_modes)
    created_at = models.DateTimeField('criada em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizada em', auto_now=True)

    class Meta:
        verbose_name = 'turma'
        verbose_name_plural = 'turmas'
        ordering = ['-period', 'subject__name', 'code']
        constraints = [
            models.UniqueConstraint(
                fields=['subject', 'period', 'code'],
                name='classroom_subject_period_code_unique',
            ),
        ]

    def __str__(self):
        return f'{self.subject.name} · {self.period} · {self.code}'

    def clean(self):
        """Os objetivos e modos precisam existir e ter ao menos um de cada."""
        errors = {}
        for field, choices in (
            ('enabled_objectives', StudyObjective),
            ('enabled_modes', Conversation.Mode),
        ):
            values = getattr(self, field)
            if not isinstance(values, list) or not values:
                errors[field] = 'Habilite ao menos uma opção.'
            elif set(values) - set(choices.values):
                errors[field] = 'Há opções que não existem.'
        if errors:
            raise ValidationError(errors)


class Enrollment(models.Model):
    """Matrícula do aluno numa turma: diz quais matérias ele vê no tutor.

    Por enquanto só com dados fictícios. Os alunos e as turmas de verdade
    vêm das APIs do IESB, que ainda não estão disponíveis.
    """

    classroom = models.ForeignKey(
        Classroom,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name='turma',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'groups__name': STUDENT_GROUP},
        verbose_name='aluno',
    )
    created_at = models.DateTimeField('matriculado em', auto_now_add=True)

    class Meta:
        verbose_name = 'matrícula'
        verbose_name_plural = 'matrículas'
        ordering = ['classroom', 'student__username']
        constraints = [
            models.UniqueConstraint(
                fields=['classroom', 'student'],
                name='enrollment_classroom_student_unique',
            ),
        ]

    def __str__(self):
        return f'{self.student} em {self.classroom}'


class Material(models.Model):
    """Arquivo do professor; só alimenta o tutor depois de aprovado.

    O status de revisão diz se o material foi aprovado; a situação
    (availability) junta a revisão, a indexação e o ativo, e é o que as
    telas mostram.
    """

    class Kind(models.TextChoices):
        LECTURE_RECORDING = 'lecture_recording', 'Gravação de aula'
        EXAM = 'exam', 'Prova'
        ACTIVITY = 'activity', 'Atividade'
        SLIDES = 'slides', 'Slides'
        DOCUMENT = 'document', 'Documento'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pendente'
        APPROVED = 'approved', 'Aprovado'
        REJECTED = 'rejected', 'Recusado'

    class Availability(models.TextChoices):
        """Situação do material mostrada nas telas."""

        AWAITING_REVIEW = 'awaiting_review', 'Aguardando revisão'
        REJECTED = 'rejected', 'Recusado'
        QUEUED = 'queued', 'Na fila'
        PROCESSING = 'processing', 'Processando'
        AVAILABLE = 'available', 'Disponível'
        ERROR = 'error', 'Erro'
        DISABLED = 'disabled', 'Desativado'

    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name='materials',
        verbose_name='matéria',
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='uploaded_materials',
        limit_choices_to={'groups__name': TEACHER_GROUP},
        verbose_name='professor',
    )
    title = models.CharField('título', max_length=200)
    kind = models.CharField('tipo', max_length=30, choices=Kind.choices)
    # Guardado no RustFS/S3, separado por ano e mês de envio
    file = models.FileField('arquivo', upload_to='materials/%Y/%m/')
    status = models.CharField(
        'status',
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    # PROTECT: a revisão faz parte do histórico de auditoria
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='reviewed_materials',
        verbose_name='revisado por',
    )
    reviewed_at = models.DateTimeField('revisado em', null=True, blank=True)
    rejection_reason = models.TextField('motivo da recusa', blank=True)
    # Desativado: sai das respostas do tutor sem apagar o arquivo nem o
    # histórico. db_default: os scripts de dados fictícios inserem
    # materiais direto por SQL
    active = models.BooleanField('ativo', default=True, db_default=True)
    created_at = models.DateTimeField('enviado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'material'
        verbose_name_plural = 'materiais'
        ordering = ['-created_at']
        indexes = [
            # Fila de aprovação: materiais por status, dos mais antigos
            models.Index(
                fields=['status', 'created_at'],
                name='material_status_created_idx',
            ),
        ]
        constraints = [
            # Material revisado sempre registra quem revisou e quando
            models.CheckConstraint(
                condition=models.Q(status='pending')
                | models.Q(
                    reviewed_by__isnull=False, reviewed_at__isnull=False
                ),
                name='material_reviewed_has_reviewer',
            ),
            # Recusa sempre tem motivo
            models.CheckConstraint(
                condition=~models.Q(status='rejected')
                | ~models.Q(rejection_reason=''),
                name='material_rejected_has_reason',
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def availability(self):
        """Situação do material, juntando revisão, indexação e ativo."""
        # Import aqui: o app knowledge depende deste modelo
        from apps.knowledge.models import IngestionJob

        if not self.active:
            return self.Availability.DISABLED
        if self.status == self.Status.PENDING:
            return self.Availability.AWAITING_REVIEW
        if self.status == self.Status.REJECTED:
            return self.Availability.REJECTED
        try:
            job_status = self.ingestion_job.status
        except ObjectDoesNotExist:
            job_status = None
        return {
            IngestionJob.Status.EXTRACTING: self.Availability.PROCESSING,
            IngestionJob.Status.INDEXED: self.Availability.AVAILABLE,
            IngestionJob.Status.FAILED: self.Availability.ERROR,
        }.get(job_status, self.Availability.QUEUED)


class TeachingGuidance(models.Model):
    """Habilidade e personalidade: como o professor quer que o tutor ensine."""

    material = models.OneToOneField(
        Material,
        on_delete=models.CASCADE,
        related_name='guidance',
        verbose_name='material',
    )
    skills = models.TextField(
        'habilidades',
        help_text='Habilidades que o aluno desenvolve com este material.',
    )
    personality = models.TextField(
        'personalidade',
        help_text='Como o tutor deve falar com os alunos sobre este material.',
    )
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'orientação do professor'
        verbose_name_plural = 'orientações do professor'

    def __str__(self):
        return f'Orientação: {self.material}'
