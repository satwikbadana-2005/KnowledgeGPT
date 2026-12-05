import {
  BookOpenCheck,
  MessageSquare,
  Plus,
  Settings,
  Trash2,
  X,
} from "lucide-react";
import type {
  ChatSessionSummary,
  DocumentRecord,
  UploadProgressItem,
} from "../types";
import { DocumentList } from "./DocumentList";
import { DocumentUpload } from "./DocumentUpload";

interface SidebarProps {
  isOpen: boolean;
  onCloseMobile: () => void;
  documents: DocumentRecord[];
  documentsLoading: boolean;
  uploadItems: UploadProgressItem[];
  maxFileSizeMb: number;
  selectedDocIds: string[];
  onToggleSelectDoc: (docId: string) => void;
  onUploadFiles: (files: FileList | File[]) => Promise<void>;
  onDismissUploadItem: (id: string) => void;
  onPreviewDoc: (docId: string) => void;
  onDeleteDoc: (docId: string) => Promise<void>;
  chats: ChatSessionSummary[];
  activeChatId: string | null;
  onNewChat: () => void;
  onSelectChat: (chatId: string) => void;
  onDeleteChat: (chatId: string) => Promise<void>;
  onClearChats: () => Promise<void>;
  onOpenSettings: () => void;
}

export function Sidebar({
  isOpen,
  onCloseMobile,
  documents,
  documentsLoading,
  uploadItems,
  maxFileSizeMb,
  selectedDocIds,
  onToggleSelectDoc,
  onUploadFiles,
  onDismissUploadItem,
  onPreviewDoc,
  onDeleteDoc,
  chats,
  activeChatId,
  onNewChat,
  onSelectChat,
  onDeleteChat,
  onClearChats,
  onOpenSettings,
}: SidebarProps) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-80 flex-col border-r border-slate-200 bg-slate-50 transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Header / Brand */}
        <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-900 text-white shadow-xs">
              <BookOpenCheck className="h-4.5 w-4.5" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight text-slate-900">
                KnowledgeGPT
              </h1>
              <p className="text-[11px] text-slate-500">
                Document AI Assistant
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4.5 w-4.5" />
          </button>
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <button
            type="button"
            onClick={() => {
              onNewChat();
              onCloseMobile();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-3.5 py-2.5 text-xs font-semibold text-white shadow-xs transition-colors hover:bg-slate-800"
          >
            <Plus className="h-4 w-4" />
            <span>New Chat</span>
          </button>
        </div>

        {/* Scrollable Sections: Upload, Documents, Chat History */}
        <div className="flex-1 overflow-y-auto px-3 pb-3 space-y-5">
          {/* Upload Documents Section */}
          <section>
            <div className="mb-2 flex items-center justify-between px-1">
              <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Upload Documents
              </h2>
            </div>
            <DocumentUpload
              uploadItems={uploadItems}
              onUploadFiles={onUploadFiles}
              onDismissItem={onDismissUploadItem}
              maxFileSizeMb={maxFileSizeMb}
            />
          </section>

          {/* Uploaded Documents List */}
          <section>
            <div className="mb-1.5 flex items-center justify-between px-1">
              <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Uploaded Documents
              </h2>
              <span className="rounded-full bg-slate-200/80 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                {documents.length}
              </span>
            </div>
            <DocumentList
              documents={documents}
              loading={documentsLoading}
              selectedDocIds={selectedDocIds}
              onToggleSelectDoc={onToggleSelectDoc}
              onPreviewDoc={onPreviewDoc}
              onDeleteDoc={onDeleteDoc}
            />
          </section>

          {/* Chat History Section */}
          <section>
            <div className="mb-1.5 flex items-center justify-between px-1">
              <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Chat History
              </h2>
              {chats.length > 0 && (
                <button
                  type="button"
                  onClick={() => void onClearChats()}
                  className="text-[11px] font-medium text-slate-400 hover:text-red-600 transition-colors"
                >
                  Clear all
                </button>
              )}
            </div>

            {chats.length === 0 ? (
              <p className="px-2 py-2 text-xs text-slate-400">
                Your conversations will appear here.
              </p>
            ) : (
              <ul className="space-y-1">
                {chats.map((chat) => {
                  const isActive = chat.id === activeChatId;
                  return (
                    <li
                      key={chat.id}
                      className={`group flex items-center justify-between gap-2 rounded-lg px-2.5 py-2 transition-colors ${
                        isActive
                          ? "bg-white text-slate-900 shadow-2xs border border-slate-200"
                          : "text-slate-600 hover:bg-white hover:text-slate-900 border border-transparent"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          onSelectChat(chat.id);
                          onCloseMobile();
                        }}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <MessageSquare className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        <span className="truncate text-xs font-medium">
                          {chat.title}
                        </span>
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          void onDeleteChat(chat.id);
                        }}
                        className="rounded p-1 text-slate-400 opacity-80 hover:bg-red-50 hover:text-red-600 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity"
                        title="Delete chat"
                        aria-label={`Delete chat ${chat.title}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </div>

        {/* Settings Footer */}
        <div className="border-t border-slate-200 bg-white p-3">
          <button
            type="button"
            onClick={onOpenSettings}
            className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100 hover:text-slate-900"
          >
            <span className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-slate-500" />
              <span>Settings</span>
            </span>
            <span className="text-[11px] text-slate-400">RAG & Model</span>
          </button>
        </div>
      </aside>
    </>
  );
}
