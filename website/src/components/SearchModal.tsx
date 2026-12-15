import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CornerDownLeft, FileText, Hash, Search, X } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext';
import { searchDocs, type SearchResult } from '../content/searchIndex';

interface SearchModalProps {
  open: boolean;
  onClose: () => void;
}

export function SearchModal({ open, onClose }: SearchModalProps) {
  const { locale, ui, buildPath } = useLocale();
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);

  const results = useMemo(() => searchDocs(query, locale, 10), [query, locale]);

  useEffect(() => {
    if (open) {
      setActiveIndex(0);
      window.setTimeout(() => inputRef.current?.focus(), 0);
    } else {
      setQuery('');
    }
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query, locale]);

  if (!open) return null;

  const selectResult = (hit: SearchResult) => {
    const hash = hit.anchorId ? `#${hit.anchorId}` : '';
    navigate(`${buildPath(hit.slug)}${hash}`);
    onClose();
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveIndex((prev) => (results.length > 0 ? (prev + 1) % results.length : 0));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveIndex((prev) =>
        results.length > 0 ? (prev - 1 + results.length) % results.length : 0,
      );
    } else if (event.key === 'Enter' && results[activeIndex]) {
      event.preventDefault();
      selectResult(results[activeIndex]);
    } else if (event.key === 'Escape') {
      event.preventDefault();
      onClose();
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-slate-900/55 p-4 pt-16 backdrop-blur-xs sm:pt-20"
      role="dialog"
      aria-modal="true"
      aria-label={ui.searchModalTitle}
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Search Input Bar */}
        <div className="flex items-center gap-3 border-b border-slate-200 px-4 py-3.5 dark:border-slate-800">
          <Search className="h-5 w-5 shrink-0 text-indigo-600 dark:text-indigo-400" />
          <input
            ref={inputRef}
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={ui.searchInputPlaceholder}
            aria-label={ui.searchModalTitle}
            className="w-full bg-transparent text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none dark:text-white dark:placeholder:text-slate-500"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Results Panel */}
        <div className="max-h-[60vh] overflow-y-auto p-2">
          {query.trim().length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-slate-500 dark:text-slate-400">
              {ui.searchEmptyPrompt}
            </p>
          ) : results.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-slate-500 dark:text-slate-400">
              {ui.searchNoResults}
            </p>
          ) : (
            <ul role="listbox" aria-label={ui.searchModalTitle} className="space-y-1">
              {results.map((hit, index) => {
                const isActive = index === activeIndex;
                return (
                  <li key={`${hit.slug}-${hit.anchorId ?? 'root'}`} role="option" aria-selected={isActive}>
                    <button
                      type="button"
                      onMouseEnter={() => setActiveIndex(index)}
                      onClick={() => selectResult(hit)}
                      className={`flex w-full items-start gap-3 rounded-xl px-3.5 py-3 text-left transition-colors ${
                        isActive
                          ? 'bg-indigo-50 text-indigo-950 dark:bg-indigo-500/15 dark:text-white'
                          : 'text-slate-700 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800/60'
                      }`}
                    >
                      <div
                        className={`mt-0.5 rounded-lg p-1.5 ${
                          isActive
                            ? 'bg-indigo-100 text-indigo-700 dark:bg-indigo-500/25 dark:text-indigo-300'
                            : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                        }`}
                      >
                        {hit.anchorId ? (
                          <Hash className="h-4 w-4" />
                        ) : (
                          <FileText className="h-4 w-4" />
                        )}
                      </div>

                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-slate-900 dark:text-white">
                            {hit.title}
                          </span>
                          {hit.sectionTitle && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-medium text-slate-500 dark:bg-slate-800 dark:text-slate-400">
                              {hit.sectionTitle}
                            </span>
                          )}
                          {hit.matchedViaEnglishFallback && (
                            <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[10.5px] font-medium text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
                              {ui.searchCrossLangMatch}
                            </span>
                          )}
                        </div>

                        {hit.headingTitle && (
                          <p className="mt-0.5 text-xs font-medium text-indigo-600 dark:text-indigo-400">
                            # {hit.headingTitle}
                          </p>
                        )}

                        <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                          {hit.snippet}
                        </p>
                      </div>

                      {isActive && (
                        <CornerDownLeft className="mt-1 h-4 w-4 shrink-0 text-indigo-500 dark:text-indigo-400" />
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {/* Footer Keyboard Hints */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50/80 px-4 py-2.5 text-[11px] text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1">
              <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 font-mono text-[10px] dark:border-slate-700 dark:bg-slate-900">
                ↑↓
              </kbd>
              {ui.searchHintNavigate}
            </span>
            <span className="inline-flex items-center gap-1">
              <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 font-mono text-[10px] dark:border-slate-700 dark:bg-slate-900">
                Enter
              </kbd>
              {ui.searchHintSelect}
            </span>
            <span className="inline-flex items-center gap-1">
              <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 font-mono text-[10px] dark:border-slate-700 dark:bg-slate-900">
                Esc
              </kbd>
              {ui.searchHintClose}
            </span>
          </div>
          <span className="font-mono uppercase">{locale}</span>
        </div>
      </div>
    </div>
  );
}
