import { findNavEntry } from '../navigation/navConfig';
import { isValidLocale, type Locale, type TocItem } from '../types/docs';
import { parseMarkdownDocument, type DocFrontmatter } from './markdownParser';

export interface DocPageEntry {
  locale: Locale;
  slug: string;
  title: string;
  description: string;
  sectionId: string;
  sectionTitle: string;
  badge?: string;
  frontmatter: DocFrontmatter;
  body: string;
  headings: TocItem[];
  plainText: string;
  cliTokens: string[];
}

const RAW_MD_MODULES = import.meta.glob<string>('./**/*.md', {
  query: '?raw',
  import: 'default',
  eager: true,
});

function buildRegistry(): Map<string, DocPageEntry> {
  const map = new Map<string, DocPageEntry>();

  for (const [relativePath, rawContent] of Object.entries(RAW_MD_MODULES)) {
    // Expected path format: "./en/introduction.md" or "./fil/features/day1-sdd.md"
    const normalized = relativePath.replace(/^\.\//, '');
    const slashIdx = normalized.indexOf('/');
    if (slashIdx === -1) continue;

    const maybeLocale = normalized.slice(0, slashIdx);
    if (!isValidLocale(maybeLocale)) continue;

    const slug = normalized.slice(slashIdx + 1).replace(/\.md$/i, '');
    const parsed = parseMarkdownDocument(rawContent);
    const navEntry = findNavEntry(slug);

    const title = parsed.frontmatter.title || navEntry?.item.title[maybeLocale] || slug;
    const description = parsed.frontmatter.description || '';
    const sectionId = navEntry?.section.id ?? 'general';
    const sectionTitle = navEntry?.section.title[maybeLocale] ?? '';
    const badge = parsed.frontmatter.badge ?? navEntry?.item.badge?.[maybeLocale];

    map.set(`${maybeLocale}:${slug}`, {
      locale: maybeLocale,
      slug,
      title,
      description,
      sectionId,
      sectionTitle,
      badge,
      frontmatter: parsed.frontmatter,
      body: parsed.body,
      headings: parsed.headings,
      plainText: parsed.plainText,
      cliTokens: parsed.cliTokens,
    });
  }

  return map;
}

const REGISTRY = buildRegistry();

export function getDocPage(locale: Locale, slug: string): DocPageEntry | undefined {
  return REGISTRY.get(`${locale}:${slug}`);
}

export function getAllDocsForLocale(locale: Locale): DocPageEntry[] {
  const docs: DocPageEntry[] = [];
  for (const entry of REGISTRY.values()) {
    if (entry.locale === locale) {
      docs.push(entry);
    }
  }
  return docs;
}

export function getAllRegisteredSlugs(locale: Locale): string[] {
  return getAllDocsForLocale(locale).map((doc) => doc.slug);
}
