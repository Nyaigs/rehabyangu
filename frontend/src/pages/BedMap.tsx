import { useState } from 'react';
import { useBedMap, type BedMapBed, type BedMapRoom } from '../hooks/useBedMap';
import { BedModals, type BedModalMode } from '../components/BedModals';
import { ErrorBanner } from '../components/ErrorBanner';
import { EmptyState } from '../components/EmptyState';
import { SkeletonCard } from '../components/Skeleton';

const statusTone: Record<BedMapBed['status'], string> = {
  available: 'border-accent/40 bg-accent-subtle text-accent-700 hover:border-accent hover:shadow-card',
  occupied: 'border-danger/40 bg-danger-subtle text-danger hover:border-danger hover:shadow-card',
  maintenance: 'border-warning/40 bg-warning-subtle text-warning hover:border-warning hover:shadow-card',
  reserved: 'border-border bg-secondary-100 text-ink-secondary hover:border-border-strong hover:shadow-card',
};

const statusDot: Record<BedMapBed['status'], string> = {
  available: 'bg-accent',
  occupied: 'bg-danger',
  maintenance: 'bg-warning',
  reserved: 'bg-secondary-400',
};

const statusLabel: Record<BedMapBed['status'], string> = {
  available: 'Available',
  occupied: 'Occupied',
  maintenance: 'Maintenance',
  reserved: 'Reserved',
};

function BedButton({ bed, onClick }: { bed: BedMapBed; onClick?: () => void }) {
  const tooltip = bed.occupant
    ? `${bed.display_label} · ${bed.occupant.patient_name} (admission #${bed.occupant.admission_id})`
    : `${bed.display_label} · ${statusLabel[bed.status]}`;

  const interactive = bed.status === 'available' || bed.status === 'occupied';

  return (
    <button
      type="button"
      title={tooltip}
      aria-label={tooltip}
      onClick={interactive ? onClick : undefined}
      disabled={!interactive}
      className={`flex w-full flex-col rounded-card border p-3 text-left transition-all duration-150 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-default disabled:hover:shadow-none ${statusTone[bed.status]}`}
    >
      <span className="flex items-center justify-between gap-2">
        <span className="text-caption font-semibold uppercase tracking-[.06em]">
          {bed.display_label}
        </span>
        <span aria-hidden="true" className={`h-2 w-2 rounded-full ${statusDot[bed.status]}`} />
      </span>
      <span className="mt-1 text-xs capitalize">{statusLabel[bed.status]}</span>
      {bed.occupant && (
        <span className="mt-2 truncate text-xs font-medium" title={bed.occupant.patient_name}>
          {bed.occupant.patient_name}
        </span>
      )}
    </button>
  );
}

function BunkPair({
  top,
  bottom,
  onBedClick,
}: {
  top: BedMapBed;
  bottom: BedMapBed;
  onBedClick: (bed: BedMapBed) => void;
}) {
  return (
    <div className="relative flex flex-col gap-1">
      <BedButton bed={top} onClick={() => onBedClick(top)} />
      <div aria-hidden="true" className="mx-auto h-1 w-8 rounded-full bg-border-strong" />
      <BedButton bed={bottom} onClick={() => onBedClick(bottom)} />
    </div>
  );
}

function renderBeds(beds: BedMapBed[], onBedClick: (bed: BedMapBed) => void) {
  const rendered = new Set<number>();
  const out: React.ReactNode[] = [];

  for (const bed of beds) {
    if (rendered.has(bed.id)) continue;

    if (bed.bed_type === 'bunk_top' && bed.bunk_pair != null) {
      const bottom = beds.find((b) => b.id === bed.bunk_pair);
      if (bottom && bottom.bed_type === 'bunk_bottom') {
        out.push(
          <BunkPair key={`pair-${bed.id}`} top={bed} bottom={bottom} onBedClick={onBedClick} />,
        );
        rendered.add(bed.id);
        rendered.add(bottom.id);
        continue;
      }
    }
    if (bed.bed_type === 'bunk_bottom' && bed.bunk_pair != null) {
      const top = beds.find((b) => b.id === bed.bunk_pair);
      if (top && top.bed_type === 'bunk_top') {
        rendered.add(bed.id);
        continue;
      }
    }

    out.push(<BedButton key={bed.id} bed={bed} onClick={() => onBedClick(bed)} />);
    rendered.add(bed.id);
  }
  return out;
}

function RoomSection({
  room,
  onBedClick,
}: {
  room: BedMapRoom;
  onBedClick: (bed: BedMapBed) => void;
}) {
  return (
    <section className="rounded-card border border-border bg-surface p-5 shadow-card">
      <div className="mb-4 flex items-baseline justify-between gap-4">
        <h2 className="text-component-title text-ink-primary">{room.name}</h2>
        <p className="text-caption text-ink-secondary">
          {room.room_type}
          {room.floor != null ? ` · floor ${room.floor}` : ''} · {room.beds.length} bed
          {room.beds.length === 1 ? '' : 's'}
        </p>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
        {renderBeds(room.beds, onBedClick)}
      </div>
    </section>
  );
}

function Legend() {
  return (
    <div className="flex flex-wrap items-center gap-4 rounded-card border border-border bg-surface px-4 py-2.5 shadow-card">
      <span className="text-caption font-semibold uppercase tracking-[.08em] text-ink-secondary">
        Legend
      </span>
      {(Object.keys(statusLabel) as BedMapBed['status'][]).map((s) => (
        <span key={s} className="flex items-center gap-1.5 text-caption text-ink-secondary">
          <span aria-hidden="true" className={`h-2.5 w-2.5 rounded-full ${statusDot[s]}`} />
          {statusLabel[s]}
        </span>
      ))}
    </div>
  );
}

export default function BedMap() {
  const { data, isLoading, isFetching, error, refetch } = useBedMap();
  const [activeBed, setActiveBed] = useState<BedMapBed | null>(null);
  const [modalMode, setModalMode] = useState<BedModalMode | null>(null);

  const handleBedClick = (bed: BedMapBed) => {
    if (bed.status === 'available') {
      setActiveBed(bed);
      setModalMode('assign');
    } else if (bed.status === 'occupied') {
      setActiveBed(bed);
      setModalMode('actions');
    }
  };

  const closeModals = () => {
    setActiveBed(null);
    setModalMode(null);
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div>
          <h1 className="text-page-title text-ink-primary">Bed Map</h1>
          <p className="text-secondary text-ink-secondary">Loading ward layout…</p>
        </div>
        <SkeletonCard count={3} className="min-h-[120px]" />
      </div>
    );
  }

  if (error) {
    return (
      <div>
        <h1 className="text-page-title text-ink-primary">Bed Map</h1>
        <ErrorBanner onRetry={() => refetch()}>
          Could not load the bed map. Check your connection and try again.
        </ErrorBanner>
      </div>
    );
  }

  const rooms = data?.rooms ?? [];
  const totalBeds = rooms.reduce((n, r) => n + r.beds.length, 0);
  const occupied = rooms.reduce(
    (n, r) => n + r.beds.filter((b) => b.status === 'occupied').length,
    0,
  );
  const available = rooms.reduce(
    (n, r) => n + r.beds.filter((b) => b.status === 'available').length,
    0,
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-page-title text-ink-primary">Bed Map</h1>
          <p className="text-secondary text-ink-secondary">
            Click a bed to assign, release, or transfer.
          </p>
        </div>
        <div
          role="status"
          aria-live="polite"
          aria-atomic="true"
          className="text-caption text-ink-secondary"
        >
          {rooms.length} room{rooms.length === 1 ? '' : 's'} · {totalBeds} bed
          {totalBeds === 1 ? '' : 's'} · {available} available · {occupied} occupied
          {isFetching && <span className="ml-2">· refreshing…</span>}
        </div>
      </div>

      <Legend />

      {rooms.length === 0 ? (
        <EmptyState
          iconType="inbox"
          title="No rooms yet"
          description="Set up wards and beds in Admin → Rooms before admissions can be placed."
        />
      ) : (
        rooms.map((room) => <RoomSection key={room.id} room={room} onBedClick={handleBedClick} />)
      )}

      <BedModals
        bed={activeBed}
        mode={modalMode}
        rooms={rooms}
        onChangeMode={setModalMode}
        onClose={closeModals}
      />
    </div>
  );
}
