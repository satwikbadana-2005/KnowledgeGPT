import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Check, Copy, Sparkles, User } from "lucide-react";
import type { ChatMessage, SourceReference } from "../types";
import { SourceReferences } from "./SourceReferences";

interface MessageBubbleProps {
  message: ChatMessage;
  onInspectSource: (source: SourceReference) => void;
}

export function MessageBubble({
  message,
  onInspectSource,
}: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API fallback ignored if denied
    }
  };

  if (isUser) {
    return (
      <div className="flex justify-end py-1.5">
        <div className="flex max-w-[85%] sm:max-w-[75%] items-start gap-3">
          <div className="rounded-2xl bg-slate-900 px-4 py-3 text-sm leading-relaxed text-white shadow-xs whitespace-pre-wrap">
            {message.content}
          </div>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-100 border border-slate-200 text-slate-600">
            <User className="h-4 w-4" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-3.5 py-2">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-slate-200 bg-white shadow-xs">
        <Sparkles className="h-4 w-4 text-slate-800" />
      </div>
      <div className="min-w-0 flex-1 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-xs">
        <div className="mb-1.5 flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-500">
            KnowledgeGPT
          </span>
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-800"
            title="Copy response"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600" />
                <span className="text-emerald-600">Copied</span>
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>

        <div className="markdown-body">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>

        <SourceReferences
          sources={message.sources}
          onInspectSource={onInspectSource}
        />
      </div>
    </div>
  );
}
