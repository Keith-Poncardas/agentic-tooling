import type { NavItem, NavSection } from '../types/docs';

export const NAV_SECTIONS: NavSection[] = [
  {
    id: 'getting-started',
    title: { en: 'Getting Started', fil: 'Pagsisimula' },
    items: [
      {
        slug: 'introduction',
        title: { en: 'Introduction', fil: 'Panimula (Introduction)' },
      },
      {
        slug: 'prerequisites',
        title: { en: 'Prerequisites', fil: 'Mga Kailangan (Prerequisites)' },
      },
      {
        slug: 'installation',
        title: { en: 'Installation', fil: 'Pag-install (Installation)' },
      },
      {
        slug: 'quick-start',
        title: { en: 'Quick Start', fil: 'Mabilisang Simula (Quick Start)' },
      },
    ],
  },
  {
    id: 'core-concepts',
    title: { en: 'Core Concepts & Setup', fil: 'Mga Pangunahing Konsepto' },
    items: [
      {
        slug: 'core-concepts',
        title: { en: 'Core Concepts & Architecture', fil: 'Mga Konsepto at Architecture' },
      },
      {
        slug: 'configuration',
        title: { en: 'Configuration', fil: 'Configuration' },
      },
    ],
  },
  {
    id: 'development-workflows',
    title: { en: 'Development Workflows', fil: 'Mga Development Workflow' },
    items: [
      {
        slug: 'development-workflows',
        title: { en: 'Workflows Overview', fil: 'Buod ng mga Workflow' },
      },
      {
        slug: 'individual-development',
        title: { en: 'Individual Development', fil: 'Individual Mode (Solo)' },
      },
      {
        slug: 'team-development',
        title: { en: 'Team Development', fil: 'Team Mode (Pangkat)' },
        badge: { en: 'v0.6.0', fil: 'v0.6.0' },
      },
    ],
  },
  {
    id: 'feature-documentation',
    title: { en: 'Feature Documentation', fil: 'Dokumentasyon ng mga Feature' },
    items: [
      {
        slug: 'features/day1-sdd',
        title: { en: 'Day-1 6-Phase SDD', fil: 'Day-1 6-Phase SDD' },
      },
      {
        slug: 'features/brownfield-migration',
        title: { en: 'Brownfield Migration', fil: 'Brownfield Migration' },
      },
      {
        slug: 'features/day2-features-fixes',
        title: { en: 'Day-2 Features, Fixes & Batches', fil: 'Day-2 Features, Fixes at Batches' },
      },
      {
        slug: 'features/multi-agent-sync',
        title: { en: 'Multi-Agent Adapter Sync', fil: 'Multi-Agent Adapter Sync' },
      },
      {
        slug: 'features/database-and-design',
        title: { en: 'Database & Design Workflows', fil: 'Database at Design Workflows' },
      },
      {
        slug: 'features/custom-skills-memory',
        title: { en: 'Custom Skills & Memory', fil: 'Custom Skills at Memory' },
      },
      {
        slug: 'features/git-workflow',
        title: { en: 'Optional Git Workflow', fil: 'Opsyonal na Git Workflow' },
      },
    ],
  },
  {
    id: 'reference-and-support',
    title: { en: 'Reference & Support', fil: 'Reference at Tulong' },
    items: [
      {
        slug: 'commands-and-usage',
        title: { en: 'Commands & CLI Reference', fil: 'Mga Command at CLI Reference' },
      },
      {
        slug: 'skills-reference',
        title: { en: 'Slash Skills Reference', fil: 'Reference ng Slash Skills' },
      },
      {
        slug: 'troubleshooting',
        title: { en: 'Troubleshooting', fil: 'Pag-aayos ng Problema (Troubleshooting)' },
      },
      {
        slug: 'faq',
        title: { en: 'FAQ', fil: 'Mga Madalas Itanong (FAQ)' },
      },
      {
        slug: 'changelog',
        title: { en: 'Changelog', fil: 'Changelog at Bersyon' },
      },
      {
        slug: 'deployment',
        title: { en: 'Deployment to Vercel', fil: 'Deployment sa Vercel' },
      },
    ],
  },
];

export interface FlatNavEntry {
  section: NavSection;
  item: NavItem;
}

export const FLAT_NAV_ENTRIES: FlatNavEntry[] = NAV_SECTIONS.flatMap((section) =>
  section.items.map((item) => ({ section, item })),
);

export function findNavEntry(slug: string): FlatNavEntry | undefined {
  return FLAT_NAV_ENTRIES.find((entry) => entry.item.slug === slug);
}

export function getPrevNextNav(slug: string): {
  prev: FlatNavEntry | null;
  next: FlatNavEntry | null;
} {
  const index = FLAT_NAV_ENTRIES.findIndex((entry) => entry.item.slug === slug);
  if (index === -1) {
    return { prev: null, next: null };
  }
  return {
    prev: index > 0 ? FLAT_NAV_ENTRIES[index - 1] : null,
    next: index < FLAT_NAV_ENTRIES.length - 1 ? FLAT_NAV_ENTRIES[index + 1] : null,
  };
}
