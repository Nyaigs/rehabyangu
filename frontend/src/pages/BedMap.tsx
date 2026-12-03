import { useBedMap, type BedMapBed } from '../hooks/useBedMap';
import { ErrorBanner } from '../components/ErrorBanner';
import { EmptyState } from '../components/EmptyState';
import { SkeletonCard } from '../components/Skeleton';

const statusTone: Record<BedMapBed['status'], string> = {
  available: 'border-accent/40 bg-accent-subtle text-accent-700',
  occupied: 'border-danger/40 bg-danger-subtle text-danger',
  maintenance: 'border-warning/40 bg-warning-subtle text-warning',
  reserved: 'border-border bg-secondary-100 text-ink-secondary',
};

export default function BedMap() {
  const { data, isLoading, error, refetch } = useBedMap();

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

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4">
        <div>
          <h1 className="text-page-title text-ink-primary">Bed Map</h1>
          <p className="text-secondary text-ink-secondary">
            Live occupancy across every room in this facility.
          </p>
        </div>
      </div>

      {rooms.length === 0 ? (
        <EmptyState
          iconType="inbox"
          title="No rooms yet"
          description="Set up wards and beds in Admin → Rooms before admissions can be placed."
        />
      ) : (
        rooms.map((room) => (
          <section key={room.id} className="rounded-card border border-border bg-surface p-5 shadow-card">
            <div className="mb-4 flex items-baseline justify-between gap-4">
              <h2 className="text-component-title text-ink-primary">{room.name}</h2>
              <p className="text-caption text-ink-secondary">
                {room.room_type}
                {room.floor != null ? ` · floor ${room.floor}` : ''} · {room.beds.length} bed
                {room.beds.length === 1 ? '' : 's'}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
              {room.beds.map((bed) => (
                <div
                  key={bed.id}
                  className={`rounded-card border p-3 text-left transition ${statusTone[bed.status]}`}
                >
                  <p className="text-caption font-semibold uppercase tracking-[.06em]">
                    {bed.display_label}
                  </p>
                  <p className="mt-1 text-xs capitalize">{bed.status}</p>
                  {bed.occupant && (
                    <p className="mt-2 truncate text-xs font-medium" title={bed.occupant.patient_name}>
                      {bed.occupant.patient_name}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </section>
        ))
      )}

      <p className="text-caption text-ink-secondary">
        B3.1: live data wired. Interactive assign / release / transfer + bunk stacking land in
        B3.2–B3.3.
      </p>
    </div>
  );
}
