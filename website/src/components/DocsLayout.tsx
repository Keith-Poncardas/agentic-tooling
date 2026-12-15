import { useEffect, useState, type ReactNode } from 'react';
import type { TocItem } from '../types/docs';
import { useLocale } from '../i18n/LocaleContext';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { Breadcrumbs } from './Breadcrumbs';
import { TableOfContents } from './TableOfContents';
import { PrevNextNav } from './PrevNextNav';
import { SearchModal } from './SearchModal';

interface DocsLayoutProps {
  title: string;
  description?: string;
  sectionTitle?: string;
  slug: string;
  headings: TocItem[];
  badge?: ReactNode;
  children: ReactNode;
}

export function DocsLayout({
  title,
  description,
  sectionTitle,
  slug,
  headings,
  badge,
  children,
}: DocsLayoutProps) {
  const { ui } = useLocale();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearchOpen((open) => !open);
      } else if (event.key === 'Escape' && searchOpen) {
        setSearchOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [searchOpen]);

  return (
    <div className="min-h-screen bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-indigo-600 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {ui.skipToContent}
      </a>

      <Header
        mobileMenuOpen={mobileMenuOpen}
        onToggleMobileMenu={() => setMobileMenuOpen((prev) => !prev)}
        onOpenSearch={() => setSearchOpen(true)}
      />

      <div className="mx-auto flex max-w-[1440px]">
        <Sidebar
          mobileOpen={mobileMenuOpen}
          onCloseMobile={() => setMobileMenuOpen(false)}
        />

        <main
          id="main-content"
          className="min-w-0 flex-1 px-4 py-8 sm:px-8 lg:px-12"
        >
          <div className="mx-auto max-w-3xl">
            <Breadcrumbs sectionTitle={sectionTitle} pageTitle={title} />

            <header className="mb-8 border-b border-slate-200/80 pb-6 dark:border-slate-800/80">
              <div className="flex flex-wrap items-center gap-3">
                <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl dark:text-white">
                  {title}
                </h1>
                {badge}
              </div>
              {description && (
                <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-400">
                  {description}
                </p>
              )}
            </header>

            <article className="docs-prose">{children}</article>

            <PrevNextNav slug={slug} />

            <footer className="mt-14 flex flex-col items-start justify-between gap-2 border-t border-slate-200/80 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center dark:border-slate-800/80 dark:text-slate-400">
              <span>{ui.footerBuiltWith}</span>
              <span>{ui.footerLicense}</span>
            </footer>
          </div>
        </main>

        <TableOfContents headings={headings} />
      </div>

      <SearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </div>
  );
}
