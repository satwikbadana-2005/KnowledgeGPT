import { useState } from "react";
import { Eye, FileText, Loader2, Trash2 } from "lucide-react";
import type { DocumentRecord } from "../types";

interface DocumentListProps {
  documents: DocumentRecord[];
  loading: boolean;
  selectedDocIds: string[];
  onToggleSelectDoc: (docId: string) => void;
  onPreviewDoc: (docId: string) => void;
  onDeleteDoc: (docId: string) => Promise<void>;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentList({
  documents,
  loading,
  selectedDocIds,
  onToggleSelectDoc,
  onPreviewDoc,
  onDeleteDoc,
}: DocumentListProps) {
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDelete = async (docId: string) => {
    try {
      setDeletingId(docId);
      await onDeleteDoc(docId);
    } finally {
      setDeletingId(null);
    }
  };

  if (loading && documents.length === 0) {
    return (
      <div className="flex items-center gap-2 px-2 py-3 text-xs text-slate-400">
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        <span>Loading documents...</span>
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <p className="px-2 py-2 text-xs text-slate-400">
        No documents uploaded yet.
      </p>
    );
  }

  return (
    <ul className="space-y-1">
      {documents.map((doc) => {
        const isSelected = selectedDocIds.includes(doc.id);
        const isDeleting = deletingId === doc.id;
        return (
          <li
            key={doc.id}
            className={`group flex items-center justify-between gap-2 rounded-lg border px-2.5 py-2 transition-colors ${
              isSelected
                ? "border-slate-300 bg-white shadow-2xs"
                : "border-transparent hover:border-slate-200 hover:bg-white"
            }`}
          >
            <div className="flex min-w-0 flex-1 items-start gap-2">
              <input
                type="checkbox"
                checked={isSelected}
                onChange={() => onToggleSelectDoc(doc.id)}
                title="Scope chat to selected documents"
                className="mt-1 h-3.5 w-3.5 shrink-0 rounded border-slate-300 text-slate-900 focus:ring-slate-500 cursor-pointer"
              />
              <button
                type="button"
                onClick={() => onPreviewDoc(doc.id)}
                className="min-w-0 flex-1 text-left"
                title={`${doc.filename} (${formatFileSize(doc.file_size)}) — Click to preview`}
              >
                <div className="flex items-center gap-1.5">
                  <FileText className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                  <span className="truncate text-xs font-medium text-slate-800">
                    {doc.filename}
                  </span>
                </div>
                <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                  <span className="uppercase font-medium text-slate-500">
                    {doc.file_type}
                  </span>
                  <span>•</span>
                  <span>{formatFileSize(doc.file_size)}</span>
                  <span>•</span>
                  <span>{doc.chunk_count} chunks</span>
                  <span
                    className={`rounded px-1 py-0 text-[10px] font-medium ${
                      doc.status === "ready"
                        ? "bg-emerald-50 text-emerald-700"
                        : doc.status === "failed"
                        ? "bg-red-50 text-red-700"
                        : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {doc.status}
                  </span>
                </div>
              </button>
            </div>

            <div className="flex shrink-0 items-center gap-0.5 opacity-80 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity">
              <button
                type="button"
                onClick={() => onPreviewDoc(doc.id)}
                className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                title="Preview extracted text"
                aria-label={`Preview ${doc.filename}`}
              >
                <Eye className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                disabled={isDeleting}
                onClick={() => void handleDelete(doc.id)}
                className="rounded-md p-1 text-slate-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                title="Delete document"
                aria-label={`Delete ${doc.filename}`}
              >
                {isDeleting ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="h-3.5 w-3.5" />
                )}
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
