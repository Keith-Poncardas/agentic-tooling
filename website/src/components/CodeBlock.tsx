import { useState } from 'react';
import { Highlight, themes } from 'prism-react-renderer';
import { Check, Copy } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';
import { useTheme } from '../theme/ThemeContext';

interface CodeBlockProps {
  code: string;
  language?: string;
  title?: string;
}

const LANGUAGE_ALIASES: Record<string, string> = {
  sh: 'bash',
  shell: 'bash',
  zsh: 'bash',
  ps1: 'powershell',
  pwsh: 'powershell',
  yml: 'yaml',
  ts: 'typescript',
  tsx: 'tsx',
  js: 'javascript',
  jsx: 'jsx',
  py: 'python',
  md: 'markdown',
  text: 'markup',
  plaintext: 'markup',
};

export function CodeBlock({ code, language = 'bash', title }: CodeBlockProps) {
  const { ui } = useLocale();
  const { theme } = useTheme();
  const [copied, setCopied] = useState(false);

  const trimmed = code.replace(/\n$/, '');
  const normalizedLang = LANGUAGE_ALIASES[language.toLowerCase()] ?? language.toLowerCase();

  const handleCopy = async () => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(trimmed);
      }
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="my-5 overflow-hidden rounded-xl border border-slate-200 bg-slate-50 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between gap-2 border-b border-slate-200/80 bg-slate-100/80 px-4 py-2 dark:border-slate-800 dark:bg-slate-900/90">
        <div className="flex min-w-0 items-center gap-2">
          {title ? (
            <span className="truncate font-mono text-xs font-medium text-slate-700 dark:text-slate-300">
              {title}
            </span>
          ) : null}
          <span className="rounded bg-slate-200/80 px-1.5 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-wide text-slate-600 dark:bg-slate-800 dark:text-slate-400">
            {language}
          </span>
        </div>

        <button
          type="button"
          onClick={handleCopy}
          aria-label={copied ? ui.copiedCode : ui.copyCode}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
        >
          {copied ? (
            <>
              <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
              <span className="text-emerald-700 dark:text-emerald-300">{ui.copiedCode}</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5" />
              <span>{ui.copyCode}</span>
            </>
          )}
        </button>
      </div>

      <Highlight
        theme={theme === 'dark' ? themes.nightOwl : themes.github}
        code={trimmed}
        language={normalizedLang}
      >
        {({ className, style, tokens, getLineProps, getTokenProps }) => (
          <pre
            className={`${className} overflow-x-auto p-4 text-[13px] leading-6`}
            style={{ ...style, backgroundColor: 'transparent', margin: 0 }}
          >
            {tokens.map((line, i) => (
              <div key={i} {...getLineProps({ line })}>
                {line.map((token, key) => (
                  <span key={key} {...getTokenProps({ token })} />
                ))}
              </div>
            ))}
          </pre>
        )}
      </Highlight>
    </div>
  );
}
