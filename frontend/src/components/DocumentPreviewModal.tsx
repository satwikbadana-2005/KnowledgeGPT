import { useEffect, useRef } from "react";
import { FileText, Loader2, X } from "lucide-react";
import type { DocumentPreviewResponse } from "../types";
import { formatFileSize } from "./DocumentList";

interface DocumentPreviewModalProps {
  isOpen: boolean;
  loading: boolean;
  error: string | null;
  preview: DocumentPreviewResponse | null;
  highlightChunkId?: string | null;
  onClose: () => void;
}

export function DocumentPreviewModal({
  isOpen,
  loading,
  error,
  preview,
  highlightChunkId,
  onClose,
}: DocumentPreviewModalProps) {
  const highlightedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (isOpen && preview && highlightChunkId && highlightedRef.current) {
      highlightedRef.current.scrollIntoView({
        behavior: "smooth",
        block: "center",
      });
    }
  }, [isOpen, preview, highlightChunkId]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-[1px]">
      <div className="flex max-h-[86vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-700">
              <FileText className="h-4.5 w-4.5" />
            </div>
            <div className="min-w-0">
              <h2 className="truncate text-sm font-semibold text-slate-900">
                {preview?.document.filename || "Document Preview"}
              </h2>
              {preview && (
                <p className="text-xs text-slate-500">
                  {preview.document.file_type.toUpperCase()} •{" "}
                  {formatFileSize(preview.document.file_size)} •{" "}
                  {preview.document.page_count} page(s) •{" "}
                  {preview.chunks.length} indexed chunks
                </p>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close preview"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto bg-slate-50/70 p-5">
          {loading ? (
            <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
              <Loader2 className="h-5 w-5 animate-spin" />
              <span>Loading document content...</span>
            </div>
          ) : error ? (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          ) : preview && preview.chunks.length > 0 ? (
            <div className="space-y-3">
              {preview.chunks.map((chunk) => {
                const isHighlighted = chunk.chunk_id === highlightChunkId;
                return (
                  <div
                    key={chunk.chunk_id}
                    ref={isHighlighted ? highlightedRef : null}
                    className={`rounded-xl border p-4 text-sm leading-relaxed transition-colors ${
                      isHighlighted
                        ? "border-slate-900 bg-amber-50/60 shadow-sm ring-1 ring-slate-900/10"
                        : "border-slate-200 bg-white"
                    }`}
                  >
                    <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-500">
                      <span>
                        Chunk #{chunk.chunk_index + 1}
                        {chunk.page ? ` • Page ${chunk.page}` : ""}
                      </span>
                      {isHighlighted && (
                        <span className="rounded-full bg-slate-900 px-2 py-0.5 text-[10px] font-semibold text-white">
                          Cited Source
                        </span>
                      )}
                    </div>
                    <p className="whitespace-pre-wrap text-slate-700">
                      {chunk.content}
                    </p>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">
              No extracted chunks available for this document.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
