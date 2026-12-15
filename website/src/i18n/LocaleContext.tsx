import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  DEFAULT_LOCALE,
  DEFAULT_SLUG,
  isValidLocale,
  type Locale,
} from '../types/docs';
import { UI_STRINGS, type UiStrings } from './ui';

const STORAGE_KEY = 'atool-docs-lang';

export function getSavedLocale(): Locale {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (isValidLocale(raw ?? undefined)) {
      return raw as Locale;
    }
  } catch {
    // Ignore storage access errors in restricted environments
  }
  return DEFAULT_LOCALE;
}

export function saveLocale(locale: Locale): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    // Ignore storage access errors
  }
}

export function parseLocaleAndSlug(pathname: string): { locale: Locale; slug: string } {
  const trimmed = pathname.replace(/^\/+|\/+$/g, '');
  if (!trimmed) {
    return { locale: getSavedLocale(), slug: DEFAULT_SLUG };
  }
  const segments = trimmed.split('/');
  const first = segments[0];
  if (isValidLocale(first)) {
    const rest = segments.slice(1).join('/');
    return { locale: first, slug: rest || DEFAULT_SLUG };
  }
  return { locale: getSavedLocale(), slug: trimmed };
}

interface LocaleContextValue {
  locale: Locale;
  slug: string;
  ui: UiStrings;
  setLocale: (next: Locale) => void;
  buildPath: (targetSlug: string, targetLocale?: Locale) => string;
}

const LocaleContext = createContext<LocaleContextValue | null>(null);

export function LocaleProvider({
  locale,
  slug,
  children,
}: {
  locale: Locale;
  slug: string;
  children: ReactNode;
}) {
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    saveLocale(locale);
    document.documentElement.lang = locale === 'fil' ? 'tl' : 'en';
  }, [locale]);

  const setLocale = useCallback(
    (next: Locale) => {
      if (next === locale) return;
      saveLocale(next);
      const cleanSlug = slug || DEFAULT_SLUG;
      const hash = location.hash || '';
      navigate(`/${next}/${cleanSlug}${hash}`);
    },
    [locale, slug, location.hash, navigate],
  );

  const buildPath = useCallback(
    (targetSlug: string, targetLocale?: Locale) => {
      const clean = targetSlug.replace(/^\/+/, '');
      return `/${targetLocale ?? locale}/${clean}`;
    },
    [locale],
  );

  const value = useMemo<LocaleContextValue>(
    () => ({
      locale,
      slug,
      ui: UI_STRINGS[locale],
      setLocale,
      buildPath,
    }),
    [locale, slug, setLocale, buildPath],
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale(): LocaleContextValue {
  const ctx = useContext(LocaleContext);
  if (!ctx) {
    throw new Error('useLocale must be used inside LocaleProvider');
  }
  return ctx;
}
