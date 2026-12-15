import type { TocItem } from '../types/docs';
import type { CalloutVariant } from '../components/Callout';

export interface DocFrontmatter {
  title: string;
  description: string;
  badge?: string;
  keywords: string[];
}

export interface ParsedMarkdownDoc {
  frontmatter: DocFrontmatter;
  body: string;
  headings: TocItem[];
  plainText: string;
  cliTokens: string[];
}

export type MarkdownSegment =
  | { type: 'markdown'; content: string }
  | { type: 'callout'; variant: CalloutVariant; title?: string; content: string };

export interface ParsedTerminalBlock {
  shell: string;
  caption?: string;
  command: string;
  output?: string;
}

export interface ExtractedLink {
  href: string;
  line: number;
}

export function slugifyHeading(text: string): string {
  return text
    .toLowerCase()
    .replace(/`([^`]+)`/g, '$1')
    .replace(/[^\w\s-]/g, '')
    .trim()
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-');
}

export function parseHeadingText(raw: string): { title: string; id: string } {
  const explicitMatch = raw.trim().match(/^(.*?)\s*\{#([a-zA-Z0-9_-]+)\}\s*$/);
  if (explicitMatch) {
    const title = explicitMatch[1].trim();
    const id = explicitMatch[2].trim();
    return { title, id };
  }
  const title = raw.trim();
  return { title, id: slugifyHeading(title) };
}

function unquote(value: string): string {
  const trimmed = value.trim();
  if (
    (trimmed.startsWith('"') && trimmed.endsWith('"')) ||
    (trimmed.startsWith("'") && trimmed.endsWith("'"))
  ) {
    return trimmed.slice(1, -1);
  }
  return trimmed;
}

export function parseFrontmatter(raw: string): { frontmatter: DocFrontmatter; body: string } {
  const normalized = raw.replace(/\r\n/g, '\n');
  const match = normalized.match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);
  if (!match) {
    return {
      frontmatter: { title: '', description: '', keywords: [] },
      body: normalized.trim(),
    };
  }

  const header = match[1];
  const body = match[2].trim();
  const data: Record<string, string> = {};

  for (const line of header.split('\n')) {
    const colonIdx = line.indexOf(':');
    if (colonIdx === -1) continue;
    const key = line.slice(0, colonIdx).trim();
    const val = line.slice(colonIdx + 1).trim();
    if (key) {
      data[key] = val;
    }
  }

  let keywords: string[] = [];
  if (data.keywords) {
    const rawKw = data.keywords.trim();
    const inner = rawKw.startsWith('[') && rawKw.endsWith(']') ? rawKw.slice(1, -1) : rawKw;
    keywords = inner
      .split(',')
      .map((item) => unquote(item))
      .filter(Boolean);
  }

  return {
    frontmatter: {
      title: unquote(data.title ?? ''),
      description: unquote(data.description ?? ''),
      badge: data.badge ? unquote(data.badge) : undefined,
      keywords,
    },
    body,
  };
}

export function extractHeadings(body: string): TocItem[] {
  const headings: TocItem[] = [];
  const seen = new Map<string, number>();
  let inFence = false;

  for (const line of body.replace(/\r\n/g, '\n').split('\n')) {
    const trimmed = line.trim();
    if (trimmed.startsWith('```')) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;

    const match = trimmed.match(/^(#{2,3})\s+(.+)$/);
    if (!match) continue;

    const level = match[1].length as 2 | 3;
    const parsed = parseHeadingText(match[2]);
    const baseId = parsed.id || 'section';
    const count = seen.get(baseId) ?? 0;
    seen.set(baseId, count + 1);
    const id = count === 0 ? baseId : `${baseId}-${count + 1}`;

    headings.push({
      id,
      title: parsed.title.replace(/`([^`]+)`/g, '$1'),
      level,
    });
  }

  return headings;
}

const VALID_CALLOUTS = new Set<CalloutVariant>(['note', 'tip', 'warning', 'important']);

export function splitMarkdownBlocks(body: string): MarkdownSegment[] {
  const lines = body.replace(/\r\n/g, '\n').split('\n');
  const segments: MarkdownSegment[] = [];
  let buffer: string[] = [];
  let inFence = false;

  const flushMarkdown = () => {
    const joined = buffer.join('\n').trim();
    if (joined) {
      segments.push({ type: 'markdown', content: joined });
    }
    buffer = [];
  };

  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (trimmed.startsWith('```')) {
      inFence = !inFence;
      buffer.push(line);
      i += 1;
      continue;
    }

    if (!inFence) {
      const openMatch = trimmed.match(/^:::(note|tip|warning|important)(?:\s+(.*))?$/i);
      if (openMatch) {
        const variant = openMatch[1].toLowerCase() as CalloutVariant;
        if (VALID_CALLOUTS.has(variant)) {
          flushMarkdown();
          const customTitle = openMatch[2]?.trim() || undefined;
          const calloutLines: string[] = [];
          let innerFence = false;
          i += 1;
          while (i < lines.length) {
            const innerLine = lines[i];
            const innerTrimmed = innerLine.trim();
            if (innerTrimmed.startsWith('```')) {
              innerFence = !innerFence;
            }
            if (!innerFence && innerTrimmed === ':::') {
              break;
            }
            calloutLines.push(innerLine);
            i += 1;
          }
          segments.push({
            type: 'callout',
            variant,
            title: customTitle,
            content: calloutLines.join('\n').trim(),
          });
          i += 1;
          continue;
        }
      }
    }

    buffer.push(line);
    i += 1;
  }

  flushMarkdown();
  return segments;
}

export function parseFenceMeta(meta?: string): Record<string, string> {
  if (!meta) return {};
  const result: Record<string, string> = {};
  const regex = /(\w+)=(?:"([^"]*)"|'([^']*)'|(\S+))/g;
  let match: RegExpExecArray | null;
  while ((match = regex.exec(meta)) !== null) {
    result[match[1]] = match[2] ?? match[3] ?? match[4] ?? '';
  }
  return result;
}

export function parseTerminalFence(rawCode: string, meta?: string): ParsedTerminalBlock {
  const attrs = parseFenceMeta(meta);
  const lines = rawCode.replace(/\r\n/g, '\n').split('\n');

  let shell = attrs.shell || 'PowerShell';
  let caption = attrs.caption || undefined;
  let startIdx = 0;

  // Also support inline metadata headers (# shell: Bash, # caption: ...) for portability
  while (startIdx < lines.length) {
    const trimmed = lines[startIdx].trim();
    const shellLine = trimmed.match(/^#\s*shell:\s*(.+)$/i);
    if (shellLine) {
      shell = shellLine[1].trim();
      startIdx += 1;
      continue;
    }
    const captionLine = trimmed.match(/^#\s*caption:\s*(.+)$/i);
    if (captionLine) {
      caption = captionLine[1].trim();
      startIdx += 1;
      continue;
    }
    break;
  }

  const remaining = lines.slice(startIdx);
  const dividerIdx = remaining.findIndex((line) => line.trim() === '---output---');
  if (dividerIdx === -1) {
    return {
      shell,
      caption,
      command: remaining.join('\n').trim(),
    };
  }

  return {
    shell,
    caption,
    command: remaining.slice(0, dividerIdx).join('\n').trim(),
    output: remaining.slice(dividerIdx + 1).join('\n').trim(),
  };
}

export function extractInlineCommands(body: string): string[] {
  const matches = new Set<string>();
  const cliRegex = /\b(?:atool(?:\s+[a-z0-9_-]+){0,3}|\/agentic-[a-z0-9-]+)\b/gi;
  let match: RegExpExecArray | null;
  while ((match = cliRegex.exec(body)) !== null) {
    matches.add(match[0].trim().toLowerCase());
  }
  return Array.from(matches);
}

export function stripMarkdownToPlainText(body: string): string {
  return body
    .replace(/\r\n/g, '\n')
    .replace(/```mermaid[\s\S]*?```/g, ' ')
    .replace(/```[^\n]*\n/g, ' ')
    .replace(/```/g, ' ')
    .replace(/^:::(?:note|tip|warning|important)?.*$/gim, ' ')
    .replace(/^:::$/gm, ' ')
    .replace(/\{#[a-zA-Z0-9_-]+\}/g, '')
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/[#>*_~|]+/g, ' ')
    .replace(/---output---/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function extractInternalLinks(body: string): ExtractedLink[] {
  const links: ExtractedLink[] = [];
  const lines = body.replace(/\r\n/g, '\n').split('\n');
  let inFence = false;

  lines.forEach((line, idx) => {
    const trimmed = line.trim();
    if (trimmed.startsWith('```')) {
      inFence = !inFence;
      return;
    }
    if (inFence) return;

    // Remove inline code spans before scanning for markdown links
    const withoutInlineCode = line.replace(/`[^`]*`/g, '');
    const regex = /(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
    let match: RegExpExecArray | null;
    while ((match = regex.exec(withoutInlineCode)) !== null) {
      const href = match[1];
      if (
        href.startsWith('http://') ||
        href.startsWith('https://') ||
        href.startsWith('mailto:')
      ) {
        continue;
      }
      links.push({ href, line: idx + 1 });
    }
  });

  return links;
}

export function parseMarkdownDocument(raw: string): ParsedMarkdownDoc {
  const { frontmatter, body } = parseFrontmatter(raw);
  return {
    frontmatter,
    body,
    headings: extractHeadings(body),
    plainText: stripMarkdownToPlainText(body),
    cliTokens: extractInlineCommands(body),
  };
}
