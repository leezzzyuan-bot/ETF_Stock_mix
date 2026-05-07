import { useState, useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import { Card, CardContent } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { StatusTracker } from './StatusTracker'
import { KLineChart } from './charts/KLineChart'
import { RadarChart } from './charts/RadarChart'
import type { StreamChunk } from '@/types'

interface ResultPanelProps {
  isLoading: boolean
  currentPhase: string
  phaseDescription: string
  content: string[]
  error?: string
}

export function ResultPanel({ isLoading, currentPhase, phaseDescription, content, error }: ResultPanelProps) {
  const [showCharts, setShowCharts] = useState(false)
  const contentRef = useRef<HTMLDivElement>(null)

  // 自动滚动到底部
  useEffect(() => {
    if (contentRef.current) {
      contentRef.current.scrollTop = contentRef.current.scrollHeight
    }
  }, [content])

  // 完成后显示图表
  useEffect(() => {
    if (currentPhase === 'completed') {
      setShowCharts(true)
    }
  }, [currentPhase])

  if (error) {
    return (
      <div className="h-full flex items-center justify-center">
        <Card className="w-full max-w-md">
          <CardContent className="py-8 text-center">
            <div className="text-4xl mb-4">❌</div>
            <h3 className="text-lg font-semibold mb-2">分析失败</h3>
            <p className="text-muted-foreground text-sm">{error}</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto scrollbar-thin">
      {/* 状态追踪器 */}
      <StatusTracker
        currentPhase={currentPhase}
        phaseDescription={phaseDescription}
        isLoading={isLoading}
      />

      {/* 图表区域 */}
      {showCharts && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 my-4">
          <KLineChart />
          <RadarChart />
        </div>
      )}

      {/* 结果内容区 */}
      <Card className="mb-4">
        <CardContent className="p-0">
          {isLoading && !content && (
            <div className="p-6 space-y-4">
              <Skeleton className="h-6 w-48" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-6 w-32 mt-4" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-5/6" />
              <Skeleton className="h-4 w-2/3" />
            </div>
          )}

          {content.length > 0 && (
            <div
              ref={contentRef}
              className="p-6"
            >
              {/* 日志容器 - 深色背景、固定高度、垂直滚动 */}
              <div className="bg-gray-900 rounded-md p-4 overflow-y-auto max-h-64 mb-4">
                {content.map((log, index) => (
                  <div key={index} className="whitespace-pre-wrap mb-2 last:mb-0">
                    {log}
                  </div>
                ))}
              </div>
              {/* 最终结果区域 */}
              <div className="markdown-content">
                <ReactMarkdown>{content[content.length - 1]}</ReactMarkdown>
              </div>
            </div>
          )}

          {!isLoading && !content && (
            <div className="p-12 text-center">
              <div className="text-6xl mb-4">📊</div>
              <h3 className="text-xl font-semibold mb-2">ETF 量化分析报告</h3>
              <p className="text-muted-foreground">
                输入 ETF 代码并点击"一键生成分析报告"按钮开始分析
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
