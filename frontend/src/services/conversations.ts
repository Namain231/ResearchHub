import { api } from "./api";
import type { Conversation, ConversationDetail, ConversationListResponse } from "../types/api";

export async function fetchConversations(): Promise<ConversationListResponse> {
  const response = await api.get<ConversationListResponse>("/api/conversations/", {
    params: { page_size: 50 },
  });
  return response.data;
}

export async function fetchConversation(id: string): Promise<ConversationDetail> {
  const response = await api.get<ConversationDetail>(`/api/conversations/${id}/`);
  return response.data;
}

export async function createConversation(title?: string): Promise<Conversation> {
  const response = await api.post<Conversation>("/api/conversations/", title ? { title } : {});
  return response.data;
}

export async function renameConversation(id: string, title: string): Promise<Conversation> {
  const response = await api.patch<Conversation>(`/api/conversations/${id}/`, { title });
  return response.data;
}

export async function deleteConversation(id: string): Promise<void> {
  await api.delete(`/api/conversations/${id}/`);
}
