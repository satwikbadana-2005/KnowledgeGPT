export interface DocumentRecord {
  id: string;
  filename: string;
  original_filename: string;
  file_type: "pdf" | "docx" | "txt" | string;
  file_size: number;
  page_count: number;
  chunk_count: number;
  status: "processing" | "ready" | "failed" | string;
  error_message?: string | null;
  created_at: string;
}

export interface DocumentUploadResponse {
  document: DocumentRecord;
  message: string;
  renamed_from?: string | null;
}

export interface DocumentChunkPreview {
  chunk_id: string;
  chunk_index: number;
  page?: number | null;
  content: string;
}

export interface DocumentPreviewResponse {
  document: DocumentRecord;
  chunks: DocumentChunkPreview[];
}

export interface SourceReference {
  document_id: string;
  filename: string;
  page?: number | null;
  chunk_id: string;
  chunk_index: number;
  score?: number | null;
  snippet: string;
}

export interface ChatMessage {
  id: string;
  chat_id: string;
  role: "user" | "assistant" | string;
  content: string;
  sources: SourceReference[];
  created_at: string;
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  document_ids?: string[] | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatSessionDetail {
  chat: ChatSessionSummary;
  messages: ChatMessage[];
}

export interface ChatResponse {
  chat_id: string;
  chat_title: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
  sources: SourceReference[];
}

export interface HealthStatus {
  status: string;
  app_name: string;
  version: string;
  gemini_configured: boolean;
  gemini_model: string;
  embedding_model: string;
  chroma_connected: boolean;
  document_count: number;
  vector_count: number;
}

export interface RuntimeSettings {
  gemini_configured: boolean;
  gemini_model: string;
  gemini_embedding_model: string;
  chunk_size: number;
  chunk_overlap: number;
  retrieval_top_k: number;
  max_file_size_mb: number;
  temperature: number;
}

export interface RuntimeSettingsUpdate {
  gemini_model?: string;
  chunk_size?: number;
  chunk_overlap?: number;
  retrieval_top_k?: number;
  temperature?: number;
}

export interface UploadProgressItem {
  id: string;
  filename: string;
  size: number;
  status: "uploading" | "processing" | "success" | "error";
  progress: number;
  message?: string;
}
