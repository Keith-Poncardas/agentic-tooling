import { useEffect, useId, useState } from 'react';
import { useTheme } from '../theme/ThemeContext';
import { useLocale } from '../i18n/LocaleContext';

interface MermaidDiagramProps {
  chart: string;
  caption?: string;
}

export function MermaidDiagram({ chart, caption }: MermaidDiagramProps) {
  const { theme } = useTheme();
  const { ui } = useLocale();
  const rawId = useId();
  const safeId = `mermaid-${rawId.replace(/[^a-zA-Z0-9]/g, '')}`;
  const [svg, setSvg] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function renderChart() {
      try {
        const mermaidModule = await import('mermaid');
        const mermaid = mermaidModule.default;
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: 'loose',
          theme: theme === 'dark' ? 'dark' : 'neutral',
          fontFamily: 'Inter, ui-sans-serif, system-ui, sans-serif',
        });
        const uniqueRenderId = `${safeId}-${theme}-${Date.now()}`;
        const result = await mermaid.render(uniqueRenderId, chart.trim());
        if (!cancelled) {
          setSvg(result.svg);
          setFailed(false);
        }
      } catch {
        if (!cancelled) {
          setSvg(null);
          setFailed(true);
        }
      }
    }

    renderChart();
    return () => {
      cancelled = true;
    };
  }, [chart, theme, safeId]);

  return (
    <figure className="my-6 overflow-hidden rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900/70">
      {svg && !failed ? (
        <div
          className="flex justify-center overflow-x-auto [&_svg]:max-w-full"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      ) : (
        <div className="rounded-lg border border-slate-200/80 bg-white p-3 dark:border-slate-800 dark:bg-slate-950">
          <p className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wide text-slate-400">
            {ui.diagramFallbackTitle}
          </p>
          <pre className="overflow-x-auto font-mono text-xs leading-5 text-slate-700 dark:text-slate-300">
            <code>{chart.trim()}</code>
          </pre>
        </div>
      )}
      {caption && (
        <figcaption className="mt-3 text-center text-xs font-medium text-slate-500 dark:text-slate-400">
          {caption}
        </figcaption>
      )}
    </figure>
  );
}
