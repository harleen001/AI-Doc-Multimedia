const BASE = import.meta.env.BASE_URL.replace(/\/$/, "");
const API_BASE = `${BASE}/api`;

function getToken(): string | null {
  return localStorage.getItem("auth_token");
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface User {
  id: string;
  username: string;
  email: string;
  createdAt: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

export interface FileRecord {
  id: string;
  filename: string;
  originalName: string;
  fileType: "pdf" | "mp3" | "mp4";
  fileSize: number;
  status: "processing" | "ready" | "failed";
  summary?: string;
  duration?: number;
  pageCount?: number;
  uploadedAt: string;
  processedAt?: string;
}

export interface FileStatusResponse {
  id: string;
  status: string;
  progress: number;
  message?: string;
}

export interface ChatMessage {
  id: string;
  sessionId: string;
  role: "user" | "assistant";
  content: string;
  sourceFileId?: string;
  sourceFileName?: string;
  timestamp?: number;
  timestampEnd?: number;
  createdAt: string;
}

export interface ChatSession {
  id: string;
  title: string;
  fileIds: string[];
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatSessionWithMessages extends ChatSession {
  messages: ChatMessage[];
}

export interface Stats {
  totalFiles: number;
  totalChats: number;
  totalMessages: number;
  filesReady: number;
  filesProcessing: number;
  filesByType: Record<string, number>;
  recentActivity?: Array<{
    id: string;
    action: string;
    details: string;
    createdAt: string;
  }>;
}

export const api = {
  auth: {
    register: (data: { username: string; email: string; password: string }) =>
      request<AuthResponse>("/auth/register", { method: "POST", body: JSON.stringify(data) }),
    login: (data: { email: string; password: string }) =>
      request<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify(data) }),
    me: () => request<User>("/auth/me"),
  },
  files: {
    list: () => request<FileRecord[]>("/files"),
    upload: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return request<FileRecord>("/files/upload", { method: "POST", body: fd });
    },
    status: (id: string) => request<FileStatusResponse>(`/files/${id}/status`),
    summary: (id: string) => request<{ fileId: string; summary: string; generatedAt: string }>(`/files/${id}/summary`),
    delete: (id: string) => request<void>(`/files/${id}`, { method: "DELETE" }),
  },
  chat: {
    sessions: () => request<ChatSession[]>("/chat/sessions"),
    create: (data: { title: string; fileIds: string[] }) =>
      request<ChatSession>("/chat/sessions", { method: "POST", body: JSON.stringify(data) }),
    get: (id: string) => request<ChatSessionWithMessages>(`/chat/sessions/${id}`),
    delete: (id: string) => request<void>(`/chat/sessions/${id}`, { method: "DELETE" }),
    sendMessage: (sessionId: string, content: string) =>
      request<ChatMessage>(`/chat/sessions/${sessionId}/messages`, {
        method: "POST",
        body: JSON.stringify({ content }),
      }),
  },
  stats: {
    get: () => request<Stats>("/stats/dashboard"),
  },
};
