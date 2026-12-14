from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ObjectDoesNotExist

from apps.chat.models import Conversation, StudyObjective

from .classrooms import copy_from_previous, copy_tutor_settings
from .models import (
    Classroom,
    Enrollment,
    Material,
    Subject,
    TeachingGuidance,
)
from .services import review_material, set_material_active


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']
    search_fields = ['code', 'name']


class ClassroomAdminForm(forms.ModelForm):
    """Objetivos e modos em caixas de marcar, e a cópia de outra turma."""

    enabled_objectives = forms.MultipleChoiceField(
        label='Objetivos habilitados',
        choices=StudyObjective.choices,
        widget=forms.CheckboxSelectMultiple,
    )
    enabled_modes = forms.MultipleChoiceField(
        label='Modos habilitados',
        choices=Conversation.Mode.choices,
        widget=forms.CheckboxSelectMultiple,
    )
    copy_from = forms.ModelChoiceField(
        label='Copiar a configuração de',
        queryset=Classroom.objects.select_related('subject'),
        required=False,
        help_text='Se escolher uma turma, os objetivos e modos dela '
        'substituem os marcados acima.',
    )
    copy_to = forms.ModelMultipleChoiceField(
        label='Copiar esta configuração para',
        queryset=Classroom.objects.select_related('subject'),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Ao salvar, as turmas marcadas ficam com os mesmos '
        'objetivos e modos desta.',
    )

    class Meta:
        model = Classroom
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get('copy_from')
        if source is not None:
            # A cópia vale antes da validação do modelo (lista não vazia)
            self.instance.enabled_objectives = list(source.enabled_objectives)
            self.instance.enabled_modes = list(source.enabled_modes)
            cleaned_data['enabled_objectives'] = (
                self.instance.enabled_objectives
            )
            cleaned_data['enabled_modes'] = self.instance.enabled_modes
        return cleaned_data


class EnrollmentInline(admin.TabularInline):
    """Alunos matriculados na turma (dados fictícios até as APIs do IESB)."""

    model = Enrollment
    extra = 0
    raw_id_fields = ['student']
    readonly_fields = ['created_at']


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    """Turmas, a configuração do tutor em cada uma e os alunos matriculados."""

    form = ClassroomAdminForm
    inlines = [EnrollmentInline]
    list_display = ['__str__', 'teacher', 'objectives_count', 'modes_label']
    list_filter = ['period', 'subject']
    search_fields = ['subject__name', 'code', 'teacher__username']
    actions = ['copy_from_previous_selected']

    @admin.display(description='objetivos')
    def objectives_count(self, obj):
        return f'{len(obj.enabled_objectives)} de {len(StudyObjective.values)}'

    @admin.display(description='modos')
    def modes_label(self, obj):
        labels = dict(Conversation.Mode.choices)
        return ', '.join(labels.get(mode, mode) for mode in obj.enabled_modes)

    @admin.action(description='Trazer a configuração da turma anterior')
    def copy_from_previous_selected(self, request, queryset):
        """Cada turma recebe a da turma anterior do mesmo professor."""
        for classroom in queryset:
            try:
                source = copy_from_previous(classroom)
            except ObjectDoesNotExist as error:
                self.message_user(request, str(error), messages.WARNING)
            else:
                self.message_user(
                    request,
                    f'{classroom}: configuração copiada de {source}.',
                    messages.SUCCESS,
                )

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        targets = form.cleaned_data.get('copy_to')
        if targets:
            copied = copy_tutor_settings(form.instance, targets)
            self.message_user(
                request,
                f'Configuração copiada para {copied} turma(s).',
                messages.SUCCESS,
            )


class TeachingGuidanceInline(admin.StackedInline):
    model = TeachingGuidance
    can_delete = False


class MaterialAdminForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = '__all__'

    def clean(self):
        """Valida a revisão feita pelo formulário do painel."""
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        reason = cleaned_data.get('rejection_reason', '')
        if status == Material.Status.REJECTED and not reason.strip():
            self.add_error('rejection_reason', 'Informe o motivo da recusa.')
        was_reviewed = self.initial.get('status') not in (
            None,
            Material.Status.PENDING,
        )
        if status == Material.Status.PENDING and was_reviewed:
            self.add_error(
                'status', 'Um material revisado não volta para pendente.'
            )
        return cleaned_data


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    form = MaterialAdminForm
    inlines = [TeachingGuidanceInline]
    list_display = [
        'title',
        'subject',
        'teacher',
        'kind',
        'status',
        'availability_label',
        'created_at',
    ]
    list_filter = ['status', 'active', 'kind', 'subject']
    search_fields = ['title', 'subject__name', 'teacher__username']
    # O ativo muda só pelas ações, que tiram o material do índice ou o
    # colocam de volta
    readonly_fields = [
        'availability_label',
        'active',
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    ]
    actions = [
        'approve_selected',
        'deactivate_selected',
        'reactivate_selected',
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ingestion_job')

    @admin.display(description='situação')
    def availability_label(self, obj):
        return obj.availability.label

    def save_model(self, request, obj, form, change):
        """Quando o status muda, a revisão passa pelo serviço de revisão."""
        if (
            'status' in form.changed_data
            and obj.status != Material.Status.PENDING
        ):
            review_material(
                obj, request.user, obj.status, obj.rejection_reason
            )
        else:
            super().save_model(request, obj, form, change)

    @admin.action(description='Aprovar materiais selecionados')
    def approve_selected(self, request, queryset):
        """Aprova em lote e coloca os materiais na fila de indexação."""
        approved = 0
        for material in queryset:
            review_material(material, request.user, Material.Status.APPROVED)
            approved += 1
        self.message_user(
            request, f'{approved} material(is) aprovado(s).', messages.SUCCESS
        )

    @admin.action(description='Desativar materiais selecionados')
    def deactivate_selected(self, request, queryset):
        """Tira os materiais das respostas do tutor, sem apagar."""
        materials = queryset.filter(active=True)
        for material in materials:
            set_material_active(material, False)
        self.message_user(
            request,
            f'{len(materials)} material(is) desativado(s).',
            messages.SUCCESS,
        )

    @admin.action(description='Reativar materiais selecionados')
    def reactivate_selected(self, request, queryset):
        """Reativa os materiais; os aprovados voltam para a indexação."""
        materials = queryset.filter(active=False)
        for material in materials:
            set_material_active(material, True)
        self.message_user(
            request,
            f'{len(materials)} material(is) reativado(s).',
            messages.SUCCESS,
        )
