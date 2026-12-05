import { Sparkles } from "lucide-react";

export function LoadingIndicator() {
  return (
    <div className="flex items-start gap-3.5 py-2">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-slate-200 bg-white shadow-xs">
        <Sparkles className="h-4 w-4 text-slate-700 animate-pulse" />
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-xs">
        <div className="flex items-center gap-2 text-sm text-slate-600">
          <span className="flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.3s]" />
            <span className="h-1.5 w-1.5 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.15s]" />
            <span className="h-1.5 w-1.5 rounded-full bg-slate-400 animate-bounce" />
          </span>
          <span className="text-xs font-medium text-slate-500">
            Searching documents & generating answer...
          </span>
        </div>
      </div>
    </div>
  );
}
