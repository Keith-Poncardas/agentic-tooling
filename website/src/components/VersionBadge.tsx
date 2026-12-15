interface VersionBadgeProps {
  label: string;
  variant?: 'indigo' | 'emerald' | 'slate';
  className?: string;
}

const VARIANT_CLASSES: Record<NonNullable<VersionBadgeProps['variant']>, string> = {
  indigo:
    'border-indigo-200/80 bg-indigo-50 text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-500/15 dark:text-indigo-300',
  emerald:
    'border-emerald-200/80 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/15 dark:text-emerald-300',
  slate:
    'border-slate-200 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300',
};

export function VersionBadge({
  label,
  variant = 'indigo',
  className = '',
}: VersionBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold tracking-tight ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {label}
    </span>
  );
}
