from django.apps import AppConfig


class KnowledgeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.knowledge'
    verbose_name = 'Base de conhecimento'

    def ready(self):
        # Registra o aviso que tira do índice o material apagado
        from . import signals  # noqa: F401
