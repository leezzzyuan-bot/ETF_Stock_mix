import { CheckCircle2, Circle, Loader2 } from 'lucide-react'

interface StatusTrackerProps {
  currentPhase: string
  phaseDescription: string
  isLoading: boolean
}

const phases = [
  { id: 'initializing', label: '初始化', description: '正在初始化分析引擎' },
  { id: 'market_data', label: '市场数据', description: '正在拉取 AKShare 数据' },
  { id: 'quantitative', label: '量化分析', description: '正在进行技术指标计算' },
  { id: 'fundamental', label: '基本面分析', description: '正在分析宏观经济数据' },
  { id: 'strategy', label: '策略生成', description: '策略师正在撰写报告' },
  { id: 'completed', label: '完成', description: '分析报告已生成' },
]

export function StatusTracker({ currentPhase, phaseDescription, isLoading }: StatusTrackerProps) {
  const currentIndex = phases.findIndex((p) => p.id === currentPhase)

  return (
    <div className="flex items-center gap-2 py-3 px-4 bg-card/50 rounded-lg">
      {phases.map((phase, index) => {
        const isActive = phase.id === currentPhase
        const isCompleted = index < currentIndex
        const isPending = index > currentIndex

        return (
          <div key={phase.id} className="flex items-center">
            {/* 图标 */}
            <div
              className={`
                flex items-center justify-center w-8 h-8 rounded-full transition-all duration-300
                ${isCompleted ? 'bg-green-500/20 text-green-400' : ''}
                ${isActive ? 'bg-primary text-primary-foreground animate-pulse' : ''}
                ${isPending ? 'bg-muted text-muted-foreground' : ''}
              `}
            >
              {isCompleted && <CheckCircle2 className="w-4 h-4" />}
              {isActive && <Loader2 className="w-4 h-4 animate-spin" />}
              {isPending && <Circle className="w-4 h-4" />}
            </div>

            {/* 标签 */}
            <div className="ml-2 hidden sm:block">
              <p
                className={`text-sm font-medium ${
                  isActive ? 'text-primary' : isCompleted ? 'text-green-400' : 'text-muted-foreground'
                }`}
              >
                {phase.label}
              </p>
              {isActive && (
                <p className="text-xs text-muted-foreground">{phaseDescription}</p>
              )}
            </div>

            {/* 连接线 */}
            {index < phases.length - 1 && (
              <div
                className={`
                  w-8 h-0.5 mx-2 transition-all duration-300
                  ${isCompleted ? 'bg-green-500' : isActive ? 'bg-primary' : 'bg-muted'}
                `}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
