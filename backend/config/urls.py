from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from patients.views import (
    PatientViewSet,
    RequestDischargeView,
    ApproveDischargeView,
    RejectDischargeView,
    PendingDischargesView,
    DischargedPatientsView,
    AdmissionViewSet,
    TreatmentPlanViewSet,
    TreatmentGoalViewSet,
)
from patients.bed_views import (
    RoomViewSet, BedViewSet, BedMapView,
    AssignBedView, ReleaseBedView, TransferBedView,
)
from sponsors.views import SponsorViewSet
from users.views import StaffListView, CreateStaffView, StaffDetailView
from appointments.views import AppointmentViewSet
from clinical.views import ClinicalNoteViewSet
from inventory.views import InventoryItemViewSet
from billing.views import ChargePatientView, PatientBillView, InvoiceDownloadByTokenView
from tenants.views import (
    TenantListView,
    CreateTenantView,
    TenantStatsView,
    ToggleTenantStatusView,
    ExtendTrialView,
    TenantStaffListView,
    TenantConfigView,
)
from .views import UserListView, CurrentUserView, TenantMediaView
from users.views_auth import TenantTokenObtainPairView, TenantTokenRefreshView, LogoutView, InvitationAcceptView
from users.views import TenantAuditLogView
from users.views_mfa import MfaSetupView, MfaConfirmView, MfaPolicyView
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from rest_framework.permissions import IsAdminUser

router = DefaultRouter()
router.register(r'patients', PatientViewSet, basename='patient')
router.register(r'rooms', RoomViewSet, basename='room')
router.register(r'beds', BedViewSet, basename='bed')
router.register(r'admissions', AdmissionViewSet, basename='admission')
router.register(r'treatment-plans', TreatmentPlanViewSet, basename='treatment-plan')
router.register(r'treatment-goals', TreatmentGoalViewSet, basename='treatment-goal')
router.register(r'sponsors', SponsorViewSet, basename='sponsor')
router.register(r'appointments', AppointmentViewSet, basename='appointment')
router.register(r'clinical-notes', ClinicalNoteViewSet, basename='clinical-note')
router.register(r'inventory', InventoryItemViewSet, basename='inventory-item')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/', include('vitals.urls')),
    path('api/', include('medications.urls')),
    path('api/', include('billing.urls')),   # includes charge, patient-bill, invoices, etc.
    path('api/', include('subscriptions.urls')),
    path('api/', include('reports.urls')),
    path('api/', include('authorization.urls')),
    path('api/', include('tenants.urls')),
    path('api/users/', UserListView.as_view(), name='user-list'),
    path('api/users/me/', CurrentUserView.as_view(), name='current-user'),
    path('api/staff/', StaffListView.as_view(), name='staff-list'),
    path('api/staff/create/', CreateStaffView.as_view(), name='staff-create'),
    path('api/staff/<int:pk>/', StaffDetailView.as_view(), name='staff-detail'),
    path('api/charge/', ChargePatientView.as_view(), name='charge-patient'),
    path('api/patient-bill/<int:patient_id>/', PatientBillView.as_view(), name='patient-bill'),
    path('api/patients/<int:pk>/request-discharge/', RequestDischargeView.as_view(), name='request-discharge'),
    path('api/discharge-requests/<int:pk>/approve/', ApproveDischargeView.as_view(), name='approve-discharge'),
    path('api/discharge-requests/<int:pk>/reject/', RejectDischargeView.as_view(), name='reject-discharge'),
    path('api/discharge-requests/pending/', PendingDischargesView.as_view(), name='pending-discharges'),
    path('api/discharged-patients/', DischargedPatientsView.as_view(), name='discharged-patients'),
    # Secure invoice download (public, token-based)
    path('invoice/download/<uuid:token>/', InvoiceDownloadByTokenView.as_view(), name='download-invoice-token'),
    # Auth
    path('api/token/', TenantTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TenantTokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/invitations/accept/', InvitationAcceptView.as_view(), name='invitation-accept'),
    path('api/mfa/setup/', MfaSetupView.as_view(), name='mfa-setup'),
    path('api/mfa/devices/<int:pk>/confirm/', MfaConfirmView.as_view(), name='mfa-confirm'),
    path('api/mfa/policy/', MfaPolicyView.as_view(), name='mfa-policy'),
    path('api/audit-logs/', TenantAuditLogView.as_view(), name='tenant_audit_logs'),
    path('media/<path:path>', TenantMediaView.as_view(), name='tenant-media'),
    # OpenAPI schema — restricted to staff/admin, not public.
    path('api/schema/', SpectacularAPIView.as_view(permission_classes=[IsAdminUser]), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[IsAdminUser]), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema', permission_classes=[IsAdminUser]), name='redoc'),
    path('api/bed-map/', BedMapView.as_view(), name='bed-map'),
    path('api/beds/<int:pk>/assign/', AssignBedView.as_view(), name='bed-assign'),
    path('api/beds/<int:pk>/release/', ReleaseBedView.as_view(), name='bed-release'),
    path('api/beds/<int:pk>/transfer/', TransferBedView.as_view(), name='bed-transfer'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
