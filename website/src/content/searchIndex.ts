import type { Locale } from '../types/docs';
import { getAllDocsForLocale, getDocPage, type DocPageEntry } from './registry';

export interface SearchResult {
  slug: string;
  locale: Locale;
  title: string;
  sectionTitle: string;
  snippet: string;
  anchorId?: string;
  headingTitle?: string;
  score: number;
  matchedViaEnglishFallback: boolean;
}

function tokenize(input: string): string[] {
  return input
    .toLowerCase()
    .trim()
    .split(/\s+/)
    .filter(Boolean);
}

function termVariants(term: string): string[] {
  const variants = new Set<string>([term]);
  if (term.length > 4 && term.endsWith('y')) {
    variants.add(`${term.slice(0, -1)}ies`);
  }
  if (term.length > 5 && term.endsWith('ies')) {
    variants.add(`${term.slice(0, -3)}y`);
  }
  if (term.length > 4 && term.endsWith('s') && !term.endsWith('ss')) {
    variants.add(term.slice(0, -1));
  }
  return Array.from(variants);
}

function includesAny(haystack: string, needles: string[]): boolean {
  return needles.some((needle) => haystack.includes(needle));
}

function buildSnippet(text: string, terms: string[], maxLength = 155): string {
  if (!text) return '';
  const lower = text.toLowerCase();
  let matchIndex = -1;
  for (const term of terms) {
    const idx = lower.indexOf(term);
    if (idx !== -1 && (matchIndex === -1 || idx < matchIndex)) {
      matchIndex = idx;
    }
  }

  if (matchIndex === -1) {
    return text.length > maxLength ? `${text.slice(0, maxLength).trimEnd()}...` : text;
  }

  const start = Math.max(0, matchIndex - 45);
  const end = Math.min(text.length, start + maxLength);
  const prefix = start > 0 ? '...' : '';
  const suffix = end < text.length ? '...' : '';
  return `${prefix}${text.slice(start, end).trim()}${suffix}`;
}

function scoreDoc(
  doc: DocPageEntry,
  queryLower: string,
  terms: string[],
  enPartner?: DocPageEntry,
): SearchResult | null {
  let score = 0;
  let matchedHeading: { id: string; title: string; score: number } | null = null;
  let matchedDirectly = false;
  let matchedViaFallback = false;

  const titleLower = doc.title.toLowerCase();
  const descLower = doc.description.toLowerCase();
  const sectionLower = doc.sectionTitle.toLowerCase();
  const slugLower = doc.slug.toLowerCase();
  const bodyLower = doc.plainText.toLowerCase();
  const keywordsLower = doc.frontmatter.keywords.map((k) => k.toLowerCase());
  const cliLower = doc.cliTokens;

  // Phrase boosts
  if (titleLower === queryLower) {
    score += 120;
    matchedDirectly = true;
  } else if (titleLower.includes(queryLower)) {
    score += 75;
    matchedDirectly = true;
  }

  if (cliLower.some((token) => token.includes(queryLower))) {
    score += 65;
    matchedDirectly = true;
  }

  if (descLower.includes(queryLower)) {
    score += 35;
    matchedDirectly = true;
  }

  if (bodyLower.includes(queryLower)) {
    score += 20;
    matchedDirectly = true;
  }

  // Per-term matching
  let matchedTermsCount = 0;
  for (const term of terms) {
    const variants = termVariants(term);
    let termHit = false;

    if (includesAny(titleLower, variants)) {
      score += titleLower.startsWith(term) ? 35 : 25;
      termHit = true;
      matchedDirectly = true;
    }
    if (includesAny(slugLower, variants)) {
      score += 20;
      termHit = true;
      matchedDirectly = true;
    }
    if (cliLower.some((token) => includesAny(token, variants))) {
      score += 28;
      termHit = true;
      matchedDirectly = true;
    }
    if (keywordsLower.some((kw) => includesAny(kw, variants))) {
      score += 22;
      termHit = true;
      matchedDirectly = true;
    }
    if (includesAny(sectionLower, variants)) {
      score += 10;
      termHit = true;
      matchedDirectly = true;
    }
    if (includesAny(descLower, variants)) {
      score += 12;
      termHit = true;
      matchedDirectly = true;
    }
    if (includesAny(bodyLower, variants)) {
      score += 8;
      termHit = true;
      matchedDirectly = true;
    }

    for (const heading of doc.headings) {
      const hLower = heading.title.toLowerCase();
      if (includesAny(hLower, variants) || includesAny(heading.id.toLowerCase(), variants)) {
        const hScore = hLower.includes(queryLower) ? 45 : 22;
        score += 18;
        termHit = true;
        matchedDirectly = true;
        if (!matchedHeading || hScore > matchedHeading.score) {
          matchedHeading = { id: heading.id, title: heading.title, score: hScore };
        }
      }
    }

    // Cross-language English technical term fallback when browsing in Filipino
    if (!termHit && enPartner) {
      const enTitle = enPartner.title.toLowerCase();
      const enDesc = enPartner.description.toLowerCase();
      const enBody = enPartner.plainText.toLowerCase();
      const enKw = enPartner.frontmatter.keywords.map((k) => k.toLowerCase());
      const enCli = enPartner.cliTokens;

      if (
        includesAny(enTitle, variants) ||
        enCli.some((t) => includesAny(t, variants)) ||
        enKw.some((k) => includesAny(k, variants))
      ) {
        score += 18;
        termHit = true;
        matchedViaFallback = true;
      } else if (includesAny(enDesc, variants) || includesAny(enBody, variants)) {
        score += 8;
        termHit = true;
        matchedViaFallback = true;
      }

      for (const enH of enPartner.headings) {
        if (includesAny(enH.title.toLowerCase(), variants)) {
          const filHeading = doc.headings.find((h) => h.id === enH.id);
          score += 12;
          termHit = true;
          matchedViaFallback = true;
          if (filHeading && (!matchedHeading || 15 > matchedHeading.score)) {
            matchedHeading = { id: filHeading.id, title: filHeading.title, score: 15 };
          }
        }
      }
    }

    if (termHit) {
      matchedTermsCount += 1;
    }
  }

  // Require all query terms to match for multi-word precision
  if (matchedTermsCount < terms.length || score === 0) {
    return null;
  }

  const snippetSource = doc.description || doc.plainText;
  const snippet = buildSnippet(
    bodyLower.includes(terms[0]) ? doc.plainText : snippetSource,
    terms,
  );

  return {
    slug: doc.slug,
    locale: doc.locale,
    title: doc.title,
    sectionTitle: doc.sectionTitle,
    snippet,
    anchorId: matchedHeading?.id,
    headingTitle: matchedHeading?.title,
    score,
    matchedViaEnglishFallback: !matchedDirectly && matchedViaFallback,
  };
}

export function searchDocs(query: string, locale: Locale, limit = 10): SearchResult[] {
  const queryLower = query.toLowerCase().trim();
  const terms = tokenize(queryLower);
  if (terms.length === 0) {
    return [];
  }

  const docs = getAllDocsForLocale(locale);
  const results: SearchResult[] = [];

  for (const doc of docs) {
    const enPartner = locale === 'fil' ? getDocPage('en', doc.slug) : undefined;
    const hit = scoreDoc(doc, queryLower, terms, enPartner);
    if (hit) {
      results.push(hit);
    }
  }

  results.sort((a, b) => b.score - a.score || a.title.localeCompare(b.title));
  return results.slice(0, limit);
}
