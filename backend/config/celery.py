import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('tutor')
# Lê as configurações CELERY_* do settings.py do Django
app.config_from_object('django.conf:settings', namespace='CELERY')
# Procura um tasks.py em cada app instalado
app.autodiscover_tasks()
