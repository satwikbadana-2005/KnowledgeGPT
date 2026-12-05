import { useEffect, useRef } from "react";
import {
  AlertCircle,
  AlertTriangle,
  FileSearch,
  Filter,
  Loader2,
  Menu,
  Sparkles,
} from "lucide-react";
import type {
  ChatMessage,
  DocumentRecord,
  HealthStatus,
  SourceReference,
} from "../types";
import { LoadingIndicator } from "./LoadingIndicator";
import { MessageBubble } from "./MessageBubble";

interface ChatWindowProps {
  messages: ChatMessage[];
  loadingMessages: boolean;
  sending: boolean;
  error: string | null;
  activeChatTitle: string;
  documents: DocumentRecord[];
  selectedDocIds: string[];
  onClearDocFilter: () => void;
  health: HealthStatus | null;
  onOpenSidebar: () => void;
  onOpenSettings: () => void;
  onSelectSuggestedQuestion: (question: string) => void;
  onInspectSource: (source: SourceReference) => void;
  onDismissError: () => void;
}

const SUGGESTED_QUESTIONS = [
  {
    title: "Summarize this document.",
    description: "Get a concise executive overview of the uploaded content.",
  },
  {
    title: "What are the key concepts?",
    description: "Extract core definitions, terminology, and themes.",
  },
  {
    title: "Explain the main objectives.",
    description: "Identify the primary goals and intended outcomes.",
  },
  {
    title: "What are the important findings?",
    description: "Highlight conclusions, metrics, and key takeaways.",
  },
];

export function ChatWindow({
  messages,
  loadingMessages,
  sending,
  error,
  activeChatTitle,
  documents,
  selectedDocIds,
  onClearDocFilter,
  health,
  onOpenSidebar,
  onOpenSettings,
  onSelectSuggestedQuestion,
  onInspectSource,
  onDismissError,
}: ChatWindowProps) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const readyDocsCount = documents.filter((d) => d.status === "ready").length;
  const scopedDocs = documents.filter((d) => selectedDocIds.includes(d.id));

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-white">
      {/* Top Bar */}
      <header className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={onOpenSidebar}
            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 lg:hidden"
            aria-label="Open sidebar"
          >
            <Menu className="h-4.5 w-4.5" />
          </button>
          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold text-slate-900">
              {activeChatTitle}
            </h2>
            <p className="text-[11px] text-slate-500">
              {readyDocsCount === 0
                ? "Upload documents in the sidebar to begin"
                : scopedDocs.length > 0
                ? `Searching ${scopedDocs.length} selected document(s)`
                : `Searching all ${readyDocsCount} indexed document(s)`}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {scopedDocs.length > 0 && (
            <button
              type="button"
              onClick={onClearDocFilter}
              className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              title="Clear document filter and search all documents"
            >
              <Filter className="h-3 w-3 text-slate-500" />
              <span>{scopedDocs.length} scoped</span>
              <span className="text-slate-400">×</span>
            </button>
          )}

          {health && (
            <button
              type="button"
              onClick={onOpenSettings}
              className={`hidden sm:inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-colors ${
                health.gemini_configured
                  ? "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  : "border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health.gemini_configured ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              <span>
                {health.gemini_configured
                  ? health.gemini_model
                  : "API Key Required"}
              </span>
            </button>
          )}
        </div>
      </header>

      {/* Missing API Key Banner */}
      {health && !health.gemini_configured && (
        <div className="border-b border-amber-200 bg-amber-50 px-4 py-2.5 sm:px-6">
          <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 text-xs text-amber-900">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
              <span>
                <strong>Gemini API key not configured.</strong> Add{" "}
                <code className="rounded bg-amber-100 px-1 py-0.5">
                  GOOGLE_API_KEY
                </code>{" "}
                in <code className="rounded bg-amber-100 px-1 py-0.5">backend/.env</code>{" "}
                and restart the backend server to upload and query documents.
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Main Message Scroll Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
        <div className="mx-auto max-w-3xl">
          {loadingMessages ? (
            <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
              <Loader2 className="h-4.5 w-4.5 animate-spin" />
              <span>Loading conversation...</span>
            </div>
          ) : messages.length === 0 ? (
            <div className="py-8 sm:py-14">
              <div className="text-center">
                <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 shadow-xs">
                  <Sparkles className="h-5.5 w-5.5 text-slate-800" />
                </div>
                <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                  Your documents. Your answers. Powered by AI.
                </h1>
                <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-slate-500">
                  Upload PDF, DOCX, or TXT files and ask natural-language
                  questions. KnowledgeGPT retrieves relevant passages and
                  generates grounded answers with verifiable source citations.
                </p>
              </div>

              <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
                {SUGGESTED_QUESTIONS.map((item) => (
                  <button
                    key={item.title}
                    type="button"
                    disabled={sending}
                    onClick={() => onSelectSuggestedQuestion(item.title)}
                    className="group rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-2xs transition-all hover:border-slate-300 hover:bg-slate-50/70 hover:shadow-sm disabled:opacity-50"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-800 group-hover:text-slate-950">
                        {item.title}
                      </span>
                      <FileSearch className="h-4 w-4 shrink-0 text-slate-400 transition-colors group-hover:text-slate-700" />
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      {item.description}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              {messages.map((msg) => (
                <MessageBubble
                  key={msg.id}
                  message={msg}
                  onInspectSource={onInspectSource}
                />
              ))}
              {sending && <LoadingIndicator />}
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
                <span>{error}</span>
              </div>
              <button
                type="button"
                onClick={onDismissError}
                className="font-medium text-red-600 hover:underline"
              >
                Dismiss
              </button>
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      </div>
    </div>
  );
}
