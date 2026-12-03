"""Seed demo rooms, beds, patients, and active admissions for bed-map testing."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from tenants.models import Tenant
from patients.models import Room, Bed, Patient, Admission
from users.rls import set_rls_context



class Command(BaseCommand):
    help = "Seed demo rooms, beds, patients, and admissions for testing the bed map."

    def add_arguments(self, parser):
        parser.add_argument('--tenant', required=True, help='Tenant slug (subdomain)')
        parser.add_argument('--clean', action='store_true', help='Delete DEMO-* data first')

    def handle(self, *args, **opts):
        slug = opts['tenant']
        try:
            tenant = Tenant.objects.get(subdomain=slug)
        except Tenant.DoesNotExist:
            raise CommandError(f"Tenant '{slug}' not found.")

        with transaction.atomic():
            set_rls_context(tenant.id, local=False)

            if opts['clean']:
                Admission.objects.filter(tenant=tenant, admission_number__startswith='DEMO-').delete()
                Patient.objects.filter(tenant=tenant, first_name__in=['Alice', 'Brian', 'Carol']).delete()
                Bed.objects.filter(tenant=tenant, notes='demo').delete()
                Room.objects.filter(tenant=tenant, name__in=['Ward A', 'Private 101']).delete()
                self.stdout.write(self.style.WARNING('Cleaned demo data.'))

            ward, _ = Room.objects.get_or_create(
                tenant=tenant, name='Ward A',
                defaults={'room_type': 'ward', 'floor': 1, 'is_active': True},
            )
            private, _ = Room.objects.get_or_create(
                tenant=tenant, name='Private 101',
                defaults={'room_type': 'private', 'floor': 1, 'is_active': True},
            )
            for n in ['A', 'B', 'C', 'D']:
                Bed.objects.get_or_create(
                    tenant=tenant, room=ward, bed_number=n,
                    defaults={'bed_type': 'single', 'status': 'available', 'notes': 'demo'},
                )
            top, _ = Bed.objects.get_or_create(
                tenant=tenant, room=ward, bed_number='E-top',
                defaults={'bed_type': 'bunk_top', 'status': 'available', 'notes': 'demo'},
            )
            bottom, _ = Bed.objects.get_or_create(
                tenant=tenant, room=ward, bed_number='E-bottom',
                defaults={'bed_type': 'bunk_bottom', 'status': 'available', 'notes': 'demo'},
            )
            top.bunk_pair = bottom; top.save()
            bottom.bunk_pair = top; bottom.save()
            for n in ['101-A', '101-B']:
                Bed.objects.get_or_create(
                    tenant=tenant, room=private, bed_number=n,
                    defaults={'bed_type': 'single', 'status': 'available', 'notes': 'demo'},
                )

            demo = [
                ('Alice', 'Wanjiku', 'F', '1990-03-15'),
                ('Brian', 'Otieno', 'M', '1985-07-22'),
                ('Carol', 'Mutua', 'F', '1992-11-08'),
            ]
            for i, (first, last, gender, dob) in enumerate(demo, start=1):
                patient = Patient.objects.filter(
                    tenant=tenant, first_name=first, last_name=last,
                ).first()
                if not patient:
                    patient = Patient.objects.create(
                        tenant=tenant, first_name=first, last_name=last,
                        gender=gender, date_of_birth=dob,
                        status='active', care_type='inpatient',
                    )
                adm, _ = Admission.objects.get_or_create(
                    tenant=tenant, patient=patient,
                    defaults={
                        'admission_number': f'DEMO-{slug}-{i:03d}',
                        'intake_date': timezone.now(),
                        'status': 'admitted',
                    },
                )
                self.stdout.write(f'  {first} {last} → admission #{adm.id} ({adm.admission_number})')

            self.stdout.write(self.style.SUCCESS(
                f"\nSeeded: rooms={Room.objects.filter(tenant=tenant).count()}, "
                f"beds={Bed.objects.filter(tenant=tenant).count()}, "
                f"admissions={Admission.objects.filter(tenant=tenant, status='admitted').count()}"
            ))
