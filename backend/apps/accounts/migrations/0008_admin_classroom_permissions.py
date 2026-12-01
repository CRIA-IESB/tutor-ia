from django.contrib.auth.management import create_permissions
from django.db import migrations

# O grupo Administrador cria as turmas e configura o tutor em cada uma
CLASSROOM_PERMISSIONS = ['view_classroom', 'add_classroom', 'change_classroom']


def grant_classroom_permissions(apps, schema_editor):
    """Dá ao grupo Administrador as permissões das turmas."""
    # Garante que as permissões existam mesmo num banco recém-criado
    app_config = apps.get_app_config('materials')
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None

    group = apps.get_model('auth', 'Group').objects.get(name='Administrador')
    permission_model = apps.get_model('auth', 'Permission')
    for codename in CLASSROOM_PERMISSIONS:
        group.permissions.add(
            permission_model.objects.get(
                content_type__app_label='materials', codename=codename
            )
        )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0007_admin_usage_permission'),
        ('materials', '0003_classroom'),
    ]

    operations = [
        migrations.RunPython(
            grant_classroom_permissions, migrations.RunPython.noop
        ),
    ]
