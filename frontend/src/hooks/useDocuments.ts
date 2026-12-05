import { useCallback, useEffect, useState } from "react";
import {
  deleteDocument as apiDeleteDocument,
  extractApiErrorMessage,
  fetchDocuments,
  uploadDocument as apiUploadDocument,
} from "../services/api";
import type { DocumentRecord, UploadProgressItem } from "../types";

const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];

export function useDocuments(maxFileSizeMb: number = 25) {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [uploadItems, setUploadItems] = useState<UploadProgressItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadDocuments = useCallback(async () => {
    try {
      setLoading(true);
      const list = await fetchDocuments();
      setDocuments(list);
      setError(null);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  const validateFileClientSide = (file: File): string | null => {
    const dotIndex = file.name.lastIndexOf(".");
    const ext = dotIndex >= 0 ? file.name.slice(dotIndex).toLowerCase() : "";
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      return `Unsupported file type '${ext || "unknown"}'. Please upload PDF, DOCX, or TXT files.`;
    }
    if (file.size === 0) {
      return `'${file.name}' is empty (0 bytes).`;
    }
    if (file.size > maxFileSizeMb * 1024 * 1024) {
      return `'${file.name}' exceeds the ${maxFileSizeMb} MB size limit.`;
    }
    return null;
  };

  const uploadFiles = useCallback(
    async (files: FileList | File[]) => {
      const fileArray = Array.from(files);
      if (fileArray.length === 0) return;

      for (const file of fileArray) {
        const itemId = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
        const validationError = validateFileClientSide(file);
        if (validationError) {
          setUploadItems((prev) => [
            {
              id: itemId,
              filename: file.name,
              size: file.size,
              status: "error",
              progress: 0,
              message: validationError,
            },
            ...prev.slice(0, 5),
          ]);
          continue;
        }

        setUploadItems((prev) => [
          {
            id: itemId,
            filename: file.name,
            size: file.size,
            status: "uploading",
            progress: 10,
            message: "Uploading file...",
          },
          ...prev.slice(0, 5),
        ]);

        try {
          const response = await apiUploadDocument(file, (pct) => {
            setUploadItems((prev) =>
              prev.map((item) =>
                item.id === itemId
                  ? {
                      ...item,
                      progress: pct,
                      status: pct >= 90 ? "processing" : "uploading",
                      message:
                        pct >= 90
                          ? "Extracting text & indexing embeddings..."
                          : `Uploading (${pct}%)...`,
                    }
                  : item
              )
            );
          });

          setUploadItems((prev) =>
            prev.map((item) =>
              item.id === itemId
                ? {
                    ...item,
                    filename: response.document.filename,
                    status: "success",
                    progress: 100,
                    message: response.message,
                  }
                : item
            )
          );
          await loadDocuments();
        } catch (err) {
          const message = extractApiErrorMessage(err);
          setUploadItems((prev) =>
            prev.map((item) =>
              item.id === itemId
                ? {
                    ...item,
                    status: "error",
                    progress: 0,
                    message,
                  }
                : item
            )
          );
        }
      }
    },
    [loadDocuments, maxFileSizeMb]
  );

  const removeDocument = useCallback(async (documentId: string) => {
    await apiDeleteDocument(documentId);
    setDocuments((prev) => prev.filter((doc) => doc.id !== documentId));
  }, []);

  const dismissUploadItem = useCallback((itemId: string) => {
    setUploadItems((prev) => prev.filter((item) => item.id !== itemId));
  }, []);

  return {
    documents,
    loading,
    error,
    uploadItems,
    loadDocuments,
    uploadFiles,
    removeDocument,
    dismissUploadItem,
  };
}
