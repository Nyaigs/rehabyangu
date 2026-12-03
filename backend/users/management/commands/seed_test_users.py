"""Seed platform super admin + test tenants + test users across all roles."""
from django.core.management.base import BaseCommand
from django.db import transaction
from tenants.models import Tenant
from users.models import User, UserProfile, TenantMembership
from users.services import provision_default_roles
from users.rls import set_rls_context
from authorization.models import Role


PLATFORM_USER = {
    'username': 'weiralynk',
    'email': 'admin@weiralynk.com',
    'password': 'WeiraLynk@2026!',
    'first_name': 'Weira',
    'last_name': 'Lynk',
}

TENANTS = [
    ('serenity', 'Serenity Place'),
    ('demo', 'RehabYangu Demo'),
]

TENANT_USERS = {
    'serenity': {
        'password': 'Serenity@2026!',
        'users': [
            # (username, email, role_char, role_name, first, last, is_rehab_admin)
            ('serenity.admin',     'admin@serenity.co.ke',     'rehab_admin',  'Rehab Administrator',   'Serenity', 'Admin',    True),
            ('serenity.doctor',    'doctor@serenity.co.ke',    'psychiatrist', 'Psychiatrist',  'Dr. James', 'Omondi',  False),
            ('serenity.nurse',     'nurse@serenity.co.ke',     'nurse',        'Nurse',         'Jane',     'Wanjiku',  False),
            ('serenity.reception', 'reception@serenity.co.ke', 'receptionist', 'Receptionist',  'Mary',     'Achieng',  False),
            ('serenity.billing',   'billing@serenity.co.ke',   'accountant',   'Accountant',    'Peter',    'Kamau',    False),
            ('serenity.pharmacy',  'pharmacy@serenity.co.ke',  'pharmacist',   'Pharmacist',    'Grace',    'Njeri',    False),
        ],
    },
    'demo': {
        'password': 'Demo@2026!',
        'users': [
            ('demo.admin',  'admin@demo.rehabyangu.com',  'rehab_admin',  'Rehab Administrator',  'Demo', 'Admin',  True),
            ('demo.nurse',  'nurse@demo.rehabyangu.com',  'nurse',        'Nurse',        'Demo', 'Nurse',  False),
            ('demo.doctor', 'doctor@demo.rehabyangu.com', 'psychiatrist', 'Psychiatrist', 'Dr. Demo', 'Doctor', False),
        ],
    },
}


class Command(BaseCommand):
    help = 'Seed platform super admin + test tenants + test users across all roles.'

    def handle(self, *args, **options):
        self.stdout.write('=== PHASE 1: Tenants ===')
        tenants = self._create_tenants()

        self.stdout.write('\n=== PHASE 2: Roles (provision_default_roles) ===')
        self._provision_roles(tenants)

        self.stdout.write('\n=== PHASE 3: Users & Memberships ===')
        self._create_platform_user(tenants)
        self._create_tenant_users(tenants)

        self._print_credentials()

    def _create_tenants(self):
        tenants = {}
        for slug, name in TENANTS:
            t, created = Tenant.objects.get_or_create(
                subdomain=slug,
                defaults={'name': name, 'status': 'trial'},
            )
            tenants[slug] = t
            self.stdout.write(f'  {"Created" if created else "Exists"}: {slug} ({name})')
        return tenants

    def _provision_roles(self, tenants):
        for slug, tenant in tenants.items():
            set_rls_context(tenant.id, local=False)
            roles = provision_default_roles(tenant)
            self.stdout.write(f'  {slug}: {len(roles)} roles provisioned')

    def _create_platform_user(self, tenants):
        with transaction.atomic():
            u, created = User.objects.update_or_create(
                username=PLATFORM_USER['username'],
                defaults={
                    'email': PLATFORM_USER['email'],
                    'first_name': PLATFORM_USER['first_name'],
                    'last_name': PLATFORM_USER['last_name'],
                    'is_superuser': True,
                    'is_staff': True,
                    'is_active': True,
                },
            )
            u.set_password(PLATFORM_USER['password'])
            u.save()
            UserProfile.objects.get_or_create(user=u)
            self.stdout.write(
                f'  {"Created" if created else "Updated"} platform: {u.username} '
                f'(is_superuser=True)'
            )

        # Give weiralynk membership in both tenants as rehab_admin for testing
        for slug, tenant in tenants.items():
            set_rls_context(tenant.id, local=False)
            m, _ = TenantMembership.objects.update_or_create(
                user=u, tenant=tenant,
                defaults={'role': 'rehab_admin', 'is_rehab_admin': True},
            )
            role_obj = Role.objects.filter(name__iexact='Rehab Administrator', tenant=tenant).first()
            if role_obj:
                m.roles.set([role_obj])
            self.stdout.write(f'  + {slug} membership: rehab_admin')

    def _ensure_pharmacist_role(self, tenant):
        """Create Pharmacist role if missing (not provisioned by default)."""
        from authorization.models import Permission
        role, created = Role.objects.get_or_create(
            name='Pharmacist', tenant=tenant,
        )
        if created:
            codenames = [
                'patient.read', 'clinical.read',
                'inventory.read', 'inventory.write',
                'vitals.read', 'billing.read',
            ]
            perms = Permission.objects.filter(codename__in=codenames)
            role.permissions.set(perms)
            self.stdout.write(f'  Created Pharmacist role for {tenant.subdomain} ({perms.count()} perms)')
        return role

    def _create_tenant_users(self, tenants):
        for slug, spec in TENANT_USERS.items():
            tenant = tenants[slug]
            set_rls_context(tenant.id, local=False)
            for (username, email, role_char, role_name, first, last, is_rehab_admin) in spec['users']:
                with transaction.atomic():
                    u, created = User.objects.update_or_create(
                        username=username,
                        defaults={
                            'email': email,
                            'first_name': first,
                            'last_name': last,
                            'is_active': True,
                        },
                    )
                    u.set_password(spec['password'])
                    u.save()
                    UserProfile.objects.get_or_create(user=u)

                    membership, _ = TenantMembership.objects.update_or_create(
                        user=u, tenant=tenant,
                        defaults={'role': role_char, 'is_rehab_admin': is_rehab_admin},
                    )
                    if role_name == 'Pharmacist':
                        role_obj = self._ensure_pharmacist_role(tenant)
                    else:
                        role_obj = Role.objects.filter(name__iexact=role_name, tenant=tenant).first()
                    if role_obj:
                        membership.roles.set([role_obj])
                        self.stdout.write(f'    → attached role: {role_obj.name}')
                    else:
                        self.stdout.write(self.style.ERROR(
                            f'    ERROR: role "{role_name}" not found for {slug}'
                        ))
                    self.stdout.write(
                        f'  {"Created" if created else "Updated"}: {username} ({role_char})'
                    )

    def _print_credentials(self):
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('TEST CREDENTIALS — SAVE TO GOOGLE DOCS'))
        self.stdout.write('=' * 70)
        self.stdout.write('\n[PLATFORM SUPER ADMIN]')
        self.stdout.write(f'  Tenant field: weiraro    (literal — not a real tenant)')
        self.stdout.write(f'  Username:     {PLATFORM_USER["username"]}')
        self.stdout.write(f'  Password:     {PLATFORM_USER["password"]}')

        for slug, spec in TENANT_USERS.items():
            self.stdout.write(f'\n[{slug.upper()} FACILITY]  tenant field: {slug}')
            for (username, _, role_char, _, _, _, _) in spec['users']:
                self.stdout.write(
                    f'  {username:25s}  {spec["password"]:20s}  {role_char}'
                )
        self.stdout.write('\n' + '=' * 70)
