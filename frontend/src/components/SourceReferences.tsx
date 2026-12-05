import { BookOpen, ExternalLink, FileText } from "lucide-react";
import type { SourceReference } from "../types";

interface SourceReferencesProps {
  sources: SourceReference[];
  onInspectSource: (source: SourceReference) => void;
}

export function SourceReferences({
  sources,
  onInspectSource,
}: SourceReferencesProps) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3.5 border-t border-slate-100 pt-3">
      <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
        <BookOpen className="h-3.5 w-3.5" />
        <span>Sources</span>
      </div>
      <div className="flex flex-wrap gap-2">
        {sources.map((src) => {
          const label = src.page
            ? `${src.filename} – Page ${src.page}`
            : src.filename;
          return (
            <button
              key={src.chunk_id}
              type="button"
              onClick={() => onInspectSource(src)}
              title={src.snippet || "Click to inspect extracted text"}
              className="group inline-flex max-w-full items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-left text-xs font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-100 hover:text-slate-900"
            >
              <FileText className="h-3.5 w-3.5 shrink-0 text-slate-500" />
              <span className="truncate max-w-[240px]">{label}</span>
              {typeof src.score === "number" && (
                <span className="rounded bg-white px-1.5 py-0.5 text-[10px] font-medium text-slate-500 border border-slate-200">
                  {Math.round(Math.max(0, Math.min(1, src.score)) * 100)}%
                </span>
              )}
              <ExternalLink className="h-3 w-3 shrink-0 text-slate-400 opacity-0 transition-opacity group-hover:opacity-100" />
            </button>
          );
        })}
      </div>
    </div>
  );
}
