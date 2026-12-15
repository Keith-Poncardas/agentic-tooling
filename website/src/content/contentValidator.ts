import { FLAT_NAV_ENTRIES } from '../navigation/navConfig';
import { SUPPORTED_LOCALES, isValidLocale, type Locale } from '../types/docs';
import { extractInternalLinks } from './markdownParser';
import { getAllRegisteredSlugs, getDocPage } from './registry';

export interface ContentValidationError {
  code:
    | 'missing_doc'
    | 'empty_field'
    | 'orphan_doc'
    | 'heading_parity'
    | 'broken_link'
    | 'broken_anchor';
  slug: string;
  locale?: Locale;
  message: string;
}

export function validateAllDocs(): ContentValidationError[] {
  const errors: ContentValidationError[] = [];
  const navSlugs = new Set(FLAT_NAV_ENTRIES.map((entry) => entry.item.slug));

  // 1. Ensure every nav slug exists in both EN and FIL with required metadata
  for (const slug of navSlugs) {
    for (const locale of SUPPORTED_LOCALES) {
      const doc = getDocPage(locale, slug);
      if (!doc) {
        errors.push({
          code: 'missing_doc',
          slug,
          locale,
          message: `Missing Markdown file for locale "${locale}" and slug "${slug}".`,
        });
        continue;
      }
      if (!doc.title.trim()) {
        errors.push({
          code: 'empty_field',
          slug,
          locale,
          message: `Empty frontmatter title in "${locale}/${slug}.md".`,
        });
      }
      if (!doc.description.trim()) {
        errors.push({
          code: 'empty_field',
          slug,
          locale,
          message: `Empty frontmatter description in "${locale}/${slug}.md".`,
        });
      }
      if (!doc.body.trim()) {
        errors.push({
          code: 'empty_field',
          slug,
          locale,
          message: `Empty Markdown body in "${locale}/${slug}.md".`,
        });
      }
    }

    // 2. Enforce 100% EN <-> FIL heading count and canonical {#id} parity
    const enDoc = getDocPage('en', slug);
    const filDoc = getDocPage('fil', slug);
    if (enDoc && filDoc) {
      const enIds = enDoc.headings.map((h) => `${h.level}:${h.id}`);
      const filIds = filDoc.headings.map((h) => `${h.level}:${h.id}`);
      if (enIds.join('|') !== filIds.join('|')) {
        errors.push({
          code: 'heading_parity',
          slug,
          message: `Heading parity mismatch on "${slug}": EN=[${enIds.join(', ')}] vs FIL=[${filIds.join(', ')}].`,
        });
      }
    }
  }

  // 3. Reject orphaned Markdown files not wired into navConfig.ts
  for (const locale of SUPPORTED_LOCALES) {
    for (const slug of getAllRegisteredSlugs(locale)) {
      if (!navSlugs.has(slug)) {
        errors.push({
          code: 'orphan_doc',
          slug,
          locale,
          message: `Orphaned Markdown file "${locale}/${slug}.md" is not registered in NAV_SECTIONS.`,
        });
      }
    }
  }

  // 4. Verify zero broken internal links or anchors
  for (const slug of navSlugs) {
    for (const locale of SUPPORTED_LOCALES) {
      const doc = getDocPage(locale, slug);
      if (!doc) continue;

      const links = extractInternalLinks(doc.body);
      for (const link of links) {
        let targetLocale: Locale = locale;
        let targetSlug = slug;
        let targetAnchor: string | undefined;

        if (link.href.startsWith('#')) {
          targetAnchor = link.href.slice(1);
        } else if (link.href.startsWith('doc:')) {
          const [rawSlug, rawAnchor] = link.href.slice(4).split('#');
          targetSlug = rawSlug.replace(/^\/+|\/+$/g, '');
          targetAnchor = rawAnchor;
        } else if (link.href.startsWith('/')) {
          const [rawPath, rawAnchor] = link.href.slice(1).split('#');
          const parts = rawPath.split('/');
          if (isValidLocale(parts[0])) {
            targetLocale = parts[0];
            targetSlug = parts.slice(1).join('/');
          } else {
            targetSlug = rawPath;
          }
          targetAnchor = rawAnchor;
        } else {
          continue;
        }

        const targetDoc = getDocPage(targetLocale, targetSlug);
        if (!targetDoc) {
          errors.push({
            code: 'broken_link',
            slug,
            locale,
            message: `Broken link "${link.href}" at ${locale}/${slug}.md:${link.line} (target "${targetLocale}/${targetSlug}" does not exist).`,
          });
          continue;
        }

        if (targetAnchor && !targetDoc.headings.some((h) => h.id === targetAnchor)) {
          errors.push({
            code: 'broken_anchor',
            slug,
            locale,
            message: `Broken anchor "${link.href}" at ${locale}/${slug}.md:${link.line} (heading "#${targetAnchor}" not found in "${targetLocale}/${targetSlug}").`,
          });
        }
      }
    }
  }

  return errors;
}
