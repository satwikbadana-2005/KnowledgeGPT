import { useCallback, useEffect, useState } from "react";
import {
  clearAllChats as apiClearAllChats,
  deleteChat as apiDeleteChat,
  extractApiErrorMessage,
  fetchChatDetail,
  fetchChats,
  sendChatMessage,
} from "../services/api";
import type { ChatMessage, ChatSessionSummary } from "../types";

export function useChats() {
  const [chats, setChats] = useState<ChatSessionSummary[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loadingChats, setLoadingChats] = useState<boolean>(true);
  const [loadingMessages, setLoadingMessages] = useState<boolean>(false);
  const [sending, setSending] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const refreshChats = useCallback(async () => {
    try {
      setLoadingChats(true);
      const list = await fetchChats();
      setChats(list);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoadingChats(false);
    }
  }, []);

  useEffect(() => {
    void refreshChats();
  }, [refreshChats]);

  const selectChat = useCallback(async (chatId: string) => {
    setActiveChatId(chatId);
    setError(null);
    try {
      setLoadingMessages(true);
      const detail = await fetchChatDetail(chatId);
      setMessages(detail.messages);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoadingMessages(false);
    }
  }, []);

  const startNewChat = useCallback(() => {
    setActiveChatId(null);
    setMessages([]);
    setError(null);
  }, []);

  const askQuestion = useCallback(
    async (question: string, selectedDocumentIds: string[] | null) => {
      const trimmed = question.trim();
      if (!trimmed || sending) return;

      setError(null);
      setSending(true);

      const optimisticUserMsg: ChatMessage = {
        id: `temp-${Date.now()}`,
        chat_id: activeChatId || "pending",
        role: "user",
        content: trimmed,
        sources: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUserMsg]);

      try {
        const res = await sendChatMessage({
          question: trimmed,
          chatId: activeChatId,
          documentIds: selectedDocumentIds,
        });
        setActiveChatId(res.chat_id);
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== optimisticUserMsg.id),
          res.user_message,
          res.assistant_message,
        ]);
        await refreshChats();
      } catch (err) {
        const msg = extractApiErrorMessage(err);
        setError(msg);
        setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      } finally {
        setSending(false);
      }
    },
    [activeChatId, refreshChats, sending]
  );

  const removeChat = useCallback(
    async (chatId: string) => {
      await apiDeleteChat(chatId);
      setChats((prev) => prev.filter((c) => c.id !== chatId));
      if (activeChatId === chatId) {
        setActiveChatId(null);
        setMessages([]);
      }
    },
    [activeChatId]
  );

  const clearChats = useCallback(async () => {
    await apiClearAllChats();
    setChats([]);
    setActiveChatId(null);
    setMessages([]);
  }, []);

  return {
    chats,
    activeChatId,
    messages,
    loadingChats,
    loadingMessages,
    sending,
    error,
    setError,
    selectChat,
    startNewChat,
    askQuestion,
    removeChat,
    clearChats,
  };
}
