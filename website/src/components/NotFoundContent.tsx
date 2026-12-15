import { Link } from 'react-router-dom';
import { FileQuestion } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';

export function NotFoundContent() {
  const { ui, buildPath } = useLocale();

  return (
    <div className="my-8 flex flex-col items-start rounded-2xl border border-slate-200 bg-slate-50/70 p-8 dark:border-slate-800 dark:bg-slate-900/50">
      <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-100 text-indigo-600 dark:bg-indigo-500/20 dark:text-indigo-300">
        <FileQuestion className="h-6 w-6" />
      </div>
      <h2 className="!mt-0 !border-none !pb-0 text-xl font-bold text-slate-900 dark:text-white">
        {ui.notFoundTitle}
      </h2>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
        {ui.notFoundDescription}
      </p>
      <Link
        to={buildPath('introduction')}
        className="mt-5 inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold !text-white !no-underline shadow-xs transition-colors hover:bg-indigo-700"
      >
        {ui.notFoundAction}
      </Link>
    </div>
  );
}
