import { Link } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';

interface BreadcrumbsProps {
  sectionTitle?: string;
  pageTitle: string;
}

export function Breadcrumbs({ sectionTitle, pageTitle }: BreadcrumbsProps) {
  const { ui, buildPath } = useLocale();

  return (
    <nav aria-label="Breadcrumb" className="mb-4 flex flex-wrap items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400">
      <Link
        to={buildPath('introduction')}
        className="transition-colors hover:text-indigo-600 dark:hover:text-indigo-400"
      >
        {ui.breadcrumbsHome}
      </Link>
      {sectionTitle && (
        <>
          <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-400 dark:text-slate-600" />
          <span className="text-slate-500 dark:text-slate-400">{sectionTitle}</span>
        </>
      )}
      <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-400 dark:text-slate-600" />
      <span className="font-semibold text-slate-800 dark:text-slate-200" aria-current="page">
        {pageTitle}
      </span>
    </nav>
  );
}
