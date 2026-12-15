import { Navigate, Route, Routes, useParams } from 'react-router-dom';
import {
  DEFAULT_SLUG,
  isValidLocale,
  type Locale,
} from './types/docs';
import { getSavedLocale, LocaleProvider, useLocale } from './i18n/LocaleContext';
import { ThemeProvider } from './theme/ThemeContext';
import { DocsLayout } from './components/DocsLayout';
import { VersionBadge } from './components/VersionBadge';
import { NotFoundContent } from './components/NotFoundContent';
import { MarkdownRenderer } from './components/MarkdownRenderer';
import { getDocPage } from './content/registry';

function RootRedirect() {
  const saved = getSavedLocale();
  return <Navigate to={`/${saved}/${DEFAULT_SLUG}`} replace />;
}

function DocsPageView() {
  const { locale, slug, ui } = useLocale();
  const doc = getDocPage(locale, slug);

  if (!doc) {
    return (
      <DocsLayout
        title={ui.notFoundTitle}
        description={ui.notFoundDescription}
        slug={slug}
        headings={[]}
      >
        <NotFoundContent />
      </DocsLayout>
    );
  }

  return (
    <DocsLayout
      title={doc.title}
      description={doc.description}
      sectionTitle={doc.sectionTitle}
      slug={slug}
      headings={doc.headings}
      badge={doc.badge ? <VersionBadge label={doc.badge} variant="emerald" /> : undefined}
    >
      <MarkdownRenderer body={doc.body} />
    </DocsLayout>
  );
}

function LocaleRouteShell() {
  const params = useParams();
  const rawLocale = params.locale;
  const rawSlug = (params['*'] ?? '').replace(/^\/+|\/+$/g, '');

  if (!isValidLocale(rawLocale)) {
    const saved = getSavedLocale();
    const fallbackSlug = [rawLocale, rawSlug].filter(Boolean).join('/') || DEFAULT_SLUG;
    return <Navigate to={`/${saved}/${fallbackSlug}`} replace />;
  }

  const locale: Locale = rawLocale;
  const slug = rawSlug || DEFAULT_SLUG;

  if (!rawSlug) {
    return <Navigate to={`/${locale}/${DEFAULT_SLUG}`} replace />;
  }

  return (
    <LocaleProvider locale={locale} slug={slug}>
      <DocsPageView />
    </LocaleProvider>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <Routes>
        <Route path="/" element={<RootRedirect />} />
        <Route path="/:locale/*" element={<LocaleRouteShell />} />
        <Route path="*" element={<RootRedirect />} />
      </Routes>
    </ThemeProvider>
  );
}
