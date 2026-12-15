import { isValidElement, type ReactNode } from 'react';
import ReactMarkdown, { type Components } from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext';
import {
  parseFenceMeta,
  parseHeadingText,
  parseTerminalFence,
  splitMarkdownBlocks,
} from '../content/markdownParser';
import { Callout } from './Callout';
import { CodeBlock } from './CodeBlock';
import { TerminalBlock } from './TerminalBlock';
import { MermaidDiagram } from './MermaidDiagram';

function flattenText(node: ReactNode): string {
  if (typeof node === 'string' || typeof node === 'number') {
    return String(node);
  }
  if (Array.isArray(node)) {
    return node.map(flattenText).join('');
  }
  if (isValidElement<{ children?: ReactNode }>(node)) {
    return flattenText(node.props.children);
  }
  return '';
}

function stripHeadingIdFromChildren(children: ReactNode): ReactNode {
  if (typeof children === 'string') {
    return children.replace(/\s*\{#[a-zA-Z0-9_-]+\}\s*$/, '');
  }
  if (Array.isArray(children)) {
    return children.map((child, idx) =>
      idx === children.length - 1 ? stripHeadingIdFromChildren(child) : child,
    );
  }
  return children;
}

function MarkdownSegmentView({ content }: { content: string }) {
  const { buildPath } = useLocale();

  const components: Components = {
    h2({ children }) {
      const { id } = parseHeadingText(flattenText(children));
      const cleanChildren = stripHeadingIdFromChildren(children);
      return (
        <h2 id={id} className="group flex items-center gap-2">
          <span>{cleanChildren}</span>
          <a
            href={`#${id}`}
            aria-label={`Link to section ${id}`}
            className="text-slate-400 opacity-0 !no-underline transition-opacity group-hover:opacity-100 hover:text-indigo-600 dark:hover:text-indigo-400"
          >
            #
          </a>
        </h2>
      );
    },
    h3({ children }) {
      const { id } = parseHeadingText(flattenText(children));
      const cleanChildren = stripHeadingIdFromChildren(children);
      return (
        <h3 id={id} className="group flex items-center gap-2">
          <span>{cleanChildren}</span>
          <a
            href={`#${id}`}
            aria-label={`Link to section ${id}`}
            className="text-slate-400 opacity-0 !no-underline transition-opacity group-hover:opacity-100 hover:text-indigo-600 dark:hover:text-indigo-400"
          >
            #
          </a>
        </h3>
      );
    },
    pre({ children }) {
      if (isValidElement<{ className?: string; children?: ReactNode; node?: { data?: { meta?: string } } }>(children)) {
        const className = children.props.className ?? '';
        const langMatch = className.match(/language-([\w-]+)/);
        const language = langMatch ? langMatch[1] : 'text';
        const rawCode = flattenText(children.props.children);
        const meta = children.props.node?.data?.meta;

        if (language === 'mermaid') {
          const attrs = parseFenceMeta(meta);
          return <MermaidDiagram chart={rawCode} caption={attrs.caption} />;
        }

        if (language === 'terminal') {
          const parsed = parseTerminalFence(rawCode, meta);
          return (
            <TerminalBlock
              shell={parsed.shell}
              caption={parsed.caption}
              command={parsed.command}
              output={parsed.output}
            />
          );
        }

        const attrs = parseFenceMeta(meta);
        return <CodeBlock code={rawCode} language={language} title={attrs.title} />;
      }
      return <pre>{children}</pre>;
    },
    table({ children }) {
      return (
        <div className="my-6 overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
          <table className="!my-0">{children}</table>
        </div>
      );
    },
    a({ href, children }) {
      if (!href) {
        return <a>{children}</a>;
      }
      if (href.startsWith('doc:')) {
        const target = href.slice(4);
        return <Link to={buildPath(target)}>{children}</Link>;
      }
      if (href.startsWith('/')) {
        return <Link to={href}>{children}</Link>;
      }
      if (href.startsWith('#')) {
        return <a href={href}>{children}</a>;
      }
      return (
        <a href={href} target="_blank" rel="noopener noreferrer">
          {children}
        </a>
      );
    },
  };

  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {content}
    </ReactMarkdown>
  );
}

export function MarkdownRenderer({ body }: { body: string }) {
  const segments = splitMarkdownBlocks(body);

  return (
    <div>
      {segments.map((segment, index) => {
        if (segment.type === 'callout') {
          return (
            <Callout key={index} variant={segment.variant} title={segment.title}>
              <MarkdownSegmentView content={segment.content} />
            </Callout>
          );
        }
        return <MarkdownSegmentView key={index} content={segment.content} />;
      })}
    </div>
  );
}
