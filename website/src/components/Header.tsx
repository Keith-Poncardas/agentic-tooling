import { Link } from 'react-router-dom';
import { Github, Menu, Moon, Search, Sun, X } from 'lucide-react';
import { DOCS_VERSION, GITHUB_REPO_URL } from '../types/docs';
import { useLocale } from '../i18n/LocaleContext';
import { useTheme } from '../theme/ThemeContext';
import { Logo } from './Logo';
import { VersionBadge } from './VersionBadge';

interface HeaderProps {
  mobileMenuOpen: boolean;
  onToggleMobileMenu: () => void;
  onOpenSearch: () => void;
}

export function Header({
  mobileMenuOpen,
  onToggleMobileMenu,
  onOpenSearch,
}: HeaderProps) {
  const { locale, ui, setLocale, buildPath } = useLocale();
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="sticky top-0 z-40 h-16 border-b border-slate-200/90 bg-white/90 backdrop-blur-md dark:border-slate-800/90 dark:bg-slate-950/90">
      <div className="mx-auto flex h-full max-w-[1440px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        {/* Left: Mobile drawer toggle + Brand + Version */}
        <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
          <button
            type="button"
            onClick={onToggleMobileMenu}
            aria-label={mobileMenuOpen ? ui.closeMenu : ui.openMenu}
            aria-expanded={mobileMenuOpen}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 lg:hidden dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>

          <Link
            to={buildPath('introduction')}
            className="group flex items-center gap-2.5 focus:outline-none"
          >
            <Logo className="h-8 w-8 shrink-0 shadow-sm transition-transform group-hover:scale-105" />
            <div className="flex flex-col leading-tight">
              <span className="text-sm font-bold tracking-tight text-slate-900 sm:text-[15px] dark:text-white">
                agentic-tooling
              </span>
              <span className="hidden text-[11px] font-medium text-slate-500 sm:block dark:text-slate-400">
                atool · {ui.brandSubtitle}
              </span>
            </div>
          </Link>

          <Link
            to={buildPath('changelog')}
            title={ui.versionLabel}
            aria-label={`${DOCS_VERSION} — ${ui.versionLabel}`}
            className="hidden transition-opacity hover:opacity-85 sm:inline-flex"
          >
            <VersionBadge label={DOCS_VERSION} />
          </Link>
        </div>

        {/* Center/Right: Search + Language Switcher + Theme + GitHub */}
        <div className="flex items-center gap-2 sm:gap-2.5">
          <button
            type="button"
            onClick={onOpenSearch}
            aria-label={ui.searchPlaceholder}
            className="flex h-9 items-center gap-2 rounded-lg border border-slate-200 bg-slate-50/90 px-2.5 text-sm text-slate-500 transition-colors hover:border-slate-300 hover:bg-slate-100 hover:text-slate-700 sm:w-52 md:w-64 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400 dark:hover:border-slate-700 dark:hover:bg-slate-800/80 dark:hover:text-slate-200"
          >
            <Search className="h-4 w-4 shrink-0" />
            <span className="hidden flex-1 truncate text-left text-xs sm:inline">
              {ui.searchPlaceholder}
            </span>
            <kbd className="hidden rounded border border-slate-300/80 bg-white px-1.5 py-0.5 text-[10px] font-medium text-slate-500 sm:inline-block dark:border-slate-700 dark:bg-slate-950 dark:text-slate-400">
              {ui.searchShortcutHint}
            </kbd>
          </button>

          {/* Bilingual EN / FIL switcher */}
          <div
            role="group"
            aria-label={ui.languageSwitchAriaLabel}
            className="inline-flex h-9 items-center rounded-lg border border-slate-200 bg-slate-100/80 p-0.5 dark:border-slate-800 dark:bg-slate-900"
          >
            <button
              type="button"
              onClick={() => setLocale('en')}
              aria-pressed={locale === 'en'}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-all ${
                locale === 'en'
                  ? 'bg-white text-indigo-700 shadow-xs dark:bg-indigo-600 dark:text-white'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100'
              }`}
            >
              {ui.englishLabel}
            </button>
            <button
              type="button"
              onClick={() => setLocale('fil')}
              aria-pressed={locale === 'fil'}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-all ${
                locale === 'fil'
                  ? 'bg-white text-indigo-700 shadow-xs dark:bg-indigo-600 dark:text-white'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100'
              }`}
            >
              {ui.filipinoLabel}
            </button>
          </div>

          {/* Theme Toggle */}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? ui.toggleThemeToLight : ui.toggleThemeToDark}
            title={theme === 'dark' ? ui.toggleThemeToLight : ui.toggleThemeToDark}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {/* GitHub Repository Link */}
          <a
            href={GITHUB_REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={ui.githubAriaLabel}
            title="GitHub"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            <Github className="h-4 w-4" />
          </a>
        </div>
      </div>
    </header>
  );
}
