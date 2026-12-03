import { useEffect, useRef } from 'react';
import { Modal } from './Modal';
import { Button } from './Button';

interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: 'primary' | 'danger';
  isLoading?: boolean;
  onConfirm: () => void | Promise<void>;
}

/**
 * Standard confirmation dialog for destructive or irreversible actions
 * (release bed, transfer patient, delete record, discharge). Wraps the
 * existing Radix `Modal` so focus trap, ESC, and aria come for free.
 *
 * Safety default: for `tone="danger"`, focus stays on Cancel. The user
 * must actively Tab to Confirm — prevents accidental Enter-dismissal.
 */
export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  tone = 'primary',
  isLoading = false,
  onConfirm,
}: ConfirmDialogProps) {
  const confirmRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (open && tone !== 'danger') {
      const t = setTimeout(() => confirmRef.current?.focus(), 0);
      return () => clearTimeout(t);
    }
  }, [open, tone]);

  return (
    <Modal
      open={open}
      onOpenChange={isLoading ? () => {} : onOpenChange}
      title={title}
    >
      <p className="mb-6 text-body text-ink-secondary">{description}</p>
      <div className="flex justify-end gap-3">
        <Button
          variant="secondary"
          onClick={() => onOpenChange(false)}
          disabled={isLoading}
        >
          {cancelLabel}
        </Button>
        <Button
          ref={confirmRef}
          variant={tone === 'danger' ? 'danger' : 'primary'}
          onClick={() => void onConfirm()}
          isLoading={isLoading}
        >
          {confirmLabel}
        </Button>
      </div>
    </Modal>
  );
}
