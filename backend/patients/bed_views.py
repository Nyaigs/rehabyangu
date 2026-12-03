from django.db import transaction, IntegrityError
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authorization.permissions import HasPermission, HasFeature
from users.permissions import IsInTenant
from users.services import audit
from .models import Room, Bed, BedAssignment, Admission
from .bed_serializers import RoomSerializer, BedSerializer, BedMapRoomSerializer


class RoomViewSet(viewsets.ModelViewSet):
    serializer_class = RoomSerializer

    def get_permissions(self):
        codename = 'bed.read' if self.action in ('list', 'retrieve') else 'bed.manage'
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission(codename)]

    def get_queryset(self):
        tenant = getattr(self.request, 'tenant', None)
        if tenant is None:
            return Room.objects.none()
        return Room.objects.filter(tenant=tenant).prefetch_related('beds')

    def perform_create(self, serializer):
        room = serializer.save(tenant=self.request.tenant)
        audit(actor=self.request.user, tenant=self.request.tenant, action='CREATE',
              request=self.request, instance=room, description=f'Created room {room.name}.')


class BedViewSet(viewsets.ModelViewSet):
    serializer_class = BedSerializer

    def get_permissions(self):
        codename = 'bed.read' if self.action in ('list', 'retrieve') else 'bed.manage'
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission(codename)]

    def get_queryset(self):
        tenant = getattr(self.request, 'tenant', None)
        if tenant is None:
            return Bed.objects.none()
        return Bed.objects.filter(tenant=tenant).select_related('room')

    def perform_create(self, serializer):
        bed = serializer.save(tenant=self.request.tenant)
        audit(actor=self.request.user, tenant=self.request.tenant, action='CREATE',
              request=self.request, instance=bed, description=f'Created bed {bed.display_label}.')


class BedMapView(APIView):
    def get_permissions(self):
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission('bed.read')]

    def get(self, request):
        tenant = request.tenant
        if tenant is None:
            return Response({'error': 'Tenant required.'}, status=400)
        rooms = Room.objects.filter(tenant=tenant, is_active=True).order_by('name')
        data = BedMapRoomSerializer(rooms, many=True, context={'request': request}).data
        return Response({'rooms': data})


class AssignBedView(APIView):
    def get_permissions(self):
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission('bed.assign')]

    def post(self, request, pk):
        tenant = request.tenant
        admission_id = request.data.get('admission_id')
        if not admission_id:
            return Response({'error': 'admission_id required.'}, status=400)

        try:
            admission = Admission.objects.get(id=admission_id, tenant=tenant, status='admitted')
        except Admission.DoesNotExist:
            return Response({'error': 'Admission not found or not active.'}, status=404)

        try:
            with transaction.atomic():
                bed = Bed.objects.select_for_update().get(id=pk, tenant=tenant, is_active=True)
                if bed.status != 'available':
                    return Response({'error': f'Bed is {bed.status}.'}, status=409)

                existing = BedAssignment.objects.filter(admission=admission, released_at__isnull=True).first()
                if existing:
                    return Response({'error': 'Admission already has an active bed. Use transfer.'}, status=409)

                assignment = BedAssignment.objects.create(
                    tenant=tenant, bed=bed, admission=admission, assigned_by=request.user,
                )
                bed.status = 'occupied'
                bed.save(update_fields=['status', 'updated_at'])

                admission.room = bed.room.name
                admission.bed = bed.display_label
                admission.save(update_fields=['room', 'bed', 'updated_at'])

                audit(actor=request.user, tenant=tenant, action='ASSIGN',
                      request=request, instance=assignment,
                      description=f'Assigned {bed.display_label} to {admission.admission_number}.')

                return Response({'id': assignment.id, 'bed': bed.display_label,
                                 'admission_id': admission.id, 'status': 'assigned'})
        except Bed.DoesNotExist:
            return Response({'error': 'Bed not found.'}, status=404)
        except IntegrityError:
            return Response({'error': 'Bed already occupied (concurrent assignment).'}, status=409)


class ReleaseBedView(APIView):
    def get_permissions(self):
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission('bed.release')]

    def post(self, request, pk):
        tenant = request.tenant
        reason = (request.data.get('transfer_reason') or '').strip()

        try:
            with transaction.atomic():
                bed = Bed.objects.select_for_update().get(id=pk, tenant=tenant)
                assignment = BedAssignment.objects.select_for_update().filter(
                    bed=bed, released_at__isnull=True
                ).first()
                if not assignment:
                    return Response({'error': 'No active assignment for this bed.'}, status=404)

                assignment.released_at = timezone.now()
                assignment.released_by = request.user
                if reason:
                    assignment.transfer_reason = reason
                assignment.save(update_fields=['released_at', 'released_by', 'transfer_reason'])

                bed.status = 'available'
                bed.save(update_fields=['status', 'updated_at'])

                audit(actor=request.user, tenant=tenant, action='RELEASE',
                      request=request, instance=assignment,
                      description=f'Released {bed.display_label} from {assignment.admission.admission_number}.')

                return Response({'id': assignment.id, 'bed': bed.display_label, 'status': 'released'})
        except Bed.DoesNotExist:
            return Response({'error': 'Bed not found.'}, status=404)


class TransferBedView(APIView):
    def get_permissions(self):
        return [IsAuthenticated(), IsInTenant(), HasFeature('patients'), HasPermission('bed.assign')]

    def post(self, request, pk):
        tenant = request.tenant
        to_bed_id = request.data.get('to_bed_id')
        reason = (request.data.get('transfer_reason') or '').strip()

        if not to_bed_id:
            return Response({'error': 'to_bed_id required.'}, status=400)
        if len(reason) < 3:
            return Response({'error': 'transfer_reason required (min 3 chars).'}, status=400)
        if int(to_bed_id) == int(pk):
            return Response({'error': 'Cannot transfer to same bed.'}, status=400)

        first_id, second_id = sorted([int(pk), int(to_bed_id)])
        try:
            with transaction.atomic():
                first = Bed.objects.select_for_update().get(id=first_id, tenant=tenant, is_active=True)
                second = Bed.objects.select_for_update().get(id=second_id, tenant=tenant, is_active=True)
                from_bed = first if first.id == int(pk) else second
                to_bed = second if first.id == int(pk) else first

                assignment = BedAssignment.objects.select_for_update().filter(
                    bed=from_bed, released_at__isnull=True
                ).first()
                if not assignment:
                    return Response({'error': 'No active assignment on source bed.'}, status=404)
                if to_bed.status != 'available':
                    return Response({'error': f'Target bed is {to_bed.status}.'}, status=409)

                admission = assignment.admission

                assignment.released_at = timezone.now()
                assignment.released_by = request.user
                assignment.transfer_reason = reason
                assignment.save(update_fields=['released_at', 'released_by', 'transfer_reason'])

                from_bed.status = 'available'
                from_bed.save(update_fields=['status', 'updated_at'])

                new_assignment = BedAssignment.objects.create(
                    tenant=tenant, bed=to_bed, admission=admission,
                    assigned_by=request.user, transfer_reason=reason,
                )
                to_bed.status = 'occupied'
                to_bed.save(update_fields=['status', 'updated_at'])

                admission.room = to_bed.room.name
                admission.bed = to_bed.display_label
                admission.save(update_fields=['room', 'bed', 'updated_at'])

                audit(actor=request.user, tenant=tenant, action='TRANSFER',
                      request=request, instance=new_assignment,
                      description=f'Transferred {admission.admission_number} from {from_bed.display_label} to {to_bed.display_label}. Reason: {reason}')

                return Response({'from_bed': from_bed.display_label,
                                 'to_bed': to_bed.display_label,
                                 'admission_id': admission.id,
                                 'new_assignment_id': new_assignment.id})
        except Bed.DoesNotExist:
            return Response({'error': 'Bed not found.'}, status=404)
        except IntegrityError:
            return Response({'error': 'Transfer conflict (concurrent operation).'}, status=409)
