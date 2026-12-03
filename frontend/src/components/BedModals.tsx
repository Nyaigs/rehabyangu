import { useMemo, useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Modal } from './ui/Modal';
import { Button } from './ui/Button';
import { useToast } from '../context/ToastContext';
import api from '../api/client';
import {
  useAssignBed,
  useReleaseBed,
  useTransferBed,
  type BedMapBed,
  type BedMapRoom,
} from '../hooks/useBedMap';

export type BedModalMode = 'assign' | 'actions' | 'release' | 'transfer';

// ── Helpers ────────────────────────────────────────────────────────
type Admission = {
  id: number;
  admission_number?: string;
  patient_id?: number;
  patient_name?: string;
  patient?: { id: number; first_name: string; last_name: string } | number;
  intake_date?: string;
};

function getPatientName(a: Admission): string {
  if (a.patient_name) return a.patient_name;
  if (typeof a.patient === 'object' && a.patient) {
    return `${a.patient.first_name} ${a.patient.last_name}`.trim();
  }
  return `Patient #${a.patient_id ?? a.patient ?? '—'}`;
}

function errMessage(err: unknown, fallback: string): string {
  const e = err as { response?: { data?: { error?: string; detail?: string } } };
  return e?.response?.data?.error || e?.response?.data?.detail || fallback;
}

// ── AssignBedModal ─────────────────────────────────────────────────
function AssignBedModal({
  bed,
  open,
  onOpenChange,
}: {
  bed: BedMapBed;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { showToast } = useToast();
  const assign = useAssignBed();
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<number | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['admissions', 'active'],
    queryFn: () =>
      api.get('/admissions/', { params: { status: 'admitted', page_size: 200 } }).then((r) => r.data),
    enabled: open,
  });

  const admissions: Admission[] = useMemo(() => {
    if (!data) return [];
    if (Array.isArray(data)) return data;
    if (Array.isArray(data.results)) return data.results;
    return [];
  }, [data]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return admissions;
    return admissions.filter((a) => {
      const name = getPatientName(a).toLowerCase();
      return name.includes(q) || String(a.admission_number ?? '').includes(q);
    });
  }, [admissions, search]);

  const handleConfirm = async () => {
    if (!selected) return;
    try {
      await assign.mutateAsync({ bedId: bed.id, admissionId: selected });
      showToast(`${bed.display_label} assigned`, 'success');
      onOpenChange(false);
    } catch (err) {
      showToast(errMessage(err, 'Could not assign bed'), 'error');
    }
  };

  return (
    <Modal open={open} onOpenChange={onOpenChange} title={`Assign ${bed.display_label}`}>
      <div className="space-y-4">
        <p className="text-secondary text-ink-secondary">
          Pick an active admission to place in this bed.
        </p>

        <input
          type="search"
          placeholder="Search by patient name or admission #"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="input-field"
        />

        <div className="max-h-64 overflow-y-auto rounded-card border border-border">
          {isLoading && <p className="p-4 text-secondary text-ink-secondary">Loading admissions…</p>}
          {error && <p className="p-4 text-secondary text-danger">Could not load admissions.</p>}
          {!isLoading && !error && filtered.length === 0 && (
            <p className="p-4 text-secondary text-ink-secondary">
              {admissions.length === 0 ? 'No active admissions.' : 'No matches.'}
            </p>
          )}
          {filtered.map((a) => {
            const active = selected === a.id;
            return (
              <button
                key={a.id}
                type="button"
                onClick={() => setSelected(a.id)}
                className={`flex w-full items-center justify-between gap-3 border-b border-border px-4 py-3 text-left last:border-b-0 ${
                  active ? 'bg-primary-subtle' : 'hover:bg-secondary-50'
                }`}
              >
                <span className="min-w-0">
                  <span className="block truncate text-sm font-semibold text-ink-primary">
                    {getPatientName(a)}
                  </span>
                  {a.admission_number && (
                    <span className="block font-mono text-xs text-ink-secondary">
                      {a.admission_number}
                    </span>
                  )}
                </span>
                <span
                  aria-hidden="true"
                  className={`h-2 w-2 shrink-0 rounded-full ${active ? 'bg-primary' : 'bg-secondary-300'}`}
                />
              </button>
            );
          })}
        </div>

        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => onOpenChange(false)} disabled={assign.isPending}>
            Cancel
          </Button>
          <Button onClick={handleConfirm} isLoading={assign.isPending} disabled={!selected}>
            Assign bed
          </Button>
        </div>
      </div>
    </Modal>
  );
}

// ── BedActionsModal (occupied bed) ────────────────────────────────
function BedActionsModal({
  bed,
  open,
  onOpenChange,
  onRelease,
  onTransfer,
}: {
  bed: BedMapBed;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onRelease: () => void;
  onTransfer: () => void;
}) {
  return (
    <Modal open={open} onOpenChange={onOpenChange} title={`Manage ${bed.display_label}`}>
      <div className="space-y-4">
        {bed.occupant && (
          <div className="rounded-card border border-border bg-secondary-50 p-4">
            <p className="text-sm font-semibold text-ink-primary">{bed.occupant.patient_name}</p>
            <p className="font-mono text-xs text-ink-secondary">
              Admission #{bed.occupant.admission_id}
            </p>
          </div>
        )}
        <div className="grid gap-3">
          <Button onClick={onTransfer} variant="secondary">
            Transfer to another bed
          </Button>
          <Button onClick={onRelease} variant="danger">
            Release bed
          </Button>
        </div>
      </div>
    </Modal>
  );
}

// ── ReleaseBedModal ───────────────────────────────────────────────
function ReleaseBedModal({
  bed,
  open,
  onOpenChange,
}: {
  bed: BedMapBed;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { showToast } = useToast();
  const release = useReleaseBed();
  const [reason, setReason] = useState('');

  const handleConfirm = async () => {
    try {
      await release.mutateAsync({ bedId: bed.id, transferReason: reason.trim() || undefined });
      showToast(`${bed.display_label} released`, 'success');
      onOpenChange(false);
    } catch (err) {
      showToast(errMessage(err, 'Could not release bed'), 'error');
    }
  };

  return (
    <Modal open={open} onOpenChange={onOpenChange} title={`Release ${bed.display_label}`}>
      <div className="space-y-4">
        {bed.occupant && (
          <p className="text-secondary text-ink-secondary">
            Release{' '}
            <span className="font-semibold text-ink-primary">{bed.occupant.patient_name}</span>{' '}
            from this bed. The bed will become available for the next admission.
          </p>
        )}
        <label className="block">
          <span className="form-label">Reason (optional)</span>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="input-field min-h-20"
            placeholder="e.g. Discharged, moved to ICU…"
            maxLength={500}
          />
        </label>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => onOpenChange(false)} disabled={release.isPending}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleConfirm} isLoading={release.isPending}>
            Release bed
          </Button>
        </div>
      </div>
    </Modal>
  );
}

// ── TransferBedModal ──────────────────────────────────────────────
function TransferBedModal({
  bed,
  rooms,
  open,
  onOpenChange,
}: {
  bed: BedMapBed;
  rooms: BedMapRoom[];
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { showToast } = useToast();
  const transfer = useTransferBed();
  const [targetId, setTargetId] = useState<number | null>(null);
  const [reason, setReason] = useState('');

  const availableByRoom = useMemo(
    () =>
      rooms
        .map((room) => ({
          room,
          beds: room.beds.filter((b) => b.status === 'available' && b.id !== bed.id),
        }))
        .filter((group) => group.beds.length > 0),
    [rooms, bed.id],
  );

  const handleConfirm = async () => {
    if (!targetId) return;
    if (reason.trim().length < 3) {
      showToast('Please give a reason (min 3 characters)', 'warning');
      return;
    }
    try {
      await transfer.mutateAsync({
        fromBedId: bed.id,
        toBedId: targetId,
        transferReason: reason.trim(),
      });
      showToast(`${bed.display_label} transferred`, 'success');
      onOpenChange(false);
    } catch (err) {
      showToast(errMessage(err, 'Could not transfer bed'), 'error');
    }
  };

  return (
    <Modal open={open} onOpenChange={onOpenChange} title={`Transfer from ${bed.display_label}`}>
      <div className="space-y-4">
        {bed.occupant && (
          <p className="text-secondary text-ink-secondary">
            Moving{' '}
            <span className="font-semibold text-ink-primary">{bed.occupant.patient_name}</span>.
            Pick the target bed — the release and re-assignment happen atomically.
          </p>
        )}

        <div className="max-h-56 overflow-y-auto rounded-card border border-border">
          {availableByRoom.length === 0 ? (
            <p className="p-4 text-secondary text-ink-secondary">No other available beds.</p>
          ) : (
            availableByRoom.map(({ room, beds }) => (
              <div key={room.id} className="border-b border-border last:border-b-0">
                <p className="bg-secondary-50 px-4 py-2 text-caption font-semibold uppercase tracking-[.06em] text-ink-secondary">
                  {room.name}
                </p>
                {beds.map((b) => {
                  const active = targetId === b.id;
                  return (
                    <button
                      key={b.id}
                      type="button"
                      onClick={() => setTargetId(b.id)}
                      className={`flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left ${
                        active ? 'bg-primary-subtle' : 'hover:bg-secondary-50'
                      }`}
                    >
                      <span className="text-sm text-ink-primary">{b.display_label}</span>
                      <span
                        aria-hidden="true"
                        className={`h-2 w-2 rounded-full ${active ? 'bg-primary' : 'bg-secondary-300'}`}
                      />
                    </button>
                  );
                })}
              </div>
            ))
          )}
        </div>

        <label className="block">
          <span className="form-label">Reason</span>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="input-field min-h-20"
            placeholder="e.g. Needs closer monitoring"
            maxLength={500}
            required
          />
        </label>

        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => onOpenChange(false)} disabled={transfer.isPending}>
            Cancel
          </Button>
          <Button
            onClick={handleConfirm}
            isLoading={transfer.isPending}
            disabled={!targetId || reason.trim().length < 3}
          >
            Transfer
          </Button>
        </div>
      </div>
    </Modal>
  );
}

// ── BedModals (dispatcher) ────────────────────────────────────────
export function BedModals({
  bed,
  mode,
  rooms,
  onChangeMode,
  onClose,
}: {
  bed: BedMapBed | null;
  mode: BedModalMode | null;
  rooms: BedMapRoom[];
  onChangeMode: (mode: BedModalMode) => void;
  onClose: () => void;
}) {
  if (!bed || !mode) return null;

  const handleOpenChange = (open: boolean) => {
    if (!open) onClose();
  };

  let content: ReactNode = null;
  if (mode === 'assign') content = <AssignBedModal bed={bed} open onOpenChange={handleOpenChange} />;
  else if (mode === 'actions')
    content = (
      <BedActionsModal
        bed={bed}
        open
        onOpenChange={handleOpenChange}
        onRelease={() => onChangeMode('release')}
        onTransfer={() => onChangeMode('transfer')}
      />
    );
  else if (mode === 'release') content = <ReleaseBedModal bed={bed} open onOpenChange={handleOpenChange} />;
  else if (mode === 'transfer')
    content = <TransferBedModal bed={bed} rooms={rooms} open onOpenChange={handleOpenChange} />;

  return <>{content}</>;
}
