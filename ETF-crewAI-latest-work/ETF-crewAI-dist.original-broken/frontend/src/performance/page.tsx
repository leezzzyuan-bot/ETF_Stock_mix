'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/Select'
import { getPerformance } from '@/lib/api'
import type { PerformanceData } from '@/types'
import { BarChart3, TrendingUp, TrendingDown, Target, Award, Percent } from 'lucide-react'

const PERIODS = [
  { value: '7', label: '7天' },
  { value: '30', label: '30天' },
  { value: '90', label: '90天' },
]

export default function PerformancePage() {
  const [data, setData] = useState<PerformanceData | null>(null)
  const [error, setError] = useState<string | undefined>()
  const [isLoading, setIsLoading] = useState(true)
  const [period, setPeriod] = useState('30')

  useEffect(() => {
    setIsLoading(true)
    getPerformance(parseInt(period))
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : '获取业绩数据失败'))
      .finally(() => setIsLoading(false))
  }, [period])

  const fmtPct = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}%`
  const fmtK = (n: number) => `¥${(n / 1000).toFixed(1)}K`

  return (
    <div className="min-h-screen bg-background p-4 lg:p-6 overflow-y-auto">
      {/* 页面标题 */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/20">
            <BarChart3 className="h-5 w-5 text-primary" />
          </div>
          <div>
            <h1 className="text-xl font-semibold">业绩归因</h1>
            <p className="text-xs text-muted-foreground">投资组合业绩追踪与归因分析</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">时间段</span>
          <Select value={period} onValueChange={setPeriod}>
            <SelectTrigger className="w-24"><SelectValue /></SelectTrigger>
            <SelectContent>
              {PERIODS.map((p) => (
                <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {error && (
        <Card className="mb-4 border-red-500/50">
          <CardContent className="py-6 text-center">
            <div className="text-3xl mb-2">❌</div>
            <h3 className="text-lg font-semibold text-red-400 mb-1">加载失败</h3>
            <p className="text-muted-foreground text-sm">{error}</p>
          </CardContent>
        </Card>
      )}

      {isLoading && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[1,2,3,4].map((i) => (
              <Card key={i}><CardContent className="p-6"><div className="h-16 bg-muted/50 rounded animate-pulse" /></CardContent></Card>
            ))}
          </div>
        </div>
      )}

      {data && !isLoading && (
        <>
          {/* 组合收益概览 */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  <TrendingUp className="h-3 w-3" /> 组合收益率
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-2xl font-bold ${data.period_return >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {fmtPct(data.period_return)}
                </p>
                <p className="text-xs text-muted-foreground mt-1">{period}天周期</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  <Target className="h-3 w-3" /> 胜率
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold">{fmtPct(data.win_rate)}</p>
                <p className="text-xs text-muted-foreground mt-1">盈利交易占比</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  <Award className="h-3 w-3" /> 平均收益
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-2xl font-bold ${data.avg_return >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {fmtPct(data.avg_return)}
                </p>
                <p className="text-xs text-muted-foreground mt-1">每笔交易平均</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  <Percent className="h-3 w-3" /> 总盈亏
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-2xl font-bold ${data.total_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {data.total_pnl >= 0 ? '+' : ''}{fmtK(data.total_pnl)}
                </p>
                <p className="text-xs text-muted-foreground mt-1">{fmtPct(data.total_pnl_pct)}</p>
              </CardContent>
            </Card>
          </div>

          {/* 收益分布 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-green-400" /> 最大收益
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-green-400">{fmtPct(data.max_return)}</p>
                <p className="text-xs text-muted-foreground mt-1">单笔最高盈利</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <TrendingDown className="h-4 w-4 text-red-400" /> 最大亏损
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-red-400">{fmtPct(data.min_return)}</p>
                <p className="text-xs text-muted-foreground mt-1">单笔最高亏损</p>
              </CardContent>
            </Card>
          </div>

          {/* 推荐追踪统计 */}
          <h2 className="text-base font-semibold mb-3">推荐追踪统计</h2>
          <Card className="mb-6">
            <CardContent className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <p className="text-3xl font-bold">{data.total_recommendations}</p>
                  <p className="text-sm text-muted-foreground mt-1">总推荐数</p>
                </div>
                <div className="text-center">
                  <p className="text-3xl font-bold">{data.tracked_recommendations}</p>
                  <p className="text-sm text-muted-foreground mt-1">已跟踪数</p>
                </div>
                <div className="text-center">
                  <p className="text-3xl font-bold">
                    {data.tracked_recommendations > 0
                      ? ((data.win_rate) ).toFixed(1)
                      : '0.0'}%
                  </p>
                  <p className="text-sm text-muted-foreground mt-1">跟踪胜率</p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* 资产概览 */}
          <h2 className="text-base font-semibold mb-3">资产概览</h2>
          <Card className="mb-6">
            <CardContent className="p-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between py-2 border-b border-border/30">
                  <span className="text-sm text-muted-foreground">总市值</span>
                  <span className="font-semibold">{fmtK(data.total_value)}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-border/30">
                  <span className="text-sm text-muted-foreground">总成本</span>
                  <span className="font-semibold">{fmtK(data.total_cost)}</span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-sm text-muted-foreground">总盈亏</span>
                  <span className={`font-semibold ${data.total_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {data.total_pnl >= 0 ? '+' : ''}{fmtK(data.total_pnl)} ({fmtPct(data.total_pnl_pct)})
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* 免责声明 */}
          <Card>
            <CardContent className="py-3">
              <p className="text-xs text-muted-foreground">⚠️ {data.disclaimer}</p>
            </CardContent>
          </Card>
        </>
      )}

      {!data && !error && !isLoading && (
        <div className="h-64 flex items-center justify-center">
          <div className="text-center">
            <div className="text-6xl mb-4">📊</div>
            <h3 className="text-xl font-semibold mb-2">暂无业绩数据</h3>
            <p className="text-muted-foreground">业绩归因数据将在此展示</p>
          </div>
        </div>
      )}
    </div>
  )
}
