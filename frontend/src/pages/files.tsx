import { useState, useRef, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, FileRecord } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { useToast } from "@/hooks/use-toast";
import { Upload, FileText, Mic, Video, Trash2, RefreshCw, Eye, X } from "lucide-react";
import { formatDistanceToNow, formatBytes } from "@/lib/utils";

const ALLOWED_TYPES = ["application/pdf", "audio/mpeg", "audio/mp3", "video/mp4"];
const ALLOWED_EXT = [".pdf", ".mp3", ".mp4"];

function fileIcon(type: string) {
  if (type === "pdf") return <FileText className="h-5 w-5 text-red-500" />;
  if (type === "mp3") return <Mic className="h-5 w-5 text-purple-500" />;
  return <Video className="h-5 w-5 text-blue-500" />;
}

function statusColor(status: string) {
  if (status === "ready") return "bg-green-100 text-green-700";
  if (status === "processing") return "bg-yellow-100 text-yellow-700";
  return "bg-red-100 text-red-700";
}

function SummaryModal({ fileId, onClose }: { fileId: string; onClose: () => void }) {
  const { data, isLoading } = useQuery({
    queryKey: ["summary", fileId],
    queryFn: () => api.files.summary(fileId),
  });
  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl max-w-2xl w-full shadow-2xl">
        <div className="flex justify-between items-center p-4 border-b">
          <h2 className="font-semibold text-gray-900">File Summary</h2>
          <Button variant="ghost" size="sm" onClick={onClose}><X className="h-4 w-4" /></Button>
        </div>
        <div className="p-5 max-h-96 overflow-y-auto">
          {isLoading ? (
            <p className="text-gray-400 text-center py-8">Generating summary...</p>
          ) : data?.summary ? (
            <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">{data.summary}</p>
          ) : (
            <p className="text-gray-400 text-center py-8">No summary available.</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default function FilesPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [summaryFileId, setSummaryFileId] = useState<string | null>(null);

  const { data: files = [], isLoading } = useQuery<FileRecord[]>({
    queryKey: ["files"],
    queryFn: () => api.files.list(),
    refetchInterval: (q) => {
      const data = q.state.data as FileRecord[] | undefined;
      if (data?.some((f) => f.status === "processing")) return 3000;
      return false;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => api.files.upload(file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["files"] });
      toast({ title: "File uploaded", description: "Processing will begin shortly." });
    },
    onError: (err: any) => {
      toast({ title: "Upload failed", description: err.message, variant: "destructive" });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.files.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["files"] });
      queryClient.invalidateQueries({ queryKey: ["stats"] });
      toast({ title: "File deleted" });
    },
    onError: (err: any) => {
      toast({ title: "Delete failed", description: err.message, variant: "destructive" });
    },
  });

  function handleFiles(fileList: FileList | null) {
    if (!fileList) return;
    Array.from(fileList).forEach((file) => {
      const ext = "." + file.name.split(".").pop()?.toLowerCase();
      if (!ALLOWED_EXT.includes(ext) && !ALLOWED_TYPES.includes(file.type)) {
        toast({ title: "Unsupported file", description: `${file.name} is not a supported format (PDF, MP3, MP4).`, variant: "destructive" });
        return;
      }
      uploadMutation.mutate(file);
    });
  }

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  }, []);

  const processingFiles = files.filter((f) => f.status === "processing");
  const readyFiles = files.filter((f) => f.status === "ready");
  const failedFiles = files.filter((f) => f.status === "failed");

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Files</h1>
          <p className="text-gray-500">Upload PDFs, audio, and video files for Q&A</p>
        </div>
        <Button onClick={() => inputRef.current?.click()} className="bg-indigo-600 hover:bg-indigo-700">
          <Upload className="h-4 w-4 mr-2" /> Upload Files
        </Button>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.mp3,.mp4"
          multiple
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>

      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors cursor-pointer ${dragging ? "border-indigo-500 bg-indigo-50" : "border-gray-300 hover:border-indigo-400 hover:bg-gray-50"}`}
        onClick={() => inputRef.current?.click()}
      >
        <Upload className="h-10 w-10 mx-auto mb-3 text-gray-400" />
        <p className="font-medium text-gray-700">Drag and drop files here</p>
        <p className="text-sm text-gray-500 mt-1">Supports PDF, MP3, MP4 (max 100MB)</p>
      </div>

      {uploadMutation.isPending && (
        <Card className="border-indigo-200 bg-indigo-50">
          <CardContent className="py-3 flex items-center gap-3">
            <RefreshCw className="h-4 w-4 animate-spin text-indigo-600" />
            <span className="text-sm text-indigo-700">Uploading...</span>
          </CardContent>
        </Card>
      )}

      {isLoading && (
        <div className="text-center text-gray-400 py-8">Loading files...</div>
      )}

      {files.length === 0 && !isLoading && (
        <Card className="border-dashed">
          <CardContent className="py-12 text-center text-gray-400">
            <FileText className="h-12 w-12 mx-auto mb-3 text-gray-200" />
            <p>No files yet. Upload one to get started!</p>
          </CardContent>
        </Card>
      )}

      {files.length > 0 && (
        <div className="space-y-3">
          {[...processingFiles, ...readyFiles, ...failedFiles].map((file) => (
            <Card key={file.id} className="hover:shadow-sm transition-shadow">
              <CardContent className="py-4">
                <div className="flex items-start gap-4">
                  <div className="mt-1">{fileIcon(file.fileType)}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <p className="font-medium text-gray-900 truncate">{file.originalName}</p>
                      <Badge className={`text-xs ${statusColor(file.status)}`}>{file.status}</Badge>
                    </div>
                    <div className="text-xs text-gray-500 mt-1 flex gap-3 flex-wrap">
                      <span>{formatBytes(file.fileSize)}</span>
                      {file.pageCount && <span>{file.pageCount} pages</span>}
                      {file.duration && <span>{Math.round(file.duration)}s</span>}
                      <span>{formatDistanceToNow(new Date(file.uploadedAt))} ago</span>
                    </div>
                    {file.status === "processing" && (
                      <Progress className="mt-2 h-1" value={50} />
                    )}
                  </div>
                  <div className="flex gap-2 shrink-0">
                    {file.status === "ready" && (
                      <Button
                        variant="ghost"
                        size="sm"
                        title="View summary"
                        onClick={() => setSummaryFileId(file.id)}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                    )}
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-red-400 hover:text-red-600"
                      onClick={() => deleteMutation.mutate(file.id)}
                      disabled={deleteMutation.isPending}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {summaryFileId && (
        <SummaryModal fileId={summaryFileId} onClose={() => setSummaryFileId(null)} />
      )}
    </div>
  );
}
