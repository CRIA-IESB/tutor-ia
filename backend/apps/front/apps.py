from django.apps import AppConfig


class FrontConfig(AppConfig):
    """Telas do tutor (pasta frontend/) no mesmo endereço da API."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.front'
    verbose_name = 'Telas'
