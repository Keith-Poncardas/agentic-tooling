export type Locale = 'en' | 'fil';

export type Theme = 'light' | 'dark';

export interface LocalizedText {
  en: string;
  fil: string;
}

export interface NavItem {
  slug: string;
  title: LocalizedText;
  badge?: LocalizedText;
}

export interface NavSection {
  id: string;
  title: LocalizedText;
  items: NavItem[];
}

export interface TocItem {
  id: string;
  title: string;
  level: 2 | 3;
}

export interface DocPageMeta {
  slug: string;
  title: string;
  description: string;
  sectionTitle: string;
  badge?: string;
  headings: TocItem[];
}

export const SUPPORTED_LOCALES: readonly Locale[] = ['en', 'fil'] as const;
export const DEFAULT_LOCALE: Locale = 'en';
export const DEFAULT_SLUG = 'introduction';
export const DOCS_VERSION = 'v0.6.0';
export const GITHUB_REPO_URL = 'https://github.com/Keith-Poncardas/agentic-tooling';

export function isValidLocale(value: string | undefined): value is Locale {
  return value === 'en' || value === 'fil';
}
