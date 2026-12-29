from django.conf import settings
from django.db import models

from apps.accounts.profiles import STUDENT_GROUP


class StudyObjective(models.TextChoices):
    """Objetivo que o aluno escolhe ao começar a estudar (tela inicial).

    A turma define quais ficam habilitados (materials.Classroom).
    """

    ASK_QUESTIONS = 'ask_questions', 'Tirar dúvidas'
    LEARN_FROM_SCRATCH = 'learn_from_scratch', 'Aprender do zero'
    TEST_KNOWLEDGE = 'test_knowledge', 'Testar conhecimentos'
    PREPARE_PRESENTATION = 'prepare_presentation', 'Preparar apresentação'
    STUDY_PLAN = 'study_plan', 'Montar plano de estudos'
    GENERATE_PROMPTS = 'generate_prompts', 'Gerar prompts'


class Conversation(models.Model):
    """Conversa de um aluno com o tutor em uma matéria.

    Aqui ficam só os dados da conversa; as mensagens ficam no MongoDB
    (ver message_store.py).
    """

    class Mode(models.TextChoices):
        """Modo de estudo que o aluno escolhe ao abrir a conversa.

        Cada modo tem as suas regras no tutor (tutor.MODE_RULES). A turma
        define quais ficam habilitados (materials.Classroom).

        Por decisão do time (01/12/2026), só o Socrático fica ativo. Para
        reativar um modo, descomente a linha dele aqui e as linhas dele em
        MODE_RULES e MODE_CHECKLISTS (tutor.py), e gere a migration.
        """

        SOCRATIC = 'socratic', 'Socrático'
        # EVALUATOR = 'evaluator', 'Avaliador'
        # FACILITATOR = 'facilitator', 'Facilitador'
        # PROMPT_GENERATOR = 'prompt_generator', 'Gerador de prompts'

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
    # Objetivo que o aluno escolheu ao abrir a conversa; vai no prompt do
    # tutor. db_default pelo mesmo motivo do modo. Conferir se a turma
    # habilita o objetivo depende de saber a turma do aluno (documento de
    # arquitetura)
    objective = models.CharField(
        'objetivo',
        max_length=30,
        choices=StudyObjective,
        default=StudyObjective.ASK_QUESTIONS,
        db_default=StudyObjective.ASK_QUESTIONS,
    )
    # Treino pela prova: a prova escolhida e os tópicos que o tutor listou
    # (um por linha). Vazios na conversa comum
    exam = models.ForeignKey(
        'materials.Material',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='practice_conversations',
        limit_choices_to={'kind': 'exam'},
        verbose_name='prova do treino',
    )
    exam_topics = models.TextField(
        'tópicos da prova', blank=True, default='', db_default=''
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


class ReplyFeedback(models.Model):
    """Avaliação do aluno sobre uma resposta do tutor.

    A resposta fica no MongoDB; aqui fica o ID dela. A avaliação fica no
    SQL Server para as métricas (meta da V1: 90% de respostas úteis) e
    para os avisos ao professor, que leem os pedidos de ajuda daqui.
    """

    class Rating(models.TextChoices):
        USEFUL = 'useful', 'Útil'
        NOT_USEFUL = 'not_useful', 'Não útil'

    # PROTECT: as avaliações são guardadas junto com a conversa
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        related_name='feedbacks',
        verbose_name='conversa',
    )
    # ID da resposta no MongoDB (ObjectId em texto); uma avaliação por
    # resposta, que o aluno pode mudar
    message_id = models.CharField('resposta', max_length=24, unique=True)
    rating = models.CharField(
        'avaliação', max_length=20, choices=Rating, blank=True
    )
    report_to_teacher = models.BooleanField(
        'avisar o professor', default=False
    )
    comment = models.TextField('comentário do aluno', blank=True)
    created_at = models.DateTimeField('avaliada em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizada em', auto_now=True)

    class Meta:
        verbose_name = 'avaliação de resposta'
        verbose_name_plural = 'avaliações de respostas'
        ordering = ['-created_at']
        constraints = [
            # Toda avaliação diz se a resposta foi útil ou pede ajuda
            models.CheckConstraint(
                condition=~models.Q(rating='')
                | models.Q(report_to_teacher=True),
                name='reply_feedback_has_rating_or_report',
            ),
        ]

    def __str__(self):
        return f'Avaliação da resposta {self.message_id}'


class TeacherAlert(models.Model):
    """Aviso ao professor sobre uma troca da conversa (tela de Avisos).

    É a fila de dúvidas da turma (S3-03). Cada aviso aponta uma resposta
    do tutor; a pergunta é a mensagem do aluno logo antes dela. Os textos
    ficam só no MongoDB, com o prazo de retenção. Cada conversa tem no
    máximo um aviso aberto: enquanto ele não é tratado, as dúvidas novas da
    conversa entram nele, em other_doubts (ver chat/alerts.py).
    """

    class Reason(models.TextChoices):
        """Gatilhos do aviso, na ordem da tela de Avisos.

        Tema sensível ainda não tem regra de detecção (decisão do Gabriel
        e do Pablo). Quando tiver, descomente a linha e gere a migration.
        """

        NO_SOURCE = 'no_source', 'Sem resposta no material'
        NOT_UNDERSTOOD = 'not_understood', 'Aluno não entendeu a resposta'
        HELP_REQUEST = 'help_request', 'Pedido de ajuda'
        # SENSITIVE_TOPIC = 'sensitive_topic', 'Tema sensível'

    class Status(models.TextChoices):
        OPEN = 'open', 'Novo'
        REPLIED = 'replied', 'Respondido'
        RESOLVED = 'resolved', 'Resolvido'

    # PROTECT: os avisos são guardados junto com a conversa
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        related_name='alerts',
        verbose_name='conversa',
    )
    # Turma do aluno na matéria quando o aviso abriu: é por ela que o aviso
    # chega ao professor. Vazia se o aluno não está matriculado
    classroom = models.ForeignKey(
        'materials.Classroom',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='alerts',
        verbose_name='turma',
    )
    reason = models.CharField('motivo', max_length=20, choices=Reason)
    # ID da resposta do tutor no MongoDB (ObjectId em texto). Pode repetir:
    # o aluno pede ajuda de novo depois que o professor tratou o aviso
    message_id = models.CharField('resposta', max_length=24)
    # Só na recusa por falta de fonte (S3-02): a maior nota de relevância
    # entre os trechos encontrados e a nota mínima da hora, para calibrar
    # TUTOR_MIN_RELEVANCE. A maior fica vazia quando a matéria não tem
    # nenhum trecho indexado
    best_score = models.FloatField('maior relevância', null=True, blank=True)
    min_relevance = models.FloatField(
        'relevância mínima', null=True, blank=True
    )
    # As outras dúvidas da conversa, com os quatro campos acima em cada uma
    other_doubts = models.JSONField(
        'outras dúvidas', default=list, db_default=[], blank=True
    )
    status = models.CharField(
        'situação',
        max_length=10,
        choices=Status,
        default=Status.OPEN,
        db_default=Status.OPEN,
    )
    # Quem respondeu ou resolveu, quando, e o ID da resposta do professor
    # no MongoDB (vazio quando só marcou como resolvido)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='handled_alerts',
        verbose_name='tratado por',
    )
    handled_at = models.DateTimeField('tratado em', null=True, blank=True)
    reply_message_id = models.CharField(
        'resposta do professor', max_length=24, blank=True, default=''
    )
    created_at = models.DateTimeField('aberto em', auto_now_add=True)

    class Meta:
        verbose_name = 'aviso ao professor'
        verbose_name_plural = 'avisos ao professor'
        ordering = ['-created_at']
        constraints = [
            # Sem item duplicado na fila: um aviso aberto por conversa
            models.UniqueConstraint(
                fields=['conversation'],
                condition=models.Q(status='open'),
                name='teacher_alert_one_open_per_conversation',
            ),
        ]
        indexes = [
            # Fila da turma, dos avisos mais novos para os mais antigos
            models.Index(
                fields=['classroom', 'status', '-created_at'],
                name='teacher_alert_queue_idx',
            ),
        ]

    def __str__(self):
        return f'{self.get_reason_display()} em {self.conversation}'


class InteractionUsage(models.Model):
    """Tokens e custo de cada interação com o tutor (pergunta e resposta).

    Serve para validar a conta interna de custo do piloto. O custo é
    calculado com o preço vigente na hora e fica gravado; os tokens
    também, para refazer a conta se o preço mudar.
    """

    # PROTECT: o registro de custo é guardado junto com a conversa
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        related_name='usages',
        verbose_name='conversa',
    )
    # ID da resposta do tutor no MongoDB (ObjectId em texto)
    message_id = models.CharField('resposta', max_length=24, unique=True)
    model = models.CharField('modelo', max_length=100)
    input_tokens = models.PositiveIntegerField('tokens de entrada')
    output_tokens = models.PositiveIntegerField('tokens de saída')
    cost_usd = models.DecimalField(
        'custo (US$)', max_digits=12, decimal_places=6
    )
    created_at = models.DateTimeField('registrado em', auto_now_add=True)

    class Meta:
        verbose_name = 'uso por interação'
        verbose_name_plural = 'uso por interação'
        ordering = ['-created_at']
        indexes = [
            # Relatórios de custo por período
            models.Index(fields=['created_at'], name='usage_created_idx'),
        ]

    def __str__(self):
        return f'Uso da resposta {self.message_id}'
