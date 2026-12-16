from django.contrib.auth.management import create_permissions
from django.db import migrations

# O grupo Administrador matricula os alunos fictícios nas turmas, enquanto
# os dados de verdade não vêm das APIs do IESB
ENROLLMENT_PERMISSIONS = [
    'view_enrollment',
    'add_enrollment',
    'change_enrollment',
    'delete_enrollment',
]


def grant_enrollment_permissions(apps, schema_editor):
    """Dá ao grupo Administrador as permissões das matrículas."""
    # Garante que as permissões existam mesmo num banco recém-criado
    app_config = apps.get_app_config('materials')
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None

    group = apps.get_model('auth', 'Group').objects.get(name='Administrador')
    permission_model = apps.get_model('auth', 'Permission')
    for codename in ENROLLMENT_PERMISSIONS:
        group.permissions.add(
            permission_model.objects.get(
                content_type__app_label='materials', codename=codename
            )
        )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_admin_classroom_permissions'),
        ('materials', '0004_enrollment'),
    ]

    operations = [
        migrations.RunPython(
            grant_enrollment_permissions, migrations.RunPython.noop
        ),
    ]
