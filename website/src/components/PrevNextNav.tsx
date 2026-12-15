import { Link } from 'react-router-dom';
import { ArrowLeft, ArrowRight } from 'lucide-react';
import { getPrevNextNav } from '../navigation/navConfig';
import { useLocale } from '../i18n/LocaleContext';

interface PrevNextNavProps {
  slug: string;
}

export function PrevNextNav({ slug }: PrevNextNavProps) {
  const { locale, ui, buildPath } = useLocale();
  const { prev, next } = getPrevNextNav(slug);

  if (!prev && !next) {
    return null;
  }

  return (
    <nav
      aria-label="Page navigation"
      className="mt-14 grid grid-cols-1 gap-4 border-t border-slate-200 pt-8 sm:grid-cols-2 dark:border-slate-800"
    >
      <div>
        {prev && (
          <Link
            to={buildPath(prev.item.slug)}
            className="group flex h-full flex-col rounded-xl border border-slate-200 p-4 transition-all hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-800 dark:hover:border-indigo-500/50 dark:hover:bg-indigo-500/5"
          >
            <span className="flex items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400">
              <ArrowLeft className="h-3.5 w-3.5 transition-transform group-hover:-translate-x-0.5" />
              {ui.previousPage}
            </span>
            <span className="mt-1.5 text-sm font-semibold text-slate-900 group-hover:text-indigo-700 dark:text-slate-100 dark:group-hover:text-indigo-300">
              {prev.item.title[locale]}
            </span>
            <span className="mt-0.5 text-xs text-slate-400 dark:text-slate-500">
              {prev.section.title[locale]}
            </span>
          </Link>
        )}
      </div>

      <div>
        {next && (
          <Link
            to={buildPath(next.item.slug)}
            className="group flex h-full flex-col items-end rounded-xl border border-slate-200 p-4 text-right transition-all hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-800 dark:hover:border-indigo-500/50 dark:hover:bg-indigo-500/5"
          >
            <span className="flex items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400">
              {ui.nextPage}
              <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
            </span>
            <span className="mt-1.5 text-sm font-semibold text-slate-900 group-hover:text-indigo-700 dark:text-slate-100 dark:group-hover:text-indigo-300">
              {next.item.title[locale]}
            </span>
            <span className="mt-0.5 text-xs text-slate-400 dark:text-slate-500">
              {next.section.title[locale]}
            </span>
          </Link>
        )}
      </div>
    </nav>
  );
}
