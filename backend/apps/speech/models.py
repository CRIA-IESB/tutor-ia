from django.db import models


class Transcription(models.Model):
    """Transcrição de uma gravação de aula pelo Whisper.

    Só as gravações dos professores têm transcrição guardada: quando o aluno
    pergunta por áudio, o áudio é descartado e fica apenas o texto na conversa.
    """

    class Status(models.TextChoices):
        QUEUED = 'queued', 'Na fila'
        PROCESSING = 'processing', 'Transcrevendo'
        DONE = 'done', 'Concluída'
        FAILED = 'failed', 'Erro'

    material = models.OneToOneField(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='transcription',
        limit_choices_to={'kind': 'lecture_recording'},
        verbose_name='gravação de aula',
    )
    status = models.CharField(
        'status',
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
    )
    text = models.TextField('texto', blank=True)
    model_name = models.CharField(
        'modelo do Whisper', max_length=50, blank=True
    )
    duration_seconds = models.PositiveIntegerField(
        'duração (segundos)', null=True, blank=True
    )
    error = models.TextField('erro', blank=True)
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)
    finished_at = models.DateTimeField('concluída em', null=True, blank=True)

    class Meta:
        verbose_name = 'transcrição'
        verbose_name_plural = 'transcrições'
        ordering = ['-created_at']

    def __str__(self):
        return f'Transcrição de {self.material}'
