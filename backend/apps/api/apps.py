from django.apps import AppConfig


class ApiConfig(AppConfig):
    """Rotas JSON do tutor para as telas (sem modelos próprios)."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.api'
    verbose_name = 'API'
