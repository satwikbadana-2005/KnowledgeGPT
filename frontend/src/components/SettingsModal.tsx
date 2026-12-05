import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, Settings2, X } from "lucide-react";
import type { RuntimeSettings, RuntimeSettingsUpdate } from "../types";

interface SettingsModalProps {
  isOpen: boolean;
  settings: RuntimeSettings | null;
  onClose: () => void;
  onSave: (updates: RuntimeSettingsUpdate) => Promise<void>;
}

const GEMINI_MODEL_OPTIONS = [
  { value: "gemini-4-hydrogen", label: "Gemini 4 Hydrogen (Recommended)" },
  { value: "gemini-4-argon", label: "Gemini 4 Argon (Frontier Reasoning)" },
  { value: "gemini-4-neon", label: "Gemini 4 Neon" },
  { value: "gemini-3.8-flash", label: "Gemini 3.8 Flash" },
  { value: "gemini-3.5-flash-lite", label: "Gemini 3.5 Flash-Lite" },
];

export function SettingsModal({
  isOpen,
  settings,
  onClose,
  onSave,
}: SettingsModalProps) {
  const [geminiModel, setGeminiModel] = useState("gemini-4-hydrogen");
  const [chunkSize, setChunkSize] = useState(1000);
  const [chunkOverlap, setChunkOverlap] = useState(200);
  const [topK, setTopK] = useState(5);
  const [temperature, setTemperature] = useState(0.2);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState(false);

  useEffect(() => {
    if (settings && isOpen) {
      setGeminiModel(settings.gemini_model);
      setChunkSize(settings.chunk_size);
      setChunkOverlap(settings.chunk_overlap);
      setTopK(settings.retrieval_top_k);
      setTemperature(settings.temperature);
      setError(null);
      setSavedNotice(false);
    }
  }, [settings, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (chunkOverlap >= chunkSize) {
      setError("Chunk overlap must be smaller than chunk size.");
      return;
    }
    try {
      setSaving(true);
      setError(null);
      await onSave({
        gemini_model: geminiModel,
        chunk_size: chunkSize,
        chunk_overlap: chunkOverlap,
        retrieval_top_k: topK,
        temperature,
      });
      setSavedNotice(true);
      setTimeout(() => setSavedNotice(false), 2000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
              <Settings2 className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                RAG & Model Settings
              </h2>
              <p className="text-xs text-slate-500">
                Configure Gemini generation and chunking parameters
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close settings"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5 text-sm">
          {settings && (
            <div
              className={`flex items-start gap-2.5 rounded-xl border p-3 text-xs ${
                settings.gemini_configured
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-amber-200 bg-amber-50 text-amber-800"
              }`}
            >
              {settings.gemini_configured ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              ) : (
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              )}
              <div>
                <p className="font-semibold">
                  {settings.gemini_configured
                    ? "Gemini API Key Connected"
                    : "Gemini API Key Missing"}
                </p>
                <p className="mt-0.5 opacity-90">
                  {settings.gemini_configured
                    ? `Using ${settings.gemini_embedding_model} for embeddings.`
                    : "Set GOOGLE_API_KEY in backend/.env and restart the FastAPI server."}
                </p>
              </div>
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Gemini Chat Model
            </label>
            <select
              value={geminiModel}
              onChange={(e) => setGeminiModel(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-slate-400 focus:outline-none"
            >
              {GEMINI_MODEL_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
              {!GEMINI_MODEL_OPTIONS.some((o) => o.value === geminiModel) && (
                <option value={geminiModel}>{geminiModel}</option>
              )}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Chunk Size (chars)
              </label>
              <input
                type="number"
                min={200}
                max={4000}
                step={50}
                value={chunkSize}
                onChange={(e) => setChunkSize(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-slate-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Chunk Overlap (chars)
              </label>
              <input
                type="number"
                min={0}
                max={1000}
                step={25}
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-slate-400 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Retrieved Chunks (Top-K)
              </label>
              <input
                type="number"
                min={1}
                max={15}
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-slate-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                Temperature ({temperature.toFixed(1)})
              </label>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={temperature}
                onChange={(e) => setTemperature(Number(e.target.value))}
                className="mt-2.5 w-full accent-slate-900"
              />
            </div>
          </div>

          {error && (
            <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {error}
            </p>
          )}

          <div className="flex items-center justify-between border-t border-slate-100 pt-4">
            <span className="text-xs text-emerald-600 font-medium">
              {savedNotice ? "Settings updated." : ""}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Close
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                Save Changes
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
