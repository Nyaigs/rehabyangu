"""Seed bed.* permissions and grant to existing clinical roles."""
from django.db import migrations


BED_PERMISSIONS = {
    'bed.read':    ('View beds and bed map', 'beds'),
    'bed.assign':  ('Assign beds to admissions', 'beds'),
    'bed.release': ('Release beds from admissions', 'beds'),
    'bed.manage':  ('Manage rooms and bed definitions', 'beds'),
}


def seed(apps, schema_editor):
    Permission = apps.get_model('authorization', 'Permission')
    Role = apps.get_model('authorization', 'Role')

    for codename, (name, category) in BED_PERMISSIONS.items():
        Permission.objects.get_or_create(
            codename=codename, defaults={'name': name, 'category': category},
        )

    grants = {
        'bed.read':    ['nurse', 'nurses', 'clinical officer', 'clinical officers', 'rehab admin', 'rehabilitation admin', 'admin'],
        'bed.assign':  ['nurse', 'nurses', 'clinical officer', 'clinical officers', 'rehab admin', 'rehabilitation admin', 'admin'],
        'bed.release': ['nurse', 'nurses', 'clinical officer', 'clinical officers', 'rehab admin', 'rehabilitation admin', 'admin'],
        'bed.manage':  ['rehab admin', 'rehabilitation admin', 'admin'],
    }
    for codename, role_names in grants.items():
        try:
            perm = Permission.objects.get(codename=codename)
        except Permission.DoesNotExist:
            continue
        target = {n.strip().lower() for n in role_names}
        for role in Role.objects.all():
            if role.name.strip().lower() in target:
                role.permissions.add(perm)


def unseed(apps, schema_editor):
    Permission = apps.get_model('authorization', 'Permission')
    Permission.objects.filter(codename__in=BED_PERMISSIONS.keys()).delete()


class Migration(migrations.Migration):
    dependencies = [('authorization', '0005_remove_remaining_legacy_permissions')]
    operations = [migrations.RunPython(seed, unseed)]
