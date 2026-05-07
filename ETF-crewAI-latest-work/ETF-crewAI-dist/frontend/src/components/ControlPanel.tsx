import { useState } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Label } from '@/components/ui/Label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/Select'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { TrendingUp, Target, Zap, Sun, Package, FileText, Shield, BarChart3, BookOpen, Microscope } from 'lucide-react'
import type { RiskLevel, InvestmentHorizon } from '@/types'

interface ControlPanelProps {
  onAnalyze: (etfCode: string, riskLevel: RiskLevel, horizon: InvestmentHorizon) => void
  isLoading: boolean
  enhanced?: boolean
  setEnhanced?: (v: boolean) => void
}

const NAV_ITEMS = [
  { href: '/', label: 'AI研报生成', icon: <TrendingUp className="h-3.5 w-3.5" /> },
  { href: '/signals', label: '策略信号', icon: <Sun className="h-3.5 w-3.5" /> },
  { href: '/positions', label: '仓位管理', icon: <Package className="h-3.5 w-3.5" /> },
  { href: '/trade', label: '交易执行', icon: <FileText className="h-3.5 w-3.5" /> },
  { href: '/risk', label: '风控熔断', icon: <Shield className="h-3.5 w-3.5" /> },
  { href: '/performance', label: '业绩归因', icon: <BarChart3 className="h-3.5 w-3.5" /> },
  { href: '/thresholds', label: '阈值速查', icon: <BookOpen className="h-3.5 w-3.5" /> },
]

const RISK_LEVELS: { value: RiskLevel; label: string; description: string }[] = [
  { value: '保守', label: '保守型', description: '追求资产保值' },
  { value: '稳健', label: '稳健型', description: '低波动成长' },
  { value: '中等', label: '中等型', description: '平衡收益风险' },
  { value: '积极', label: '积极型', description: '追求高收益' },
  { value: '激进', label: '激进型', description: '高风险高回报' },
]

const INVESTMENT_HORIZONS: { value: InvestmentHorizon; label: string }[] = [
  { value: '短期（1个月内）', label: '短期' },
  { value: '中期（1-3个月）', label: '中期' },
  { value: '长期（3个月以上）', label: '长期' },
]

export function ControlPanel({ onAnalyze, isLoading, enhanced, setEnhanced }: ControlPanelProps) {
  const pathname = usePathname()
  const [etfCode, setEtfCode] = useState('513180')
  const [riskLevel, setRiskLevel] = useState<RiskLevel>('中等')
  const [investmentHorizon, setInvestmentHorizon] = useState<InvestmentHorizon>('中期（1-3个月）')

  const handleSubmit = () => {
    if (etfCode.trim().length !== 6 || !/^\d{6}$/.test(etfCode.trim())) {
      alert('请输入有效的6位ETF代码')
      return
    }
    onAnalyze(etfCode.trim(), riskLevel, investmentHorizon)
  }

  return (
    <Card className="h-full border-r border-border/50 bg-card/80 backdrop-blur-sm">
      {/* 导航菜单 */}
      <div className="px-4 pt-4 pb-2">
        <nav className="flex flex-wrap gap-1">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href
            return (
              <Link key={item.href} href={item.href}>
                <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-primary/20 text-primary'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                }`}>
                  {item.icon}
                  {item.label}
                </span>
              </Link>
            )
          })}
        </nav>
      </div>

      <CardHeader className="pb-4">
        <div className="flex items-center gap-3 mb-2">
          <div className="p-2 rounded-lg bg-primary/20">
            <TrendingUp className="h-5 w-5 text-primary" />
          </div>
          <div>
            <CardTitle className="text-lg">ETF 量化分析系统</CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">专业级投资分析工具</p>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* ETF 代码输入 */}
        <div className="space-y-2">
          <Label htmlFor="etf-code" className="flex items-center gap-2">
            <Target className="h-4 w-4 text-muted-foreground" />
            ETF 代码
          </Label>
          <Input
            id="etf-code"
            value={etfCode}
            onChange={(e) => setEtfCode(e.target.value)}
            placeholder="如 513180"
            maxLength={6}
            className="font-mono text-lg tracking-wider"
            disabled={isLoading}
          />
          <p className="text-xs text-muted-foreground">
            默认分析：华夏恒生科技ETF (513180)
          </p>
        </div>

        {/* 风险偏好选择 */}
        <div className="space-y-2">
          <Label className="flex items-center gap-2">
            <Zap className="h-4 w-4 text-muted-foreground" />
            风险偏好
          </Label>
          <Select value={riskLevel} onValueChange={(v) => setRiskLevel(v as RiskLevel)}>
            <SelectTrigger disabled={isLoading}>
              <SelectValue placeholder="选择风险等级" />
            </SelectTrigger>
            <SelectContent>
              {RISK_LEVELS.map((level) => (
                <SelectItem key={level.value} value={level.value}>
                  <span className="font-medium">{level.label}</span>
                  <span className="text-xs text-muted-foreground ml-2">
                    {level.description}
                  </span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* 投资期限选择 */}
        <div className="space-y-2">
          <Label>投资期限</Label>
          <Select
            value={investmentHorizon}
            onValueChange={(v) => setInvestmentHorizon(v as InvestmentHorizon)}
          >
            <SelectTrigger disabled={isLoading}>
              <SelectValue placeholder="选择投资期限" />
            </SelectTrigger>
            <SelectContent>
              {INVESTMENT_HORIZONS.map((horizon) => (
                <SelectItem key={horizon.value} value={horizon.value}>
                  {horizon.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* 分析模式 */}
        {setEnhanced && (
          <div className="space-y-2">
            <Label>分析模式</Label>
            <div className="flex gap-2">
              <button
                onClick={() => setEnhanced(false)}
                className={`flex-1 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                  !enhanced ? 'bg-primary/20 text-primary border border-primary/50' : 'bg-muted/50 text-muted-foreground border border-transparent'
                }`}
              >
                ⚡ 标准
              </button>
              <button
                onClick={() => setEnhanced(true)}
                className={`flex-1 px-3 py-2 rounded-lg text-xs font-medium transition-all flex items-center justify-center gap-1 ${
                  enhanced ? 'bg-purple-500/20 text-purple-400 border border-purple-500/50' : 'bg-muted/50 text-muted-foreground border border-transparent'
                }`}
              >
                <Microscope className="h-3 w-3" />
                🔬 增强
              </button>
            </div>
            {enhanced && (
              <p className="text-xs text-purple-400">🔬 增强模式：额外包含巴菲特基本面检查（5-Agent）</p>
            )}
          </div>
        )}

        {/* 分隔线 */}
        <div className="border-t border-border my-4" />

        {/* 执行按钮 */}
        <Button
          size="lg"
          className="w-full h-14 text-base font-semibold bg-gradient-to-r from-primary to-blue-600 hover:from-primary/90 hover:to-blue-600/90"
          onClick={handleSubmit}
          disabled={isLoading}
        >
          {isLoading ? (
            <>
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
              分析中...
            </>
          ) : (
            <>
              <Zap className="h-5 w-5 mr-2" />
              一键生成分析报告
            </>
          )}
        </Button>

        {/* 提示信息 */}
        <div className="text-xs text-muted-foreground bg-muted/50 rounded-lg p-3">
          <p className="font-medium mb-1">💡 分析流程</p>
          <ul className="list-disc list-inside space-y-1">
            <li>拉取 AKShare 市场数据</li>
            <li>量化技术指标分析</li>
            <li>宏观基本面研究</li>
            <li>生成投资策略建议</li>
          </ul>
        </div>
      </CardContent>
    </Card>
  )
}
