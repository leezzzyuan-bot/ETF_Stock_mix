'use client'

import { useState, useCallback } from 'react'
import { ControlPanel } from '@/components/ControlPanel'
import { ResultPanel } from '@/components/ResultPanel'
import { analyzeETF } from '@/lib/api'
import type { RiskLevel, InvestmentHorizon, StreamChunk } from '@/types'
import { Microscope } from 'lucide-react'

export default function Home() {
  const [isLoading, setIsLoading] = useState(false)
  const [currentPhase, setCurrentPhase] = useState('idle')
  const [phaseDescription, setPhaseDescription] = useState('')
  const [content, setContent] = useState<string[]>([])
  const [error, setError] = useState<string | undefined>()
  const [enhanced, setEnhanced] = useState(false)

  const handleAnalyze = useCallback(
    async (etfCode: string, riskLevel: RiskLevel, horizon: InvestmentHorizon) => {
      setIsLoading(true)
      setContent([])
      setError(undefined)
      setCurrentPhase('initializing')
      setPhaseDescription('正在初始化分析引擎...')

      try {
        for await (const chunk of analyzeETF({
          etf_code: etfCode,
          risk_level: riskLevel,
          investment_horizon: horizon,
          enhanced,
        })) {
          processChunk(chunk)
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : '分析失败')
        setIsLoading(false)
        setCurrentPhase('error')
      }
    },
    [enhanced]
  )

  const processChunk = (chunk: StreamChunk) => {
    // 当接收到 thinking 阶段时，仅更新日志内容，不修改全局进度状态
    if (chunk.phase !== 'thinking') {
      setCurrentPhase(chunk.phase)
      setPhaseDescription(chunk.phase_description)
    }

    if (chunk.content) {
      setContent((prev) => [...prev, chunk.content])
    }

    if (chunk.is_final) {
      setIsLoading(false)
      if (chunk.error) {
        setError(chunk.error)
      }
    }
  }

  return (
    <div className="min-h-screen bg-background flex">
      {/* 左侧控制面板 */}
      <div className="w-full lg:w-[30%] xl:w-[350px] flex-shrink-0 border-r border-border/50">
        <ControlPanel onAnalyze={handleAnalyze} isLoading={isLoading} enhanced={enhanced} setEnhanced={setEnhanced} />
      </div>

      {/* 右侧结果展示 */}
      <div className="flex-1 p-4 lg:p-6 overflow-hidden">
        {/* 分析模式切换 */}
        <div className="flex items-center gap-2 mb-4">
          <span className="text-xs text-muted-foreground">分析模式：</span>
          <button
            onClick={() => setEnhanced(false)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              !enhanced ? 'bg-primary/20 text-primary border border-primary/50' : 'bg-muted/50 text-muted-foreground border border-transparent hover:bg-muted'
            }`}
          >
            ⚡ 标准模式 (4-Agent)
          </button>
          <button
            onClick={() => setEnhanced(true)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1 ${
              enhanced ? 'bg-purple-500/20 text-purple-400 border border-purple-500/50' : 'bg-muted/50 text-muted-foreground border border-transparent hover:bg-muted'
            }`}
          >
            <Microscope className="h-3 w-3" />
            🔬 增强模式 (5-Agent)
          </button>
          {enhanced && (
            <span className="text-xs text-purple-400 bg-purple-500/10 px-2 py-1 rounded">
              🔬 增强模式：包含巴菲特基本面检查
            </span>
          )}
        </div>
        <ResultPanel
          isLoading={isLoading}
          currentPhase={currentPhase}
          phaseDescription={phaseDescription}
          content={content}
          error={error}
        />
      </div>
    </div>
  )
}
