'use client';

import { useState } from 'react';
import axios from 'axios';
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts';
import { Sparkles, TrendingUp, Users, FileText, Target, Zap, ChevronRight, Loader2 } from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

type Platform = 'xhs' | 'dy' | 'bilibili' | 'weibo';
type Tab = 'note' | 'account' | 'trends' | 'competitor';

interface DiagnosisResult {
  task_id: string;
  overall_score: number;
  grade: string;
  radar_data: Record<string, number>;
  title_analysis: any;
  content_analysis: any;
  tag_analysis: any;
  engagement_prediction: any;
  issues: string[];
  suggestions: string[];
}

const platformLabels: Record<Platform, string> = {
  xhs: '小红书',
  dy: '抖音',
  bilibili: 'B站',
  weibo: '微博',
};

const gradeColors: Record<string, string> = {
  S: 'bg-yellow-400 text-yellow-900',
  A: 'bg-green-400 text-green-900',
  B: 'bg-blue-400 text-blue-900',
  C: 'bg-orange-400 text-orange-900',
  D: 'bg-red-400 text-red-900',
};

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>('note');
  const [platform, setPlatform] = useState<Platform>('xhs');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [tags, setTags] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<DiagnosisResult | null>(null);
  const [error, setError] = useState('');

  const handleDiagnose = async () => {
    if (!title.trim()) {
      setError('请输入笔记标题');
      return;
    }

    setIsLoading(true);
    setError('');
    setResult(null);

    try {
      const response = await axios.post(`${API_BASE}/diagnose/note`, {
        platform,
        title,
        content,
        tags: tags.split(',').map(t => t.trim()).filter(Boolean),
      });
      setResult(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || '诊断失败，请稍后重试');
    } finally {
      setIsLoading(false);
    }
  };

  const radarData = result?.radar_data ? Object.entries(result.radar_data).map(([subject, score]) => ({
    subject,
    score: Math.round(score),
    fullMark: 100,
  })) : [];

  const tabs = [
    { id: 'note' as Tab, label: '笔记诊断', icon: FileText },
    { id: 'account' as Tab, label: '账号诊断', icon: Users },
    { id: 'trends' as Tab, label: '趋势分析', icon: TrendingUp },
    { id: 'competitor' as Tab, label: '竞品分析', icon: Target },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      <header className="border-b border-slate-700/50 backdrop-blur-sm bg-slate-900/50">
        <div className="max-w-6xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-violet-500 to-fuchsia-500 rounded-xl flex items-center justify-center">
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <span className="text-xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
                ContentLens
              </span>
            </div>
            <div className="text-sm text-slate-400">
              Powered by MiniMax
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">
            内容智能分析平台
          </h1>
          <p className="text-slate-400">
            基于 AI 的多维度内容诊断，让你的创作更有价值
          </p>
        </div>

        <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all whitespace-nowrap ${
                activeTab === tab.id
                  ? 'bg-violet-500 text-white'
                  : 'bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="bg-slate-800/50 backdrop-blur-sm rounded-2xl border border-slate-700/50 p-6">
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Zap className="w-5 h-5 text-violet-400" />
              输入内容
            </h2>

            <div className="mb-4">
              <label className="block text-sm font-medium text-slate-300 mb-2">
                平台
              </label>
              <div className="flex gap-2">
                {Object.entries(platformLabels).map(([key, label]) => (
                  <button
                    key={key}
                    onClick={() => setPlatform(key as Platform)}
                    className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                      platform === key
                        ? 'bg-violet-500 text-white'
                        : 'bg-slate-700 text-slate-400 hover:bg-slate-600'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div className="mb-4">
              <label className="block text-sm font-medium text-slate-300 mb-2">
                笔记标题 <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="输入笔记标题..."
                className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-all"
              />
            </div>

            <div className="mb-4">
              <label className="block text-sm font-medium text-slate-300 mb-2">
                正文内容
              </label>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="输入正文内容（可选）..."
                rows={6}
                className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-all resize-none"
              />
            </div>

            <div className="mb-6">
              <label className="block text-sm font-medium text-slate-300 mb-2">
                标签
              </label>
              <input
                type="text"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="标签1, 标签2, 标签3（用逗号分隔）"
                className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-all"
              />
            </div>

            {error && (
              <div className="mb-4 p-3 bg-red-500/20 border border-red-500/30 rounded-lg text-red-400 text-sm">
                {error}
              </div>
            )}

            <button
              onClick={handleDiagnose}
              disabled={isLoading}
              className="w-full py-3 bg-gradient-to-r from-violet-500 to-fuchsia-500 hover:from-violet-600 hover:to-fuchsia-600 text-white font-semibold rounded-xl transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  AI 诊断中...
                </>
              ) : (
                <>
                  开始诊断
                  <ChevronRight className="w-5 h-5" />
                </>
              )}
            </button>
          </div>

          <div className="bg-slate-800/50 backdrop-blur-sm rounded-2xl border border-slate-700/50 p-6">
            <h2 className="text-lg font-semibold text-white mb-4">
              诊断结果
            </h2>

            {!result && !isLoading && (
              <div className="flex flex-col items-center justify-center h-96 text-slate-500">
                <FileText className="w-16 h-16 mb-4 opacity-50" />
                <p>输入内容后点击诊断查看结果</p>
              </div>
            )}

            {isLoading && (
              <div className="flex flex-col items-center justify-center h-96 text-slate-400">
                <Loader2 className="w-16 h-16 mb-4 animate-spin text-violet-500" />
                <p>AI 正在分析中...</p>
              </div>
            )}

            {result && (
              <div className="space-y-6">
                <div className="flex items-center gap-6">
                  <div className="text-center">
                    <div className={`inline-flex items-center justify-center w-20 h-20 rounded-2xl font-bold text-3xl ${gradeColors[result.grade]}`}>
                      {result.grade}
                    </div>
                    <p className="text-slate-400 text-sm mt-2">等级</p>
                  </div>
                  <div className="flex-1">
                    <div className="text-4xl font-bold text-white mb-1">
                      {result.overall_score}
                      <span className="text-lg text-slate-400">/100</span>
                    </div>
                    <p className="text-slate-400">综合得分</p>
                    <div className="mt-2 h-2 bg-slate-700 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 rounded-full transition-all duration-1000"
                        style={{ width: `${result.overall_score}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="text-sm font-medium text-slate-300 mb-3">雷达图</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart data={radarData}>
                        <PolarGrid stroke="#334155" />
                        <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                        <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} />
                        <Radar
                          name="得分"
                          dataKey="score"
                          stroke="#8b5cf6"
                          fill="#8b5cf6"
                          fillOpacity={0.5}
                        />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {result.issues.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-red-400 mb-2">问题发现</h3>
                    <ul className="space-y-1">
                      {result.issues.map((issue, i) => (
                        <li key={i} className="text-sm text-slate-300 flex items-start gap-2">
                          <span className="text-red-400 mt-1">•</span>
                          {issue}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {result.suggestions.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-green-400 mb-2">优化建议</h3>
                    <ul className="space-y-1">
                      {result.suggestions.map((suggestion, i) => (
                        <li key={i} className="text-sm text-slate-300 flex items-start gap-2">
                          <span className="text-green-400 mt-1">✓</span>
                          {suggestion}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-slate-900/50 rounded-xl p-4">
                    <p className="text-sm text-slate-400 mb-1">预估点赞</p>
                    <p className="text-2xl font-bold text-white">
                      {result.engagement_prediction?.predicted_likes || '-'}
                    </p>
                  </div>
                  <div className="bg-slate-900/50 rounded-xl p-4">
                    <p className="text-sm text-slate-400 mb-1">预估收藏</p>
                    <p className="text-2xl font-bold text-white">
                      {result.engagement_prediction?.predicted_collects || '-'}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
