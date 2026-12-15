import { useState } from 'react';
import { Check, ChevronDown, ChevronRight, Copy, Terminal } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';

interface TerminalBlockProps {
  command: string;
  shell?: string;
  output?: string;
  defaultOpenOutput?: boolean;
  caption?: string;
}

export function TerminalBlock({
  command,
  shell = 'PowerShell',
  output,
  defaultOpenOutput = true,
  caption,
}: TerminalBlockProps) {
  const { ui } = useLocale();
  const [copied, setCopied] = useState(false);
  const [showOutput, setShowOutput] = useState(defaultOpenOutput);

  const trimmedCommand = command.trim();

  const handleCopy = async () => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(trimmedCommand);
      }
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="my-5 overflow-hidden rounded-xl border border-slate-800 bg-slate-950 text-slate-100 shadow-sm">
      {/* Terminal Top Bar */}
      <div className="flex items-center justify-between gap-2 border-b border-slate-800 bg-slate-900 px-4 py-2">
        <div className="flex items-center gap-2.5">
          <div className="flex items-center gap-1.5" aria-hidden="true">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
          </div>
          <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] font-medium text-indigo-300">
            <Terminal className="h-3 w-3" />
            {shell}
          </span>
          {caption && (
            <span className="hidden text-xs text-slate-400 sm:inline">{caption}</span>
          )}
        </div>

        <button
          type="button"
          onClick={handleCopy}
          aria-label={copied ? ui.copiedCode : ui.copyCode}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700 hover:text-white"
        >
          {copied ? (
            <>
              <Check className="h-3.5 w-3.5 text-emerald-400" />
              <span className="text-emerald-300">{ui.copiedCode}</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5" />
              <span>{ui.copyCode}</span>
            </>
          )}
        </button>
      </div>

      {/* Command Input */}
      <pre className="overflow-x-auto px-4 py-3.5 font-mono text-[13px] leading-6 text-slate-100">
        <code>
          {trimmedCommand.split('\n').map((line, idx) => (
            <div key={idx} className="flex gap-2">
              <span className="select-none text-indigo-400" aria-hidden="true">
                {shell.toLowerCase().includes('powershell') ? 'PS>' : '$'}
              </span>
              <span>{line}</span>
            </div>
          ))}
        </code>
      </pre>

      {/* Optional Expected Output */}
      {output && (
        <div className="border-t border-slate-800 bg-slate-900/60">
          <button
            type="button"
            onClick={() => setShowOutput((prev) => !prev)}
            aria-expanded={showOutput}
            className="flex w-full items-center justify-between px-4 py-2 text-left text-xs font-semibold text-slate-400 transition-colors hover:text-slate-200"
          >
            <span>{ui.expectedOutput}</span>
            <span className="inline-flex items-center gap-1 text-[11px] font-medium">
              {showOutput ? ui.hideOutput : ui.showOutput}
              {showOutput ? (
                <ChevronDown className="h-3.5 w-3.5" />
              ) : (
                <ChevronRight className="h-3.5 w-3.5" />
              )}
            </span>
          </button>

          {showOutput && (
            <pre className="overflow-x-auto border-t border-slate-800/80 px-4 py-3 font-mono text-xs leading-5 text-emerald-300/95">
              <code>{output.trim()}</code>
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
