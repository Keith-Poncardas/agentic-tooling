import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { App } from '../App';
import { validateAllDocs } from '../content/contentValidator';
import { getAllDocsForLocale, getDocPage } from '../content/registry';
import { searchDocs } from '../content/searchIndex';
import { FLAT_NAV_ENTRIES } from '../navigation/navConfig';
import vercelConfigRaw from '../../vercel.json?raw';

function LocationTracker() {
  const loc = useLocation();
  return <div data-testid="location-display">{`${loc.pathname}${loc.hash}`}</div>;
}

function renderApp(initialEntries: string[] = ['/en/introduction']) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <LocationTracker />
      <App />
    </MemoryRouter>,
  );
}

describe('Bilingual Content Registry, Parity Validator & Search Engine (FEAT-012)', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('passes 100% EN <-> FIL page parity, heading-ID parity, and zero broken internal links', () => {
    const errors = validateAllDocs();
    expect(errors).toEqual([]);
    expect(getAllDocsForLocale('en')).toHaveLength(FLAT_NAV_ENTRIES.length);
    expect(getAllDocsForLocale('fil')).toHaveLength(FLAT_NAV_ENTRIES.length);
  });

  it('parses Markdown frontmatter, canonical {#id} headings, custom callouts, and terminal blocks', () => {
    const enIntro = getDocPage('en', 'introduction');
    const filIntro = getDocPage('fil', 'introduction');

    expect(enIntro).toBeDefined();
    expect(filIntro).toBeDefined();
    expect(enIntro?.headings.map((h) => h.id)).toEqual(filIntro?.headings.map((h) => h.id));

    renderApp(['/en/installation']);
    // Canonical {#id} syntax must be stripped from visible heading text
    const heading = screen.getByRole('heading', { level: 2, name: /Prepare Your Development Environment/i });
    expect(heading).toHaveAttribute('id', 'prepare-environment');
    expect(heading.textContent).not.toContain('{#prepare-environment}');
    // Terminal outputs from ```terminal fences render inside Expected Output (PowerShell & Bash)
    expect(screen.getAllByText(/Successfully installed: atool 0\.4\.0/i).length).toBeGreaterThanOrEqual(2);
  });

  it('ranks English and Filipino search results accurately including cross-language CLI queries in FIL mode', () => {
    const enHits = searchDocs('atool init', 'en');
    expect(enHits.length).toBeGreaterThan(0);
    expect(enHits.some((hit) => hit.slug === 'installation' || hit.slug === 'quick-start')).toBe(true);

    const filDirect = searchDocs('panimula', 'fil');
    expect(filDirect.length).toBeGreaterThan(0);
    expect(filDirect[0].slug).toBe('introduction');

    // Cross-language English technical term query while in Filipino mode
    const filCrossLang = searchDocs('boundary', 'fil');
    expect(filCrossLang.some((hit) => hit.slug === 'team-development')).toBe(true);
  });

  it('opens SearchModal on header click / Ctrl+K, filters results, and navigates via keyboard Enter', async () => {
    const user = userEvent.setup();
    renderApp(['/fil/introduction']);

    await user.click(screen.getByRole('button', { name: /Maghanap sa documentation/i }));

    const input = screen.getByRole('searchbox', { name: /Maghanap sa Documentation/i });
    expect(input).toBeInTheDocument();

    await user.type(input, 'team mode');

    const options = screen.getAllByRole('option');
    expect(options.length).toBeGreaterThan(0);
    expect(options[0]).toHaveTextContent(/Team Mode/i);

    await user.keyboard('{Enter}');
    expect(screen.getByTestId('location-display').textContent).toMatch(/^\/fil\/team-development/);
  });

  it('verifies all 7 FEAT-014 feature guides have complete 9-part EN/FIL structure and Team Mode deep-dive coverage', () => {
    const featureSlugs = [
      'features/day1-sdd',
      'features/brownfield-migration',
      'features/day2-features-fixes',
      'features/multi-agent-sync',
      'features/database-and-design',
      'features/custom-skills-memory',
      'features/git-workflow',
    ];
    const requiredNineParts = [
      'what-it-does',
      'why-it-exists',
      'when-to-use',
      'step-by-step',
      'required-inputs',
      'expected-outputs',
      'example-usage',
      'common-mistakes',
      'troubleshooting',
    ];

    for (const slug of featureSlugs) {
      for (const locale of ['en', 'fil'] as const) {
        const doc = getDocPage(locale, slug);
        expect(doc, `Missing ${locale}/${slug}`).toBeDefined();
        const headingIds = doc!.headings.map((h) => h.id);
        for (const sectionId of requiredNineParts) {
          expect(headingIds, `${locale}/${slug} missing #${sectionId}`).toContain(sectionId);
        }
      }
    }

    for (const locale of ['en', 'fil'] as const) {
      const teamDoc = getDocPage(locale, 'team-development');
      expect(teamDoc).toBeDefined();
      const ids = teamDoc!.headings.map((h) => h.id);
      expect(ids).toContain('team-presets');
      expect(ids).toContain('three-dev-walkthrough');
      expect(ids).toContain('walkthrough-independence');
      expect(ids).toContain('walkthrough-shared-conflict');
      expect(ids).toContain('team-governance-and-roadmap');
      expect(ids).toContain('assign-team-onboarding');
      expect(ids).toContain('role-authorization');
      expect(ids).toContain('collaborative-roadmap');
      expect(ids).toContain('implemented-vs-planned');
    }
  });

  it('verifies CLI reference, all 15 slash skills, troubleshooting, FAQ, and v0.1.0-v0.5.0 changelog in EN & FIL', () => {
    const all15Skills = [
      'skill-migrate',
      'skill-context',
      'skill-grill',
      'skill-db',
      'skill-design',
      'skill-roadmap',
      'skill-spec',
      'skill-plan',
      'skill-implement',
      'skill-verify',
      'skill-feature',
      'skill-fix',
      'skill-git',
      'skill-assign-team',
      'skill-team',
    ];
    for (const locale of ['en', 'fil'] as const) {
      const cliDoc = getDocPage(locale, 'commands-and-usage');
      expect(cliDoc).toBeDefined();
      const cliIds = cliDoc!.headings.map((h) => h.id);
      for (const id of ['global-options', 'cmd-init', 'cmd-migrate', 'cmd-roadmap', 'cmd-team', 'cmd-git']) {
        expect(cliIds, `${locale}/commands-and-usage missing #${id}`).toContain(id);
      }

      const skillsDoc = getDocPage(locale, 'skills-reference');
      expect(skillsDoc).toBeDefined();
      const skillIds = skillsDoc!.headings.map((h) => h.id);
      for (const sid of all15Skills) {
        expect(skillIds, `${locale}/skills-reference missing #${sid}`).toContain(sid);
      }

      const troubleDoc = getDocPage(locale, 'troubleshooting');
      expect(troubleDoc?.headings.map((h) => h.id)).toContain('installation-and-windows');
      expect(troubleDoc?.headings.map((h) => h.id)).toContain('integration-failures');
      expect(troubleDoc?.headings.map((h) => h.id)).toContain('team-authorization-errors');

      const faqDoc = getDocPage(locale, 'faq');
      expect(faqDoc?.headings.length).toBeGreaterThanOrEqual(10);

      const changelogDoc = getDocPage(locale, 'changelog');
      const clIds = changelogDoc!.headings.map((h) => h.id);
      for (const ver of ['v0-6-0', 'v0-5-0', 'v0-4-0', 'v0-3-0', 'v0-2-0', 'v0-1-0']) {
        expect(clIds, `${locale}/changelog missing #${ver}`).toContain(ver);
      }
    }
  });

  it('verifies FEAT-016 Deployment to Vercel guide (EN + FIL), zero remaining stubs across all 44 pages, and vercel.json SPA config', () => {
    const requiredDeploymentSections = [
      'overview',
      'deployment-architecture',
      'production-build-and-vite',
      'vercel-config-and-spa-routing',
      'environment-variables',
      'github-integration',
      'vercel-cli-deployment',
      'custom-domain',
      'post-deployment-verification',
      'maintaining-and-extending-docs',
      'troubleshooting-deployment',
    ];

    for (const locale of ['en', 'fil'] as const) {
      const allDocs = getAllDocsForLocale(locale);
      for (const page of allDocs) {
        expect(
          page.body,
          `Placeholder stub notice still present in ${locale}/${page.slug}`,
        ).not.toMatch(/DOCS-SITE (milestones|specs) \(FEAT-013/i);
      }

      const deployDoc = getDocPage(locale, 'deployment');
      expect(deployDoc, `Missing ${locale}/deployment`).toBeDefined();
      const ids = deployDoc!.headings.map((h) => h.id);
      for (const sectionId of requiredDeploymentSections) {
        expect(ids, `${locale}/deployment missing #${sectionId}`).toContain(sectionId);
      }
    }

    const vercelConfig = JSON.parse(vercelConfigRaw) as {
      framework?: string;
      buildCommand?: string;
      outputDirectory?: string;
      rewrites?: Array<{ source: string; destination: string }>;
      headers?: Array<{ source: string; headers: Array<{ key: string; value: string }> }>;
    };
    expect(vercelConfig.framework).toBe('vite');
    expect(vercelConfig.buildCommand).toBe('npm run build');
    expect(vercelConfig.outputDirectory).toBe('dist');
    expect(vercelConfig.rewrites).toContainEqual({
      source: '/(.*)',
      destination: '/index.html',
    });
    expect(
      vercelConfig.headers?.some(
        (rule) =>
          rule.source === '/assets/(.*)' &&
          rule.headers.some((h) => h.key === 'Cache-Control' && h.value.includes('immutable')),
      ),
    ).toBe(true);
  });
});
