import { useCallback, useEffect, useState } from "react";
import { ChatInput } from "./components/ChatInput";
import { ChatWindow } from "./components/ChatWindow";
import { DocumentPreviewModal } from "./components/DocumentPreviewModal";
import { SettingsModal } from "./components/SettingsModal";
import { Sidebar } from "./components/Sidebar";
import { useChats } from "./hooks/useChats";
import { useDocuments } from "./hooks/useDocuments";
import {
  extractApiErrorMessage,
  fetchHealth,
  fetchSettings,
  previewDocument,
  updateSettings,
} from "./services/api";
import type {
  DocumentPreviewResponse,
  HealthStatus,
  RuntimeSettings,
  RuntimeSettingsUpdate,
  SourceReference,
} from "./types";

export function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [settings, setSettings] = useState<RuntimeSettings | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);

  // Document preview modal state
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [previewData, setPreviewData] =
    useState<DocumentPreviewResponse | null>(null);
  const [highlightChunkId, setHighlightChunkId] = useState<string | null>(null);

  const loadHealthAndSettings = useCallback(async () => {
    try {
      const [h, s] = await Promise.all([fetchHealth(), fetchSettings()]);
      setHealth(h);
      setSettings(s);
    } catch {
      // Backend might still be starting; errors are surfaced cleanly on actions
    }
  }, []);

  useEffect(() => {
    void loadHealthAndSettings();
  }, [loadHealthAndSettings]);

  const {
    documents,
    loading: documentsLoading,
    uploadItems,
    uploadFiles,
    removeDocument,
    dismissUploadItem,
  } = useDocuments(settings?.max_file_size_mb ?? 25);

  const {
    chats,
    activeChatId,
    messages,
    loadingMessages,
    sending,
    error: chatError,
    setError: setChatError,
    selectChat,
    startNewChat,
    askQuestion,
    removeChat,
    clearChats,
  } = useChats();

  // Keep selectedDocIds synchronized if a selected document is deleted
  useEffect(() => {
    const validIds = new Set(documents.map((d) => d.id));
    setSelectedDocIds((prev) => prev.filter((id) => validIds.has(id)));
  }, [documents]);

  const handleToggleSelectDoc = useCallback((docId: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId)
        ? prev.filter((id) => id !== docId)
        : [...prev, docId]
    );
  }, []);

  const handleOpenPreview = useCallback(
    async (documentId: string, chunkId: string | null = null) => {
      setPreviewOpen(true);
      setPreviewLoading(true);
      setPreviewError(null);
      setHighlightChunkId(chunkId);
      try {
        const data = await previewDocument(documentId);
        setPreviewData(data);
      } catch (err) {
        setPreviewError(extractApiErrorMessage(err));
        setPreviewData(null);
      } finally {
        setPreviewLoading(false);
      }
    },
    []
  );

  const handleInspectSource = useCallback(
    (source: SourceReference) => {
      void handleOpenPreview(source.document_id, source.chunk_id);
    },
    [handleOpenPreview]
  );

  const handleUploadFiles = useCallback(
    async (files: FileList | File[]) => {
      await uploadFiles(files);
      await loadHealthAndSettings();
    },
    [uploadFiles, loadHealthAndSettings]
  );

  const handleDeleteDoc = useCallback(
    async (documentId: string) => {
      await removeDocument(documentId);
      await loadHealthAndSettings();
    },
    [removeDocument, loadHealthAndSettings]
  );

  const handleSaveSettings = useCallback(
    async (updates: RuntimeSettingsUpdate) => {
      const updated = await updateSettings(updates);
      setSettings(updated);
      await loadHealthAndSettings();
    },
    [loadHealthAndSettings]
  );

  const handleSend = useCallback(
    async (question: string) => {
      const scopeIds = selectedDocIds.length > 0 ? selectedDocIds : null;
      await askQuestion(question, scopeIds);
    },
    [askQuestion, selectedDocIds]
  );

  const activeChat = chats.find((c) => c.id === activeChatId);
  const activeChatTitle = activeChat?.title || "New Conversation";

  return (
    <div className="flex h-screen w-full overflow-hidden bg-white text-slate-900">
      <Sidebar
        isOpen={sidebarOpen}
        onCloseMobile={() => setSidebarOpen(false)}
        documents={documents}
        documentsLoading={documentsLoading}
        uploadItems={uploadItems}
        maxFileSizeMb={settings?.max_file_size_mb ?? 25}
        selectedDocIds={selectedDocIds}
        onToggleSelectDoc={handleToggleSelectDoc}
        onUploadFiles={handleUploadFiles}
        onDismissUploadItem={dismissUploadItem}
        onPreviewDoc={(docId) => void handleOpenPreview(docId, null)}
        onDeleteDoc={handleDeleteDoc}
        chats={chats}
        activeChatId={activeChatId}
        onNewChat={startNewChat}
        onSelectChat={(id) => void selectChat(id)}
        onDeleteChat={removeChat}
        onClearChats={clearChats}
        onOpenSettings={() => setSettingsOpen(true)}
      />

      <main className="flex min-w-0 flex-1 flex-col">
        <ChatWindow
          messages={messages}
          loadingMessages={loadingMessages}
          sending={sending}
          error={chatError}
          activeChatTitle={activeChatTitle}
          documents={documents}
          selectedDocIds={selectedDocIds}
          onClearDocFilter={() => setSelectedDocIds([])}
          health={health}
          onOpenSidebar={() => setSidebarOpen(true)}
          onOpenSettings={() => setSettingsOpen(true)}
          onSelectSuggestedQuestion={(q) => void handleSend(q)}
          onInspectSource={handleInspectSource}
          onDismissError={() => setChatError(null)}
        />

        <ChatInput
          disabled={sending}
          onSend={handleSend}
          onUploadFiles={handleUploadFiles}
        />
      </main>

      <DocumentPreviewModal
        isOpen={previewOpen}
        loading={previewLoading}
        error={previewError}
        preview={previewData}
        highlightChunkId={highlightChunkId}
        onClose={() => setPreviewOpen(false)}
      />

      <SettingsModal
        isOpen={settingsOpen}
        settings={settings}
        onClose={() => setSettingsOpen(false)}
        onSave={handleSaveSettings}
      />
    </div>
  );
}

export default App;
