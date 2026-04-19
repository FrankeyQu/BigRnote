import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'ContentLens - 内容智能分析平台',
  description: '基于 AI 的多维度内容诊断，让你的创作更有价值',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-CN">
      <body className="antialiased">{children}</body>
    </html>
  );
}
