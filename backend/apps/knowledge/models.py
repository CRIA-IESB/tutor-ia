from django.db import models


class IngestionJob(models.Model):
    """Indexação de um material aprovado no RAG.

    O worker extrai o texto, divide em trechos e grava os vetores no Qdrant;
    aqui fica só o acompanhamento. Os trechos em si ficam no Qdrant.
    """

    class Status(models.TextChoices):
        QUEUED = 'queued', 'Na fila'
        EXTRACTING = 'extracting', 'Extraindo'
        INDEXED = 'indexed', 'Indexado'
        FAILED = 'failed', 'Erro'
        # Material recusado depois de aprovado, ou desativado: os trechos
        # saem do Qdrant
        REMOVED = 'removed', 'Removido do índice'

    material = models.OneToOneField(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='ingestion_job',
        verbose_name='material',
    )
    status = models.CharField(
        'status',
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
    )
    chunk_count = models.PositiveIntegerField('nº de trechos', default=0)
    error = models.TextField('erro', blank=True)
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)
    finished_at = models.DateTimeField('concluído em', null=True, blank=True)

    class Meta:
        verbose_name = 'indexação'
        verbose_name_plural = 'indexações'
        ordering = ['-created_at']

    def __str__(self):
        return f'Indexação de {self.material}'
