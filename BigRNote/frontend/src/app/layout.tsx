import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: '巨薯 BigRNote - 内容智能分析平台',
  description: '数据驱动型内容分析平台，支持笔记诊断、账号诊断、趋势追踪',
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
