from rest_framework import serializers
from .models import Room, Bed, BedAssignment


class RoomSerializer(serializers.ModelSerializer):
    bed_count = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'name', 'room_type', 'floor', 'is_active', 'bed_count', 'created_at', 'updated_at']
        read_only_fields = ('created_at', 'updated_at')

    def get_bed_count(self, obj):
        return obj.beds.filter(is_active=True).count()

    def validate_name(self, value):
        tenant = self.context['request'].tenant
        qs = Room.objects.filter(tenant=tenant, name=value)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError('A room with this name already exists.')
        return value


class BedSerializer(serializers.ModelSerializer):
    room_name = serializers.CharField(source='room.name', read_only=True)
    display_label = serializers.CharField(read_only=True)
    current_occupant = serializers.SerializerMethodField()

    class Meta:
        model = Bed
        fields = ['id', 'room', 'room_name', 'bed_number', 'bed_type',
                  'bunk_pair', 'status', 'is_active', 'notes',
                  'display_label', 'current_occupant', 'created_at', 'updated_at']
        read_only_fields = ('status', 'created_at', 'updated_at')

    def get_current_occupant(self, obj):
        active = obj.assignments.filter(released_at__isnull=True).select_related('admission__patient').first()
        if not active:
            return None
        p = active.admission.patient
        return {'admission_id': active.admission.id,
                'patient_id': p.id,
                'patient_name': f'{p.first_name} {p.last_name}'}

    def validate(self, attrs):
        tenant = self.context['request'].tenant
        room = attrs.get('room') or (self.instance.room if self.instance else None)
        if room and room.tenant_id != tenant.id:
            raise serializers.ValidationError({'room': 'Room must belong to this tenant.'})

        bunk_pair = attrs.get('bunk_pair')
        bed_type = attrs.get('bed_type') or (self.instance.bed_type if self.instance else None)

        if bunk_pair:
            if bunk_pair.tenant_id != tenant.id:
                raise serializers.ValidationError({'bunk_pair': 'Bunk pair must be in the same tenant.'})
            if room and bunk_pair.room_id != room.id:
                raise serializers.ValidationError({'bunk_pair': 'Bunk pair must be in the same room.'})
            if bunk_pair.bed_type == bed_type:
                raise serializers.ValidationError({'bunk_pair': 'Bunk pair must have the opposite bed_type.'})
            siblings = Bed.objects.filter(bunk_pair=bunk_pair)
            if self.instance:
                siblings = siblings.exclude(id=self.instance.id)
            if siblings.exists():
                raise serializers.ValidationError({'bunk_pair': 'That bed is already paired with another bed.'})
        return attrs


class BedMapBedSerializer(serializers.ModelSerializer):
    display_label = serializers.CharField(read_only=True)
    occupant = serializers.SerializerMethodField()

    class Meta:
        model = Bed
        fields = ['id', 'bed_number', 'bed_type', 'status', 'display_label', 'occupant', 'bunk_pair']

    def get_occupant(self, obj):
        active = obj.assignments.filter(released_at__isnull=True).select_related('admission__patient').first()
        if not active:
            return None
        p = active.admission.patient
        return {'admission_id': active.admission.id,
                'patient_id': p.id,
                'patient_name': f'{p.first_name} {p.last_name}'}


class BedMapRoomSerializer(serializers.ModelSerializer):
    beds = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'name', 'room_type', 'floor', 'beds']

    def get_beds(self, obj):
        beds = obj.beds.filter(is_active=True).order_by('bed_number')
        return BedMapBedSerializer(beds, many=True, context=self.context).data
