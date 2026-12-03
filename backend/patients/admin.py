from django.contrib import admin
from .models import Patient

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'phone', 'intake_date', 'status']
    search_fields = ['first_name', 'last_name', 'phone']
    list_filter = ['status', 'gender']
    ordering = ['-intake_date']

from .models import Room, Bed, BedAssignment

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'room_type', 'floor', 'is_active', 'tenant']
    search_fields = ['name']
    list_filter = ['room_type', 'is_active']

@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = ['bed_number', 'room', 'bed_type', 'status', 'is_active', 'tenant']
    search_fields = ['bed_number', 'room__name']
    list_filter = ['bed_type', 'status', 'is_active']
    raw_id_fields = ['room', 'bunk_pair']

@admin.register(BedAssignment)
class BedAssignmentAdmin(admin.ModelAdmin):
    list_display = ['bed', 'admission', 'assigned_at', 'released_at']
    list_filter = ['released_at']
    raw_id_fields = ['bed', 'admission', 'assigned_by', 'released_by']
