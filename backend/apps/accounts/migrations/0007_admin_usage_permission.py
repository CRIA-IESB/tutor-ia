from django.contrib.auth.management import create_permissions
from django.db import migrations


def grant_usage_permission(apps, schema_editor):
    """Permite ao grupo Administrador consultar tokens e custo do tutor."""
    # Garante que a permissão exista mesmo num banco recém-criado
    app_config = apps.get_app_config('chat')
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None

    group = apps.get_model('auth', 'Group').objects.get(name='Administrador')
    group.permissions.add(
        apps.get_model('auth', 'Permission').objects.get(
            content_type__app_label='chat',
            codename='view_interactionusage',
        )
    )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_admin_feedback_permission'),
        ('chat', '0005_interaction_usage'),
    ]

    operations = [
        migrations.RunPython(grant_usage_permission, migrations.RunPython.noop),
    ]
