from django.contrib.auth.management import create_permissions
from django.db import migrations


def grant_feedback_permission(apps, schema_editor):
    """Permite ao grupo Administrador consultar as avaliações das respostas."""
    # Garante que a permissão exista mesmo num banco recém-criado
    app_config = apps.get_app_config('chat')
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None

    group = apps.get_model('auth', 'Group').objects.get(name='Administrador')
    group.permissions.add(
        apps.get_model('auth', 'Permission').objects.get(
            content_type__app_label='chat',
            codename='view_replyfeedback',
        )
    )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_admin_reindex_permission'),
        ('chat', '0004_reply_feedback'),
    ]

    operations = [
        migrations.RunPython(
            grant_feedback_permission, migrations.RunPython.noop
        ),
    ]
