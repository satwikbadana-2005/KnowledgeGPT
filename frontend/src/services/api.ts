import axios, { AxiosError } from "axios";
import type {
  ChatResponse,
  ChatSessionDetail,
  ChatSessionSummary,
  DocumentPreviewResponse,
  DocumentRecord,
  DocumentUploadResponse,
  HealthStatus,
  RuntimeSettings,
  RuntimeSettingsUpdate,
} from "../types";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120_000,
});

export function extractApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<{ detail?: unknown; message?: string }>;
    if (!axiosErr.response) {
      return "Unable to reach the KnowledgeGPT backend server. Please verify the API URL and ensure the backend service is running.";
    }
    const data = axiosErr.response.data;
    if (data) {
      if (typeof data.detail === "string") {
        return data.detail;
      }
      if (Array.isArray(data.detail) && data.detail.length > 0) {
        const first = data.detail[0] as { msg?: string };
        if (first?.msg) return first.msg;
      }
      if (typeof data.message === "string") {
        return data.message;
      }
    }
    return `Request failed with status ${axiosErr.response.status}.`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "An unexpected error occurred.";
}

export async function fetchHealth(): Promise<HealthStatus> {
  const { data } = await apiClient.get<HealthStatus>("/api/health");
  return data;
}

export async function fetchSettings(): Promise<RuntimeSettings> {
  const { data } = await apiClient.get<RuntimeSettings>("/api/settings");
  return data;
}

export async function updateSettings(
  payload: RuntimeSettingsUpdate
): Promise<RuntimeSettings> {
  const { data } = await apiClient.patch<RuntimeSettings>("/api/settings", payload);
  return data;
}

export async function fetchDocuments(): Promise<DocumentRecord[]> {
  const { data } = await apiClient.get<{ documents: DocumentRecord[] }>(
    "/api/documents"
  );
  return data.documents;
}

export async function uploadDocument(
  file: File,
  onProgress?: (percent: number) => void
): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const { data } = await apiClient.post<DocumentUploadResponse>(
    "/api/documents/upload",
    formData,
    {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (event) => {
        if (onProgress && event.total) {
          const pct = Math.min(95, Math.round((event.loaded * 100) / event.total));
          onProgress(pct);
        }
      },
    }
  );
  return data;
}

export async function previewDocument(
  documentId: string
): Promise<DocumentPreviewResponse> {
  const { data } = await apiClient.get<DocumentPreviewResponse>(
    `/api/documents/${documentId}/preview`
  );
  return data;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await apiClient.delete(`/api/documents/${documentId}`);
}

export async function fetchChats(): Promise<ChatSessionSummary[]> {
  const { data } = await apiClient.get<{ chats: ChatSessionSummary[] }>(
    "/api/chats"
  );
  return data.chats;
}

export async function createChat(
  title?: string,
  documentIds?: string[] | null
): Promise<ChatSessionSummary> {
  const { data } = await apiClient.post<ChatSessionSummary>("/api/chats", {
    title,
    document_ids: documentIds ?? null,
  });
  return data;
}

export async function fetchChatDetail(chatId: string): Promise<ChatSessionDetail> {
  const { data } = await apiClient.get<ChatSessionDetail>(`/api/chats/${chatId}`);
  return data;
}

export async function deleteChat(chatId: string): Promise<void> {
  await apiClient.delete(`/api/chats/${chatId}`);
}

export async function clearAllChats(): Promise<void> {
  await apiClient.delete("/api/chats");
}

export async function sendChatMessage(params: {
  question: string;
  chatId?: string | null;
  documentIds?: string[] | null;
  topK?: number;
}): Promise<ChatResponse> {
  const { data } = await apiClient.post<ChatResponse>("/api/chat", {
    question: params.question,
    chat_id: params.chatId ?? null,
    document_ids: params.documentIds ?? null,
    top_k: params.topK,
  });
  return data;
}
