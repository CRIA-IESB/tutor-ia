from django import forms
from django.contrib import admin, messages

from .models import Material, Subject, TeachingGuidance
from .services import review_material


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']
    search_fields = ['code', 'name']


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
        'created_at',
    ]
    list_filter = ['status', 'kind', 'subject']
    search_fields = ['title', 'subject__name', 'teacher__username']
    readonly_fields = [
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    ]
    actions = ['approve_selected']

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
