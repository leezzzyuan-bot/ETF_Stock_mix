import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'ETF 量化分析系统',
  description: '专业级 ETF 投资分析工具',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN" className="dark">
      <body className="min-h-screen bg-background text-foreground">
        {children}
      </body>
    </html>
  )
}
