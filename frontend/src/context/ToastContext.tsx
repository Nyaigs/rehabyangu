import React, { createContext, useContext, useState, useCallback, ReactNode } from 'react';
import { CheckCircleIcon, XCircleIcon, ExclamationTriangleIcon, InformationCircleIcon } from '@heroicons/react/24/outline';

type ToastType = 'success' | 'error' | 'warning' | 'info';

interface Toast {
  id: string;
  type: ToastType;
  message: string;
  duration: number;
}

interface ToastContextType {
  showToast: (message: string, type?: ToastType, duration?: number) => void;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);
const MAX_TOASTS = 5;

export const ToastProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const showToast = useCallback((message: string, type: ToastType = 'info', duration: number = 4000) => {
    const id =
      typeof crypto !== 'undefined' && 'randomUUID' in crypto
        ? crypto.randomUUID()
        : Math.random().toString(36).substring(2, 9);

    setToasts((prev) => {
      const next = [...prev, { id, type, message, duration }];
      return next.length > MAX_TOASTS ? next.slice(next.length - MAX_TOASTS) : next;
    });

    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, duration);
  }, []);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  // Design tokens per type — matches Button/Badge/ErrorBanner pattern
  const config: Record<ToastType, { icon: ReactNode; tone: string }> = {
    success: { icon: <CheckCircleIcon className="h-4 w-4 text-accent" aria-hidden="true" />,      tone: 'border-accent/30 bg-accent-subtle' },
    error:   { icon: <XCircleIcon className="h-4 w-4 text-danger" aria-hidden="true" />,         tone: 'border-danger/30 bg-danger-subtle' },
    warning: { icon: <ExclamationTriangleIcon className="h-4 w-4 text-warning" aria-hidden="true" />, tone: 'border-warning/30 bg-warning-subtle' },
    info:    { icon: <InformationCircleIcon className="h-4 w-4 text-primary" aria-hidden="true" />, tone: 'border-primary/30 bg-primary-subtle' },
  };

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      {/* aria-live: screen readers announce new toasts. role=alert for errors. */}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2"
      >
        {toasts.map((t) => (
          <div
            key={t.id}
            role={t.type === 'error' ? 'alert' : 'status'}
            className={`pointer-events-auto flex items-start gap-3 rounded-card border p-3 text-secondary shadow-modal transition-all duration-200 animate-slideUp ${config[t.type].tone}`}
          >
            <span className="mt-0.5 shrink-0">{config[t.type].icon}</span>
            <span className="flex-1 text-ink-primary">{t.message}</span>
            <button
              type="button"
              onClick={() => removeToast(t.id)}
              aria-label="Dismiss notification"
              className="-m-1 grid h-7 w-7 shrink-0 place-items-center rounded-btn text-ink-secondary hover:bg-secondary-100 hover:text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <XCircleIcon className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context;
};
