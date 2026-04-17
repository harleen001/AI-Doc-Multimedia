import { useState, useRef, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import ReactPlayer from "react-player";
import { api, ChatSession, ChatMessage, FileRecord } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";
import { formatTimestamp } from "@/lib/utils";
import {
  Send, Plus, Trash2, MessageSquare, FileText, Mic, Video, ChevronRight, X, Loader2
} from "lucide-react";

function fileIcon(type: string) {
  if (type === "pdf") return <FileText className="h-4 w-4 text-red-500" />;
  if (type === "mp3") return <Mic className="h-4 w-4 text-purple-500" />;
  return <Video className="h-4 w-4 text-blue-500" />;
}

function NewSessionModal({
  files,
  onClose,
  onCreate,
}: {
  files: FileRecord[];
  onClose: () => void;
  onCreate: (title: string, fileIds: string[]) => void;
}) {
  const [title, setTitle] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const readyFiles = files.filter((f) => f.status === "ready");

  function toggle(id: string) {
    const s = new Set(selected);
    if (s.has(id)) s.delete(id);
    else s.add(id);
    setSelected(s);
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl max-w-lg w-full shadow-2xl">
        <div className="flex justify-between items-center p-4 border-b">
          <h2 className="font-semibold">New Chat Session</h2>
          <Button variant="ghost" size="sm" onClick={onClose}><X className="h-4 w-4" /></Button>
        </div>
        <div className="p-5 space-y-4">
          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">Session Title</label>
            <Input
              placeholder="e.g. Research Review"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700 block mb-2">Select Files (at least 1)</label>
            {readyFiles.length === 0 ? (
              <p className="text-sm text-gray-400">No processed files available. Upload and wait for processing.</p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {readyFiles.map((f) => (
                  <label key={f.id} className={`flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${selected.has(f.id) ? "border-indigo-500 bg-indigo-50" : "border-gray-200 hover:bg-gray-50"}`}>
                    <input
                      type="checkbox"
                      checked={selected.has(f.id)}
                      onChange={() => toggle(f.id)}
                      className="accent-indigo-600"
                    />
                    <span className="shrink-0">{fileIcon(f.fileType)}</span>
                    <span className="text-sm font-medium truncate">{f.originalName}</span>
                  </label>
                ))}
              </div>
            )}
          </div>
          <Button
            className="w-full bg-indigo-600 hover:bg-indigo-700"
            disabled={!title.trim() || selected.size === 0}
            onClick={() => onCreate(title.trim(), Array.from(selected))}
          >
            Create Session
          </Button>
        </div>
      </div>
    </div>
  );
}

function TimestampButton({ seconds, onClick }: { seconds: number; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="inline-flex items-center gap-1 text-xs bg-indigo-100 text-indigo-700 hover:bg-indigo-200 px-2 py-0.5 rounded font-mono transition-colors"
    >
      ▶ {formatTimestamp(seconds)}
    </button>
  );
}

function MessageBubble({
  msg,
  files,
  onSeek,
}: {
  msg: ChatMessage;
  files: FileRecord[];
  onSeek: (fileId: string, seconds: number) => void;
}) {
  const isUser = msg.role === "user";
  const sourceFile = files.find((f) => f.id === msg.sourceFileId);

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[80%] rounded-2xl px-4 py-3 ${isUser ? "bg-indigo-600 text-white" : "bg-white border border-gray-200 text-gray-800 shadow-sm"}`}>
        <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
        {msg.timestamp != null && msg.sourceFileId && (
          <div className="mt-2 flex items-center gap-2 flex-wrap">
            {sourceFile && (
              <span className="text-xs opacity-70 flex items-center gap-1">
                {fileIcon(sourceFile.fileType)}
                {sourceFile.originalName}
              </span>
            )}
            <TimestampButton
              seconds={msg.timestamp}
              onClick={() => onSeek(msg.sourceFileId!, msg.timestamp!)}
            />
            {msg.timestampEnd != null && (
              <>
                <span className="text-xs opacity-50">→</span>
                <TimestampButton
                  seconds={msg.timestampEnd}
                  onClick={() => onSeek(msg.sourceFileId!, msg.timestampEnd!)}
                />
              </>
            )}
          </div>
        )}
        {msg.sourceFileName && !msg.timestamp && (
          <p className="mt-1 text-xs opacity-60">Source: {msg.sourceFileName}</p>
        )}
      </div>
    </div>
  );
}

export default function ChatPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [showNewModal, setShowNewModal] = useState(false);
  const [message, setMessage] = useState("");
  const [seekTarget, setSeekTarget] = useState<{ fileId: string; seconds: number } | null>(null);
  const playerRef = useRef<ReactPlayer>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { data: files = [] } = useQuery<FileRecord[]>({
    queryKey: ["files"],
    queryFn: () => api.files.list(),
  });

  const { data: sessions = [], isLoading: sessionsLoading } = useQuery<ChatSession[]>({
    queryKey: ["sessions"],
    queryFn: () => api.chat.sessions(),
  });

  const { data: activeSession, isLoading: sessionLoading } = useQuery({
    queryKey: ["session", activeSessionId],
    queryFn: () => api.chat.get(activeSessionId!),
    enabled: !!activeSessionId,
    refetchInterval: false,
  });

  const createMutation = useMutation({
    mutationFn: ({ title, fileIds }: { title: string; fileIds: string[] }) =>
      api.chat.create({ title, fileIds }),
    onSuccess: (session) => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
      setActiveSessionId(session.id);
      setShowNewModal(false);
    },
    onError: (err: any) => toast({ title: "Error", description: err.message, variant: "destructive" }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.chat.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
      setActiveSessionId(null);
    },
  });

  const sendMutation = useMutation({
    mutationFn: (content: string) => api.chat.sendMessage(activeSessionId!, content),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["session", activeSessionId] });
      queryClient.invalidateQueries({ queryKey: ["stats"] });
    },
    onError: (err: any) => toast({ title: "Error", description: err.message, variant: "destructive" }),
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeSession?.messages]);

  function handleSend() {
    const content = message.trim();
    if (!content || sendMutation.isPending) return;
    setMessage("");
    sendMutation.mutate(content);
  }

  function handleSeek(fileId: string, seconds: number) {
    if (seekTarget?.fileId === fileId && playerRef.current) {
      playerRef.current.seekTo(seconds, "seconds");
    } else {
      setSeekTarget({ fileId, seconds });
    }
  }

  const seekFile = seekTarget ? files.find((f) => f.id === seekTarget.fileId) : null;
  const BASE = import.meta.env.BASE_URL.replace(/\/$/, "");
  const mediaUrl = seekFile
    ? `${BASE}/api/files/${seekTarget!.fileId}/stream`
    : null;

  return (
    <div className="flex h-[calc(100vh-7rem)] gap-4">
      <div className="w-64 flex-shrink-0 flex flex-col gap-3">
        <Button
          className="w-full bg-indigo-600 hover:bg-indigo-700"
          onClick={() => setShowNewModal(true)}
        >
          <Plus className="h-4 w-4 mr-2" /> New Session
        </Button>

        <div className="flex-1 overflow-y-auto space-y-1">
          {sessionsLoading && <p className="text-xs text-gray-400 text-center py-4">Loading...</p>}
          {sessions.length === 0 && !sessionsLoading && (
            <p className="text-xs text-gray-400 text-center py-4">No sessions yet</p>
          )}
          {sessions.map((s) => (
            <button
              key={s.id}
              onClick={() => setActiveSessionId(s.id)}
              className={`w-full text-left px-3 py-2.5 rounded-lg transition-colors group ${s.id === activeSessionId ? "bg-indigo-100 text-indigo-900" : "hover:bg-gray-100 text-gray-700"}`}
            >
              <div className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4 flex-shrink-0 opacity-60" />
                <span className="text-sm font-medium truncate flex-1">{s.title}</span>
                <ChevronRight className="h-3 w-3 opacity-40 group-hover:opacity-70" />
              </div>
              <p className="text-xs text-gray-400 ml-6">{s.messageCount} msgs</p>
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 flex flex-col min-w-0">
        {!activeSessionId ? (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center text-gray-400">
              <MessageSquare className="h-12 w-12 mx-auto mb-3 text-gray-200" />
              <p className="font-medium">Select or create a chat session</p>
              <p className="text-sm">Ask questions about your uploaded files</p>
            </div>
          </div>
        ) : (
          <>
            {activeSession && (
              <div className="flex items-center justify-between mb-3 pb-3 border-b">
                <div>
                  <h2 className="font-semibold text-gray-900">{activeSession.title}</h2>
                  <div className="flex gap-1 mt-1 flex-wrap">
                    {activeSession.fileIds.map((fid) => {
                      const f = files.find((x) => x.id === fid);
                      return f ? (
                        <Badge key={fid} variant="secondary" className="text-xs flex items-center gap-1">
                          {fileIcon(f.fileType)} {f.originalName}
                        </Badge>
                      ) : null;
                    })}
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-red-400 hover:text-red-600"
                  onClick={() => deleteMutation.mutate(activeSessionId!)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            )}

            {mediaUrl && (
              <Card className="mb-3 bg-black border-0">
                <CardContent className="p-0">
                  <ReactPlayer
                    ref={playerRef}
                    url={mediaUrl}
                    controls
                    width="100%"
                    height="200px"
                    onReady={() => {
                      if (seekTarget) {
                        playerRef.current?.seekTo(seekTarget.seconds, "seconds");
                      }
                    }}
                  />
                </CardContent>
              </Card>
            )}

            <div className="flex-1 overflow-y-auto space-y-4 py-2 pr-1">
              {sessionLoading && <p className="text-center text-gray-400 text-sm">Loading messages...</p>}
              {activeSession?.messages.length === 0 && (
                <div className="text-center text-gray-400 text-sm py-8">
                  Ask a question about your documents to get started.
                </div>
              )}
              {activeSession?.messages.map((msg) => (
                <MessageBubble key={msg.id} msg={msg} files={files} onSeek={handleSeek} />
              ))}
              {sendMutation.isPending && (
                <div className="flex justify-start">
                  <div className="bg-white border border-gray-200 rounded-2xl px-4 py-3 shadow-sm">
                    <Loader2 className="h-4 w-4 animate-spin text-gray-400" />
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <div className="flex gap-2 mt-3 pt-3 border-t">
              <Input
                placeholder="Ask a question about your files..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
                disabled={sendMutation.isPending}
                className="flex-1"
              />
              <Button
                onClick={handleSend}
                disabled={!message.trim() || sendMutation.isPending}
                className="bg-indigo-600 hover:bg-indigo-700"
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>
          </>
        )}
      </div>

      {showNewModal && (
        <NewSessionModal
          files={files}
          onClose={() => setShowNewModal(false)}
          onCreate={(title, fileIds) => createMutation.mutate({ title, fileIds })}
        />
      )}
    </div>
  );
}
