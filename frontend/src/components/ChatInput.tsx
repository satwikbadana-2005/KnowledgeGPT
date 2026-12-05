import { useRef, useState } from "react";
import { ArrowUp, Loader2, Paperclip } from "lucide-react";

interface ChatInputProps {
  disabled: boolean;
  onSend: (question: string) => Promise<void>;
  onUploadFiles: (files: FileList | File[]) => Promise<void>;
}

export function ChatInput({
  disabled,
  onSend,
  onUploadFiles,
}: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const adjustHeight = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  };

  const handleSubmit = async () => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
    await onSend(trimmed);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void handleSubmit();
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      void onUploadFiles(e.target.files);
      e.target.value = "";
    }
  };

  return (
    <div className="border-t border-slate-200 bg-white px-4 py-3.5 sm:px-6">
      <div className="mx-auto max-w-3xl">
        <div className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-white px-3 py-2 shadow-xs transition-colors focus-within:border-slate-500">
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            className="hidden"
          />
          <button
            type="button"
            disabled={disabled}
            onClick={() => fileInputRef.current?.click()}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-800 disabled:opacity-40"
            title="Upload PDF, DOCX, or TXT document"
            aria-label="Upload document"
          >
            <Paperclip className="h-4.5 w-4.5" />
          </button>

          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            disabled={disabled}
            onChange={(e) => {
              setValue(e.target.value);
              adjustHeight();
            }}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your documents..."
            className="max-h-40 min-h-[36px] flex-1 resize-none bg-transparent py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:opacity-60"
          />

          <button
            type="button"
            disabled={disabled || !value.trim()}
            onClick={() => void handleSubmit()}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-white transition-colors hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
            title="Send question (Enter)"
            aria-label="Send message"
          >
            {disabled ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ArrowUp className="h-4.5 w-4.5" />
            )}
          </button>
        </div>
        <p className="mt-2 text-center text-[11px] text-slate-400">
          Answers are grounded in your uploaded documents. Press{" "}
          <span className="font-medium text-slate-500">Enter</span> to send,{" "}
          <span className="font-medium text-slate-500">Shift + Enter</span> for
          new line.
        </p>
      </div>
    </div>
  );
}
