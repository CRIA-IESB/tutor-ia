from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Consent, User

# Painel de usuários com as mesmas telas do usuário padrão do Django
admin.site.register(User, UserAdmin)


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    """Consentimentos são só para consulta: são a prova exigida pela LGPD."""

    list_display = [
        'user',
        'purpose',
        'terms_version',
        'accepted_at',
        'revoked_at',
    ]
    list_filter = ['purpose', 'terms_version']
    search_fields = ['user__username', 'user__email']

    # O aceite é registrado pelo próprio aluno; o painel não cria,
    # não altera e não apaga
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
