import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { App } from '../App';
import { Callout } from '../components/Callout';
import { CodeBlock } from '../components/CodeBlock';
import { TerminalBlock } from '../components/TerminalBlock';
import { LocaleProvider } from '../i18n/LocaleContext';
import { ThemeProvider } from '../theme/ThemeContext';

function LocationTracker() {
  const loc = useLocation();
  return <div data-testid="location-display">{`${loc.pathname}${loc.hash}`}</div>;
}

function renderApp(initialEntries: string[] = ['/']) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <LocationTracker />
      <App />
    </MemoryRouter>,
  );
}

describe('Documentation Website Foundation & Bilingual Layout Shell (FEAT-011)', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.classList.remove('dark');
  });

  it('redirects root / to /en/introduction by default and renders header, sidebar, breadcrumbs, TOC, and Prev/Next', () => {
    renderApp(['/']);

    expect(screen.getByTestId('location-display')).toHaveTextContent('/en/introduction');
    expect(screen.getByRole('heading', { level: 1, name: /Introduction to agentic-tooling/i })).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: /v0\.4\.0 — Current release/i }),
    ).toHaveAttribute('href', '/en/changelog');
    expect(screen.getByRole('link', { name: /GitHub/i })).toHaveAttribute(
      'href',
      'https://github.com/Keith-Poncardas/agentic-tooling',
    );
    expect(screen.getByRole('navigation', { name: 'Breadcrumb' })).toHaveTextContent('Getting Started');
    expect(screen.getByText('On this page')).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Page navigation' })).toHaveTextContent('Prerequisites');
  });

  it('switches between EN and FIL while preserving exact page slug and hash anchor and persisting locale', async () => {
    const user = userEvent.setup();
    renderApp(['/en/team-development#workflow']);

    expect(screen.getByTestId('location-display')).toHaveTextContent('/en/team-development#workflow');
    expect(screen.getByText('On this page')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'FIL' }));

    expect(screen.getByTestId('location-display')).toHaveTextContent('/fil/team-development#workflow');
    expect(window.localStorage.getItem('atool-docs-lang')).toBe('fil');
    expect(screen.getByText('Sa pahinang ito')).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1, name: /Team Mode/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByTestId('location-display')).toHaveTextContent('/en/team-development#workflow');
    expect(window.localStorage.getItem('atool-docs-lang')).toBe('en');
  });

  it('honors saved Filipino locale on root / redirect', () => {
    window.localStorage.setItem('atool-docs-lang', 'fil');
    renderApp(['/']);

    expect(screen.getByTestId('location-display')).toHaveTextContent('/fil/introduction');
    expect(screen.getByRole('heading', { level: 1, name: /Panimula sa agentic-tooling/i })).toBeInTheDocument();
  });

  it('toggles Light/Dark theme and persists to localStorage and html class', async () => {
    const user = userEvent.setup();
    renderApp(['/en/introduction']);

    expect(document.documentElement.classList.contains('dark')).toBe(false);

    await user.click(screen.getByRole('button', { name: /Switch to dark mode/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    expect(window.localStorage.getItem('atool-docs-theme')).toBe('dark');

    await user.click(screen.getByRole('button', { name: /Switch to light mode/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(false);
    expect(window.localStorage.getItem('atool-docs-theme')).toBe('light');
  });

  it('renders bilingual 404 page on unknown slug', () => {
    renderApp(['/fil/nonexistent-page']);

    expect(screen.getByRole('heading', { level: 1, name: /Hindi nahanap ang pahina/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Pumunta sa Introduction/i })).toHaveAttribute(
      'href',
      '/fil/introduction',
    );
  });

  it('supports CodeBlock copy feedback, TerminalBlock collapsible output, and localized Callouts', async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    });

    render(
      <MemoryRouter initialEntries={['/fil/introduction']}>
        <ThemeProvider>
          <LocaleProvider locale="fil" slug="introduction">
            <CodeBlock language="bash" code="atool status" title="status.sh" />
            <TerminalBlock
              shell="PowerShell"
              command="atool --version"
              output="agentic-tooling 0.4.0"
            />
            <Callout variant="warning">
              <p>Huwag direktang mag-edit sa main branch.</p>
            </Callout>
          </LocaleProvider>
        </ThemeProvider>
      </MemoryRouter>,
    );

    const copyButtons = screen.getAllByRole('button', { name: 'Kopyahin' });
    await user.click(copyButtons[0]);

    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith('atool status');
      expect(screen.getByRole('button', { name: 'Nakopya!' })).toBeInTheDocument();
    });

    expect(screen.getByText('agentic-tooling 0.4.0')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Inaasahang Output/i }));
    expect(screen.queryByText('agentic-tooling 0.4.0')).not.toBeInTheDocument();

    expect(screen.getByText('Babala')).toBeInTheDocument();
    expect(screen.getByText('Huwag direktang mag-edit sa main branch.')).toBeInTheDocument();
  });
});
