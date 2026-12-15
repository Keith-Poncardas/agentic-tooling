import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { NAV_SECTIONS } from '../navigation/navConfig';
import { useLocale } from '../i18n/LocaleContext';
import { DOCS_VERSION } from '../types/docs';
import { VersionBadge } from './VersionBadge';

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  const { locale, slug, ui, buildPath } = useLocale();
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!mobileOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onCloseMobile();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [mobileOpen, onCloseMobile]);

  const toggleSection = (id: string) => {
    setCollapsed((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const navContent = (
    <nav
      aria-label="Documentation sidebar"
      className="flex h-full flex-col overflow-y-auto px-3 py-6"
    >
      <div className="mb-4 flex items-center justify-between px-2.5 sm:hidden">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {ui.brandSubtitle}
        </span>
        <Link to={buildPath('changelog')} onClick={onCloseMobile}>
          <VersionBadge label={DOCS_VERSION} />
        </Link>
      </div>

      <div className="space-y-5">
        {NAV_SECTIONS.map((section) => {
          const isCollapsed = Boolean(collapsed[section.id]);
          return (
            <div key={section.id}>
              <button
                type="button"
                onClick={() => toggleSection(section.id)}
                aria-expanded={!isCollapsed}
                className="flex w-full items-center justify-between rounded-md px-2.5 py-1.5 text-left text-xs font-bold uppercase tracking-wider text-slate-500 transition-colors hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
              >
                <span>{section.title[locale]}</span>
                {isCollapsed ? (
                  <ChevronRight className="h-3.5 w-3.5 shrink-0" />
                ) : (
                  <ChevronDown className="h-3.5 w-3.5 shrink-0" />
                )}
              </button>

              {!isCollapsed && (
                <ul className="mt-1 space-y-0.5">
                  {section.items.map((item) => {
                    const isActive = slug === item.slug;
                    return (
                      <li key={item.slug}>
                        <Link
                          to={buildPath(item.slug)}
                          onClick={onCloseMobile}
                          aria-current={isActive ? 'page' : undefined}
                          className={`flex items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-[13.5px] font-medium transition-colors ${
                            isActive
                              ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300'
                              : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/70 dark:hover:text-white'
                          }`}
                        >
                          <span className="truncate">{item.title[locale]}</span>
                          {item.badge && (
                            <VersionBadge
                              label={item.badge[locale]}
                              variant="emerald"
                              className="shrink-0"
                            />
                          )}
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </nav>
  );

  return (
    <>
      {/* Desktop Sticky Sidebar */}
      <aside className="hidden w-72 shrink-0 border-r border-slate-200/80 lg:block dark:border-slate-800/80">
        <div className="sticky top-16 h-[calc(100vh-4rem)]">{navContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="fixed inset-y-0 left-0 w-72 max-w-[85vw] border-r border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-950">
            {navContent}
          </div>
        </div>
      )}
    </>
  );
}
