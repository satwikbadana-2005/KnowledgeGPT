import { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  UploadCloud,
  X,
} from "lucide-react";
import type { UploadProgressItem } from "../types";

interface DocumentUploadProps {
  uploadItems: UploadProgressItem[];
  onUploadFiles: (files: FileList | File[]) => Promise<void>;
  onDismissItem: (id: string) => void;
  maxFileSizeMb: number;
}

export function DocumentUpload({
  uploadItems,
  onUploadFiles,
  onDismissItem,
  maxFileSizeMb,
}: DocumentUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      void onUploadFiles(e.dataTransfer.files);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      void onUploadFiles(e.target.files);
      e.target.value = "";
    }
  };

  return (
    <div className="space-y-2">
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        className={`cursor-pointer rounded-xl border border-dashed px-3 py-3.5 text-center transition-colors ${
          isDragging
            ? "border-slate-800 bg-slate-100"
            : "border-slate-300 bg-white hover:border-slate-400 hover:bg-slate-50"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          onChange={handleFileChange}
          className="hidden"
        />
        <UploadCloud className="mx-auto h-5 w-5 text-slate-500" />
        <p className="mt-1.5 text-xs font-medium text-slate-700">
          Drop files or <span className="underline">browse</span>
        </p>
        <p className="mt-0.5 text-[11px] text-slate-400">
          PDF, DOCX, TXT up to {maxFileSizeMb} MB
        </p>
      </div>

      {uploadItems.length > 0 && (
        <div className="space-y-1.5">
          {uploadItems.map((item) => (
            <div
              key={item.id}
              className={`rounded-lg border px-2.5 py-2 text-xs ${
                item.status === "error"
                  ? "border-red-200 bg-red-50 text-red-700"
                  : item.status === "success"
                  ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                  : "border-slate-200 bg-white text-slate-700"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex min-w-0 items-start gap-1.5">
                  {item.status === "error" ? (
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-red-600" />
                  ) : item.status === "success" ? (
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  ) : (
                    <Loader2 className="mt-0.5 h-3.5 w-3.5 shrink-0 animate-spin text-slate-600" />
                  )}
                  <div className="min-w-0">
                    <p className="truncate font-medium">{item.filename}</p>
                    {item.message && (
                      <p className="mt-0.5 text-[11px] leading-snug opacity-90">
                        {item.message}
                      </p>
                    )}
                  </div>
                </div>
                {(item.status === "success" || item.status === "error") && (
                  <button
                    type="button"
                    onClick={() => onDismissItem(item.id)}
                    className="rounded p-0.5 opacity-60 hover:opacity-100"
                    aria-label="Dismiss status"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
              {(item.status === "uploading" || item.status === "processing") && (
                <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-slate-800 transition-all duration-300"
                    style={{ width: `${item.progress}%` }}
                  />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
