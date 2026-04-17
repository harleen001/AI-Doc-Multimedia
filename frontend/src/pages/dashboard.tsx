import { useQuery } from "@tanstack/react-query";
import { api, Stats } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FileText, MessageSquare, CheckCircle, TrendingUp } from "lucide-react";
import { formatDistanceToNow } from "@/lib/utils";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data: stats } = useQuery<Stats>({
    queryKey: ["stats"],
    queryFn: () => api.stats.get(),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Welcome back, {user?.username}!</h1>
        <p className="text-gray-500">Here's an overview of your Q&A workspace.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Files"
          value={stats?.totalFiles ?? 0}
          icon={<FileText className="h-5 w-5 text-indigo-600" />}
          bg="bg-indigo-50"
        />
        <StatCard
          label="Chat Sessions"
          value={stats?.totalChats ?? 0}
          icon={<MessageSquare className="h-5 w-5 text-purple-600" />}
          bg="bg-purple-50"
        />
        <StatCard
          label="Messages"
          value={stats?.totalMessages ?? 0}
          icon={<TrendingUp className="h-5 w-5 text-pink-600" />}
          bg="bg-pink-50"
        />
        <StatCard
          label="Ready"
          value={stats?.filesReady ?? 0}
          icon={<CheckCircle className="h-5 w-5 text-green-600" />}
          bg="bg-green-50"
        />
      </div>

      {stats && Object.keys(stats.filesByType).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Files by Type</CardTitle>
          </CardHeader>
          <CardContent className="flex gap-6">
            {Object.entries(stats.filesByType).map(([type, count]) => (
              <div key={type} className="text-center">
                <div className="text-2xl font-bold text-gray-900">{count}</div>
                <div className="text-xs text-gray-500 uppercase font-medium">{type}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {stats && stats.recentActivity && stats.recentActivity.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {stats.recentActivity.slice(0, 8).map((item) => (
                <div key={item.id} className="flex justify-between text-sm">
                  <div>
                    <span className="font-medium capitalize">{item.action.replace(/_/g, " ")}</span>
                    {item.details && <span className="text-gray-500 ml-2">{item.details}</span>}
                  </div>
                  <span className="text-gray-400 text-xs whitespace-nowrap ml-4">
                    {formatDistanceToNow(new Date(item.createdAt), { addSuffix: true })}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {(!stats || !stats.recentActivity || stats.recentActivity.length === 0) && (
        <Card className="border-dashed">
          <CardContent className="py-12 text-center text-gray-500">
            <FileText className="h-12 w-12 mx-auto mb-3 text-gray-300" />
            <p className="font-medium">No activity yet</p>
            <p className="text-sm">Upload a file to get started!</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function StatCard({ label, value, icon, bg }: { label: string; value: number; icon: React.ReactNode; bg: string }) {
  return (
    <Card>
      <CardContent className="pt-5 pb-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wide font-medium">{label}</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
          </div>
          <div className={`p-3 rounded-xl ${bg}`}>{icon}</div>
        </div>
      </CardContent>
    </Card>
  );
}
