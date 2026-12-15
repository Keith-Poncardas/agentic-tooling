import type { ReactNode } from 'react';
import { AlertCircle, AlertTriangle, Info, Lightbulb } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';

export type CalloutVariant = 'note' | 'tip' | 'warning' | 'important';

interface CalloutProps {
  variant?: CalloutVariant;
  title?: string;
  children: ReactNode;
}

const CALLOUT_STYLES: Record<
  CalloutVariant,
  { container: string; title: string; icon: typeof Info }
> = {
  note: {
    container:
      'border-sky-200 bg-sky-50/70 text-sky-950 dark:border-sky-500/30 dark:bg-sky-950/30 dark:text-sky-100',
    title: 'text-sky-800 dark:text-sky-300',
    icon: Info,
  },
  tip: {
    container:
      'border-emerald-200 bg-emerald-50/70 text-emerald-950 dark:border-emerald-500/30 dark:bg-emerald-950/30 dark:text-emerald-100',
    title: 'text-emerald-800 dark:text-emerald-300',
    icon: Lightbulb,
  },
  warning: {
    container:
      'border-amber-200 bg-amber-50/80 text-amber-950 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-100',
    title: 'text-amber-800 dark:text-amber-300',
    icon: AlertTriangle,
  },
  important: {
    container:
      'border-indigo-200 bg-indigo-50/70 text-indigo-950 dark:border-indigo-500/30 dark:bg-indigo-950/30 dark:text-indigo-100',
    title: 'text-indigo-800 dark:text-indigo-300',
    icon: AlertCircle,
  },
};

export function Callout({ variant = 'note', title, children }: CalloutProps) {
  const { ui } = useLocale();
  const style = CALLOUT_STYLES[variant];
  const Icon = style.icon;
  const heading = title ?? ui.calloutTitles[variant];

  return (
    <aside
      role="note"
      className={`my-6 rounded-xl border p-4 text-sm leading-relaxed ${style.container}`}
    >
      <div className={`mb-1.5 flex items-center gap-2 font-semibold ${style.title}`}>
        <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{heading}</span>
      </div>
      <div className="space-y-2 [&>p]:my-1">{children}</div>
    </aside>
  );
}
