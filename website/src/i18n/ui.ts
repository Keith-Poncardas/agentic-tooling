import type { Locale } from '../types/docs';

export interface UiStrings {
  brandSubtitle: string;
  versionLabel: string;
  searchPlaceholder: string;
  searchShortcutHint: string;
  searchModalTitle: string;
  searchInputPlaceholder: string;
  searchEmptyPrompt: string;
  searchNoResults: string;
  searchHintNavigate: string;
  searchHintSelect: string;
  searchHintClose: string;
  searchCrossLangMatch: string;
  openMenu: string;
  closeMenu: string;
  toggleThemeToDark: string;
  toggleThemeToLight: string;
  githubAriaLabel: string;
  languageSwitchAriaLabel: string;
  englishLabel: string;
  filipinoLabel: string;
  onThisPage: string;
  noHeadings: string;
  previousPage: string;
  nextPage: string;
  breadcrumbsHome: string;
  copyCode: string;
  copiedCode: string;
  expectedOutput: string;
  showOutput: string;
  hideOutput: string;
  diagramFallbackTitle: string;
  calloutTitles: {
    note: string;
    tip: string;
    warning: string;
    important: string;
  };
  notFoundTitle: string;
  notFoundDescription: string;
  notFoundAction: string;
  skipToContent: string;
  footerBuiltWith: string;
  footerLicense: string;
}

export const UI_STRINGS: Record<Locale, UiStrings> = {
  en: {
    brandSubtitle: 'Official Docs',
    versionLabel: 'Current release — view changelog',
    searchPlaceholder: 'Search documentation...',
    searchShortcutHint: 'Ctrl K',
    searchModalTitle: 'Search Documentation',
    searchInputPlaceholder: 'Search guides, commands (e.g. atool team, init, migrate)...',
    searchEmptyPrompt: 'Type a topic, feature, or CLI command to jump straight to any guide.',
    searchNoResults: 'No matching documentation found. Try a shorter keyword or CLI command.',
    searchHintNavigate: 'to navigate',
    searchHintSelect: 'to open',
    searchHintClose: 'to close',
    searchCrossLangMatch: 'Matched technical term',
    openMenu: 'Open navigation menu',
    closeMenu: 'Close navigation menu',
    toggleThemeToDark: 'Switch to dark mode',
    toggleThemeToLight: 'Switch to light mode',
    githubAriaLabel: 'Open agentic-tooling repository on GitHub',
    languageSwitchAriaLabel: 'Switch documentation language',
    englishLabel: 'EN',
    filipinoLabel: 'FIL',
    onThisPage: 'On this page',
    noHeadings: 'Overview',
    previousPage: 'Previous',
    nextPage: 'Next',
    breadcrumbsHome: 'Docs',
    copyCode: 'Copy',
    copiedCode: 'Copied!',
    expectedOutput: 'Expected Output',
    showOutput: 'Show output',
    hideOutput: 'Hide output',
    diagramFallbackTitle: 'Diagram source',
    calloutTitles: {
      note: 'Note',
      tip: 'Tip',
      warning: 'Warning',
      important: 'Important',
    },
    notFoundTitle: 'Page not found',
    notFoundDescription:
      'The documentation page you requested does not exist or may have moved. Choose a section from the sidebar or return to the Introduction.',
    notFoundAction: 'Go to Introduction',
    skipToContent: 'Skip to main content',
    footerBuiltWith: 'agentic-tooling (atool) — Official Documentation',
    footerLicense: 'MIT Licensed · Open Source',
  },
  fil: {
    brandSubtitle: 'Opisyal na Docs',
    versionLabel: 'Kasalukuyang bersyon — tingnan ang changelog',
    searchPlaceholder: 'Maghanap sa documentation...',
    searchShortcutHint: 'Ctrl K',
    searchModalTitle: 'Maghanap sa Documentation',
    searchInputPlaceholder: 'Maghanap ng gabay o command (hal. atool team, init, install)...',
    searchEmptyPrompt: 'Mag-type ng paksa, feature, o CLI command (puwede rin ang English terms).',
    searchNoResults: 'Walang nahanap na tugmang dokumentasyon. Subukan ang mas maikling keyword o CLI command.',
    searchHintNavigate: 'para mag-navigate',
    searchHintSelect: 'para buksan',
    searchHintClose: 'para isara',
    searchCrossLangMatch: 'Tugma sa English/CLI term',
    openMenu: 'Buksan ang navigation menu',
    closeMenu: 'Isara ang navigation menu',
    toggleThemeToDark: 'Lumipat sa dark mode',
    toggleThemeToLight: 'Lumipat sa light mode',
    githubAriaLabel: 'Buksan ang agentic-tooling repository sa GitHub',
    languageSwitchAriaLabel: 'Palitan ang wika ng documentation',
    englishLabel: 'EN',
    filipinoLabel: 'FIL',
    onThisPage: 'Sa pahinang ito',
    noHeadings: 'Buod',
    previousPage: 'Nakaraan',
    nextPage: 'Susunod',
    breadcrumbsHome: 'Docs',
    copyCode: 'Kopyahin',
    copiedCode: 'Nakopya!',
    expectedOutput: 'Inaasahang Output',
    showOutput: 'Ipakita ang output',
    hideOutput: 'Itago ang output',
    diagramFallbackTitle: 'Source ng diagram',
    calloutTitles: {
      note: 'Tandaan',
      tip: 'Tip',
      warning: 'Babala',
      important: 'Mahalaga',
    },
    notFoundTitle: 'Hindi nahanap ang pahina',
    notFoundDescription:
      'Wala ang documentation page na hinahanap mo o maaaring nailipat ito. Pumili ng seksyon sa sidebar o bumalik sa Introduction.',
    notFoundAction: 'Pumunta sa Introduction',
    skipToContent: 'Dumiretso sa pangunahing nilalaman',
    footerBuiltWith: 'agentic-tooling (atool) — Opisyal na Documentation',
    footerLicense: 'MIT Licensed · Open Source',
  },
};
