'use client';

import { useEffect, useState } from 'react';
import axios from 'axios';
import toast, { Toaster } from 'react-hot-toast';
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
} from 'recharts';
import {
  Sparkles,
  FileText,
  Users,
  TrendingUp,
  Target,
  Download,
  Loader2,
  ChevronRight,
  AlertCircle,
  CheckCircle2,
  Lightbulb,
  BarChart3,
  Clock,
  History,
  UserRound,
  BadgeCheck,
  Hash,
} from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const HISTORY_STORAGE_KEY = 'bigrnote_diagnosis_history';

type Tab = 'note' | 'account' | 'trends';
type Platform = 'xiaohongshu' | 'douyin' | 'bilibili';

interface AccountProfile {
  query?: string;
  resolved_user_id?: string;
  nickname?: string;
  red_id?: string;
  bio?: string;
  avatar?: string;
  verified?: boolean;
  follower_count?: number;
  notes_count?: number;
}

interface ApiFeatures {
  account_profile?: AccountProfile;
  recent_notes?: Array<Record<string, any>>;
  content_tags?: string[];
  similar_creators?: Array<Record<string, any>>;
  metrics_summary?: Record<string, any>;
}

interface DiagnosisResult {
  request_id: string;
  diagnosis_type: string;
  final_score: number;
  score_grade: string;
  confidence: number;
  api_features?: ApiFeatures | Record<string, any> | null;
  title_analysis?: Record<string, any> | null;
  content_analysis?: Record<string, any> | null;
  tag_analysis?: Record<string, any> | null;
  cover_analysis?: Record<string, any> | null;
  account_analysis?: Record<string, any> | null;
  model_a_score: number;
  model_b_score: number;
  radar_data: Record<string, number>;
  issues: string[];
  suggestions: string[];
  optimization?: Record<string, any> | null;
  processing_time_ms: number;
}

interface HistoryEntry {
  id: string;
  diagnosisType: string;
  query: string;
  score: number;
  grade: string;
  createdAt: string;
  result: DiagnosisResult;
}

const tabs = [
  { id: 'note' as Tab, label: '笔记诊断', icon: FileText },
  { id: 'account' as Tab, label: '账号诊断', icon: Users },
  { id: 'trends' as Tab, label: '趋势分析', icon: TrendingUp },
];

const platformLabels: Record<Platform, string> = {
  xiaohongshu: '小红书',
  douyin: '抖音',
  bilibili: 'B站',
};

const gradeConfig: Record<string, { bg: string; text: string }> = {
  S: { bg: 'from-yellow-400 to-orange-500', text: 'text-yellow-950' },
  A: { bg: 'from-green-400 to-emerald-500', text: 'text-green-950' },
  B: { bg: 'from-blue-400 to-indigo-500', text: 'text-blue-950' },
  C: { bg: 'from-orange-400 to-red-400', text: 'text-orange-950' },
  D: { bg: 'from-rose-500 to-red-600', text: 'text-white' },
};

function formatNumber(value: number | undefined) {
  if (typeof value !== 'number' || Number.isNaN(value)) return '--';
  return new Intl.NumberFormat('zh-CN').format(value);
}

function buildHistoryEntry(result: DiagnosisResult, query: string): HistoryEntry {
  return {
    id: result.request_id,
    diagnosisType: result.diagnosis_type,
    query,
    score: result.final_score,
    grade: result.score_grade,
    createdAt: new Date().toISOString(),
    result,
  };
}

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>('note');
  const [platform, setPlatform] = useState<Platform>('xiaohongshu');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<DiagnosisResult | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [coverUrl, setCoverUrl] = useState('');
  const [tags, setTags] = useState('');
  const [accountId, setAccountId] = useState('');

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(HISTORY_STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw) as HistoryEntry[];
      if (Array.isArray(parsed)) {
        setHistory(parsed);
      }
    } catch {
      window.localStorage.removeItem(HISTORY_STORAGE_KEY);
    }
  }, []);

  useEffect(() => {
    window.localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(history));
  }, [history]);

  const accountProfile = (result?.api_features as ApiFeatures | undefined)?.account_profile;
  const recentNotes = ((result?.api_features as ApiFeatures | undefined)?.recent_notes || []).slice(0, 4);
  const contentTags = (result?.api_features as ApiFeatures | undefined)?.content_tags || [];
  const similarCreators = ((result?.api_features as ApiFeatures | undefined)?.similar_creators || []).slice(0, 4);
  const metricsSummary = (result?.api_features as ApiFeatures | undefined)?.metrics_summary || {};

  const radarData = result?.radar_data
    ? Object.entries(result.radar_data).map(([subject, value]) => ({
        subject:
          subject === 'overall'
            ? '综合'
            : subject === 'title'
              ? '标题'
              : subject === 'content'
                ? '内容'
                : subject === 'tags'
                  ? '标签'
                  : subject === 'cover'
                    ? '封面'
                    : subject === 'account'
                      ? '账号'
                      : subject === 'growth'
                        ? '成长'
                        : subject === 'engagement'
                          ? '互动'
                          : subject,
        score: Math.round(Number(value || 0)),
        fullMark: 100,
      }))
    : [];

  const persistResult = (diagnosisResult: DiagnosisResult, query: string) => {
    const entry = buildHistoryEntry(diagnosisResult, query);
    setHistory((current) => [entry, ...current.filter((item) => item.id !== entry.id)].slice(0, 12));
  };

  const handleDiagnose = async () => {
    if (activeTab === 'note') {
      if (!title.trim()) {
        toast.error('请输入笔记标题');
        return;
      }

      setIsLoading(true);
      try {
        const response = await axios.post(`${API_BASE}/diagnose/note`, {
          platform,
          title,
          content,
          cover_url: coverUrl || undefined,
          tags: tags.split(',').map((tag) => tag.trim()).filter(Boolean),
        });
        setResult(response.data);
        persistResult(response.data, title.trim());
        toast.success('笔记诊断完成');
      } catch (error: any) {
        toast.error(error.response?.data?.detail || '诊断失败');
      } finally {
        setIsLoading(false);
      }
      return;
    }

    if (activeTab === 'account') {
      if (!accountId.trim()) {
        toast.error('请输入账号 ID');
        return;
      }

      setIsLoading(true);
      try {
        const response = await axios.post(`${API_BASE}/diagnose/account`, {
          platform,
          user_id: accountId.trim(),
        });
        setResult(response.data);
        persistResult(response.data, accountId.trim());
        toast.success('账号诊断完成');
      } catch (error: any) {
        toast.error(error.response?.data?.detail || '诊断失败');
      } finally {
        setIsLoading(false);
      }
    }
  };

  const handleExport = () => {
    if (!result) return;

    const report = {
      type: result.diagnosis_type,
      score: result.final_score,
      grade: result.score_grade,
      confidence: result.confidence,
      api_features: result.api_features,
      issues: result.issues,
      suggestions: result.suggestions,
      created_at: new Date().toISOString(),
      processing_time_ms: result.processing_time_ms,
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `bigrnote_${result.request_id}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
    toast.success('报告已导出');
  };

  const loadHistory = (entry: HistoryEntry) => {
    setActiveTab(entry.diagnosisType === 'account' ? 'account' : 'note');
    setResult(entry.result);
    if (entry.diagnosisType === 'account') {
      setAccountId(entry.query);
    } else {
      setTitle(entry.query);
    }
  };

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(139,92,246,0.18),_transparent_35%),linear-gradient(135deg,_#020617,_#111827_45%,_#0f172a)]">
      <Toaster position="top-right" />

      <header className="sticky top-0 z-50 border-b border-slate-700/60 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-fuchsia-500 shadow-lg shadow-violet-500/20">
              <Sparkles className="h-6 w-6 text-white" />
            </div>
            <div>
              <div className="bg-gradient-to-r from-violet-300 to-fuchsia-300 bg-clip-text text-xl font-bold text-transparent">
                巨薯 BigRNote
              </div>
              <p className="text-xs text-slate-500">先看账号信息，再做结构化诊断</p>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        <div className="mb-8">
          <h1 className="mb-2 text-3xl font-bold text-white">内容智能诊断工作台</h1>
          <p className="text-slate-400">
            账号诊断会先展示账号资料与最近内容，再给出诊断结论和优化建议。
          </p>
        </div>

        <div className="mb-6 flex flex-wrap gap-2">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setResult(null);
              }}
              className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                activeTab === tab.id
                  ? 'bg-violet-500 text-white'
                  : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          ))}
        </div>

        <div className="grid gap-6 xl:grid-cols-[360px_minmax(0,1fr)_320px]">
          <section className="rounded-3xl border border-slate-700/60 bg-slate-900/70 p-6 shadow-2xl shadow-slate-950/30">
            <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold text-white">
              <Target className="h-5 w-5 text-violet-400" />
              {activeTab === 'note' ? '输入笔记信息' : activeTab === 'account' ? '输入账号信息' : '趋势分析'}
            </h2>

            <div className="mb-5">
              <label className="mb-2 block text-sm font-medium text-slate-300">平台</label>
              <div className="flex gap-2">
                {Object.entries(platformLabels).map(([key, label]) => (
                  <button
                    key={key}
                    onClick={() => setPlatform(key as Platform)}
                    className={`rounded-lg px-3 py-2 text-sm transition ${
                      platform === key
                        ? 'bg-violet-500 text-white'
                        : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            {activeTab === 'note' && (
              <div className="space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-300">笔记标题</label>
                  <input
                    type="text"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    placeholder="输入要诊断的标题"
                    className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-violet-500"
                  />
                </div>
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-300">正文内容</label>
                  <textarea
                    value={content}
                    onChange={(event) => setContent(event.target.value)}
                    rows={5}
                    placeholder="输入正文内容，可为空"
                    className="w-full resize-none rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-violet-500"
                  />
                </div>
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-300">封面图片 URL</label>
                  <input
                    type="text"
                    value={coverUrl}
                    onChange={(event) => setCoverUrl(event.target.value)}
                    placeholder="https://example.com/cover.jpg"
                    className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-violet-500"
                  />
                </div>
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-300">标签</label>
                  <input
                    type="text"
                    value={tags}
                    onChange={(event) => setTags(event.target.value)}
                    placeholder="标签1, 标签2, 标签3"
                    className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-violet-500"
                  />
                </div>
              </div>
            )}

            {activeTab === 'account' && (
              <div className="space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-300">账号 ID / 小红书号</label>
                  <input
                    type="text"
                    value={accountId}
                    onChange={(event) => setAccountId(event.target.value)}
                    placeholder="例如 dawen103"
                    className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-violet-500"
                  />
                </div>
                <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4 text-sm text-slate-400">
                  系统会先解析账号资料，再根据最近内容和指标给出诊断结果。
                </div>
              </div>
            )}

            {activeTab === 'trends' && (
              <div className="rounded-2xl border border-dashed border-slate-700 bg-slate-950/40 p-5 text-sm text-slate-400">
                趋势分析模块还在整理中，当前先优先把账号与笔记诊断链路做稳。
              </div>
            )}

            <button
              onClick={handleDiagnose}
              disabled={isLoading || activeTab === 'trends'}
              className="mt-6 flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-violet-500 to-fuchsia-500 px-4 py-3 font-semibold text-white transition hover:from-violet-600 hover:to-fuchsia-600 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isLoading ? (
                <>
                  <Loader2 className="h-5 w-5 animate-spin" />
                  诊断中...
                </>
              ) : (
                <>
                  <Sparkles className="h-5 w-5" />
                  开始诊断
                  <ChevronRight className="h-5 w-5" />
                </>
              )}
            </button>
          </section>

          <section className="rounded-3xl border border-slate-700/60 bg-slate-900/70 p-6 shadow-2xl shadow-slate-950/30">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-lg font-semibold text-white">
                <BarChart3 className="h-5 w-5 text-violet-400" />
                诊断结果
              </h2>
              {result && (
                <button
                  onClick={handleExport}
                  className="flex items-center gap-2 rounded-xl bg-slate-800 px-3 py-2 text-sm text-slate-300 transition hover:bg-slate-700"
                >
                  <Download className="h-4 w-4" />
                  导出报告
                </button>
              )}
            </div>

            {!result && !isLoading && (
              <div className="flex h-[520px] flex-col items-center justify-center rounded-3xl border border-dashed border-slate-700 text-slate-500">
                <Target className="mb-4 h-16 w-16 opacity-50" />
                <p>输入内容后开始诊断</p>
              </div>
            )}

            {isLoading && (
              <div className="flex h-[520px] flex-col items-center justify-center rounded-3xl border border-dashed border-slate-700 text-slate-400">
                <Loader2 className="mb-4 h-16 w-16 animate-spin text-violet-500" />
                <p>正在获取资料并生成诊断...</p>
              </div>
            )}

            {result && (
              <div className="space-y-6">
                {result.diagnosis_type === 'account' && accountProfile && (
                  <div className="rounded-3xl border border-violet-500/20 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 p-5">
                    <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                      <div className="flex items-start gap-4">
                        <div className="h-16 w-16 overflow-hidden rounded-2xl bg-slate-800">
                          {accountProfile.avatar ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img src={accountProfile.avatar} alt={accountProfile.nickname || 'avatar'} className="h-full w-full object-cover" />
                          ) : (
                            <div className="flex h-full w-full items-center justify-center">
                              <UserRound className="h-7 w-7 text-slate-400" />
                            </div>
                          )}
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="text-xl font-semibold text-white">
                              {accountProfile.nickname || accountProfile.query || '账号信息'}
                            </h3>
                            {accountProfile.verified && <BadgeCheck className="h-5 w-5 text-sky-400" />}
                          </div>
                          <div className="mt-1 flex flex-wrap items-center gap-3 text-sm text-slate-300">
                            <span className="flex items-center gap-1">
                              <Hash className="h-4 w-4 text-slate-500" />
                              {accountProfile.red_id || accountProfile.query}
                            </span>
                            <span>解析ID: {accountProfile.resolved_user_id || '--'}</span>
                          </div>
                          {accountProfile.bio && (
                            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">{accountProfile.bio}</p>
                          )}
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-3 md:w-64">
                        <div className="rounded-2xl bg-slate-950/60 p-3">
                          <div className="text-xs text-slate-500">粉丝数</div>
                          <div className="mt-1 text-xl font-semibold text-white">
                            {formatNumber(accountProfile.follower_count)}
                          </div>
                        </div>
                        <div className="rounded-2xl bg-slate-950/60 p-3">
                          <div className="text-xs text-slate-500">笔记数</div>
                          <div className="mt-1 text-xl font-semibold text-white">
                            {formatNumber(accountProfile.notes_count)}
                          </div>
                        </div>
                        <div className="rounded-2xl bg-slate-950/60 p-3">
                          <div className="text-xs text-slate-500">近30天笔记</div>
                          <div className="mt-1 text-xl font-semibold text-white">
                            {formatNumber(Number(metricsSummary.note_number || 0))}
                          </div>
                        </div>
                        <div className="rounded-2xl bg-slate-950/60 p-3">
                          <div className="text-xs text-slate-500">互动率</div>
                          <div className="mt-1 text-xl font-semibold text-white">
                            {metricsSummary.interaction_rate || '--'}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                <div className="flex items-center gap-6">
                  <div className={`flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-to-br ${gradeConfig[result.score_grade]?.bg || 'from-slate-500 to-slate-600'} text-3xl font-bold ${gradeConfig[result.score_grade]?.text || 'text-white'}`}>
                    {result.score_grade}
                  </div>
                  <div className="flex-1">
                    <div className="mb-1 text-4xl font-bold text-white">
                      {result.final_score}
                      <span className="ml-1 text-lg text-slate-400">/100</span>
                    </div>
                    <p className="text-slate-400">综合评分</p>
                    <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-700">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-500"
                        style={{ width: `${result.final_score}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap gap-4 text-sm text-slate-400">
                  <div className="flex items-center gap-2">
                    <Clock className="h-4 w-4" />
                    处理耗时 {result.processing_time_ms} ms
                  </div>
                  <div>置信度 {(result.confidence * 100).toFixed(0)}%</div>
                </div>

                {radarData.length > 0 && (
                  <div>
                    <h3 className="mb-3 text-sm font-medium text-slate-300">维度雷达图</h3>
                    <div className="h-72 rounded-3xl bg-slate-950/50 p-3">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart data={radarData}>
                          <PolarGrid stroke="#334155" />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} />
                          <Radar dataKey="score" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.5} />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {result.diagnosis_type === 'account' && (
                  <div className="grid gap-4 lg:grid-cols-2">
                    <div className="rounded-3xl border border-slate-800 bg-slate-950/50 p-4">
                      <h3 className="mb-3 text-sm font-medium text-slate-300">最近内容</h3>
                      {recentNotes.length > 0 ? (
                        <div className="space-y-3">
                          {recentNotes.map((note, index) => (
                            <div key={`${note.note_id || note.id || index}`} className="rounded-2xl bg-slate-900/80 p-3">
                              <div className="text-sm font-medium text-white">{note.title || '未命名笔记'}</div>
                              <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-400">
                                <span>点赞 {formatNumber(note.liked_count || note.likes_count || 0)}</span>
                                <span>收藏 {formatNumber(note.collected_count || note.collects_count || 0)}</span>
                                <span>评论 {formatNumber(note.comments_count || 0)}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-sm text-slate-500">暂无最近笔记数据</div>
                      )}
                    </div>

                    <div className="rounded-3xl border border-slate-800 bg-slate-950/50 p-4">
                      <h3 className="mb-3 text-sm font-medium text-slate-300">内容标签与相似账号</h3>
                      <div className="mb-4 flex flex-wrap gap-2">
                        {contentTags.length > 0 ? (
                          contentTags.map((tag) => (
                            <span key={tag} className="rounded-full bg-violet-500/15 px-3 py-1 text-xs text-violet-200">
                              #{tag}
                            </span>
                          ))
                        ) : (
                          <span className="text-sm text-slate-500">暂无内容标签</span>
                        )}
                      </div>
                      {similarCreators.length > 0 ? (
                        <div className="space-y-2">
                          {similarCreators.map((creator, index) => (
                            <div key={`${creator.userId || creator.id || index}`} className="flex items-center justify-between rounded-2xl bg-slate-900/80 px-3 py-2">
                              <div>
                                <div className="text-sm text-white">{creator.name || creator.nickname || creator.red_id || '相似账号'}</div>
                                <div className="text-xs text-slate-500">{creator.redId || creator.userId || creator.id || '--'}</div>
                              </div>
                              <div className="text-xs text-slate-400">
                                粉丝 {formatNumber(creator.fansCount || creator.follower_count || 0)}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-sm text-slate-500">暂无相似账号数据</div>
                      )}
                    </div>
                  </div>
                )}

                {result.issues?.length > 0 && (
                  <div>
                    <h3 className="mb-2 flex items-center gap-2 text-sm font-medium text-red-400">
                      <AlertCircle className="h-4 w-4" />
                      发现问题
                    </h3>
                    <div className="space-y-2">
                      {result.issues.map((issue, index) => (
                        <div key={`${issue}-${index}`} className="rounded-2xl bg-red-500/10 px-4 py-3 text-sm text-slate-200">
                          {issue}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {result.suggestions?.length > 0 && (
                  <div>
                    <h3 className="mb-2 flex items-center gap-2 text-sm font-medium text-green-400">
                      <Lightbulb className="h-4 w-4" />
                      优化建议
                    </h3>
                    <div className="space-y-2">
                      {result.suggestions.map((suggestion, index) => (
                        <div key={`${suggestion}-${index}`} className="flex items-start gap-3 rounded-2xl bg-emerald-500/10 px-4 py-3 text-sm text-slate-200">
                          <CheckCircle2 className="mt-0.5 h-4 w-4 flex-shrink-0 text-green-400" />
                          <span>{suggestion}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="grid gap-4 border-t border-slate-800 pt-4 sm:grid-cols-2">
                  <div className="rounded-2xl bg-slate-950/50 p-4">
                    <p className="text-sm text-slate-400">Model A</p>
                    <p className="mt-1 text-2xl font-semibold text-white">{result.model_a_score}</p>
                  </div>
                  <div className="rounded-2xl bg-slate-950/50 p-4">
                    <p className="text-sm text-slate-400">Model B</p>
                    <p className="mt-1 text-2xl font-semibold text-white">{result.model_b_score}</p>
                  </div>
                </div>
              </div>
            )}
          </section>

          <aside className="rounded-3xl border border-slate-700/60 bg-slate-900/70 p-6 shadow-2xl shadow-slate-950/30">
            <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold text-white">
              <History className="h-5 w-5 text-violet-400" />
              历史诊断结果
            </h2>

            {history.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-700 p-5 text-sm text-slate-500">
                当前还没有历史诊断记录。
              </div>
            ) : (
              <div className="space-y-3">
                {history.map((entry) => (
                  <button
                    key={entry.id}
                    onClick={() => loadHistory(entry)}
                    className="w-full rounded-2xl border border-slate-800 bg-slate-950/60 p-4 text-left transition hover:border-violet-500/40 hover:bg-slate-950"
                  >
                    <div className="mb-2 flex items-center justify-between">
                      <span className="text-sm font-medium text-white">
                        {entry.diagnosisType === 'account' ? '账号诊断' : '笔记诊断'}
                      </span>
                      <span className={`rounded-full px-2 py-1 text-xs ${gradeConfig[entry.grade]?.text || 'text-white'} bg-slate-800`}>
                        {entry.grade}
                      </span>
                    </div>
                    <div className="line-clamp-2 text-sm text-slate-300">{entry.query}</div>
                    <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                      <span>分数 {entry.score}</span>
                      <span>{new Date(entry.createdAt).toLocaleString('zh-CN')}</span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </aside>
        </div>
      </main>
    </div>
  );
}
