import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '../api/client';

export type BedOccupant = {
  admission_id: number;
  patient_id: number;
  patient_name: string;
};

export type BedMapBed = {
  id: number;
  bed_number: string;
  bed_type: 'single' | 'bunk_top' | 'bunk_bottom';
  status: 'available' | 'occupied' | 'maintenance' | 'reserved';
  display_label: string;
  occupant: BedOccupant | null;
  bunk_pair: number | null;
};

export type BedMapRoom = {
  id: number;
  name: string;
  room_type: 'ward' | 'private' | 'icu' | 'other';
  floor: number | null;
  beds: BedMapBed[];
};

export type BedMapResponse = { rooms: BedMapRoom[] };

// ── Queries ─────────────────────────────────────────────────────────
export function useBedMap() {
  return useQuery({
    queryKey: ['bed-map'],
    queryFn: () => api.get('/bed-map/').then((r) => r.data as BedMapResponse),
    staleTime: 15_000,
  });
}

// ── Mutations ───────────────────────────────────────────────────────
export function useAssignBed() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ bedId, admissionId }: { bedId: number; admissionId: number }) =>
      api.post(`/beds/${bedId}/assign/`, { admission_id: admissionId }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['bed-map'] });
      qc.invalidateQueries({ queryKey: ['admissions'] });
      qc.invalidateQueries({ queryKey: ['patients'] });
    },
  });
}

export function useReleaseBed() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ bedId, transferReason }: { bedId: number; transferReason?: string }) =>
      api.post(`/beds/${bedId}/release/`, { transfer_reason: transferReason || '' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['bed-map'] }),
  });
}

export function useTransferBed() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      fromBedId,
      toBedId,
      transferReason,
    }: {
      fromBedId: number;
      toBedId: number;
      transferReason: string;
    }) =>
      api.post(`/beds/${fromBedId}/transfer/`, {
        to_bed_id: toBedId,
        transfer_reason: transferReason,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['bed-map'] }),
  });
}
