'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card'
import { getPositions } from '@/lib/api'
import type { PortfolioSummary, Position } from '@/types'
import { Package, TrendingUp, TrendingDown, AlertTriangle, Wallet } from 'lucide-react'

export default function PositionsPage() {
  const [data, setData] = useState<PortfolioSummary | null>(null)
  const [error, setError] = useState<string | undefined>()
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    setIsLoading(true)
    getPositions()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : '获取持仓失败'))
      .finally(() => setIsLoading(false))
  }, [])

  const formatNum = (n: number, decimals = 2) => n.toFixed(decimals)
  const fmtK = (n: number) => (n / 1000).toFixed(1) + 'K'

  return (
    <div className="min-h-screen bg-background p-4 lg:p-6 overflow-y-auto">
      {/* 页面标题 */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/20">
          <Package className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-xl font-semibold">仓位管理</h1>
          <p className="text-xs text-muted-foreground">实时持仓概览与偏离度监控</p>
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
          <Card><CardContent className="p-6"><div className="h-64 bg-muted/50 rounded animate-pulse" /></CardContent></Card>
        </div>
      )}

      {data && !isLoading && (
        <>
          {/* 组合摘要 */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  <Wallet className="h-3 w-3" /> 总市值
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold">¥{fmtK(data.total_value)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground">总成本</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold">¥{fmtK(data.total_cost)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground flex items-center gap-1">
                  {data.total_profit_loss >= 0 ? <TrendingUp className="h-3 w-3 text-green-400" /> : <TrendingDown className="h-3 w-3 text-red-400" />}
                  总盈亏
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-2xl font-bold ${data.total_profit_loss >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {data.total_profit_loss >= 0 ? '+' : ''}¥{fmtK(data.total_profit_loss)}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs text-muted-foreground">总盈亏比例</CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-2xl font-bold ${data.total_profit_loss_pct >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {data.total_profit_loss_pct >= 0 ? '+' : ''}{formatNum(data.total_profit_loss_pct)}%
                </p>
              </CardContent>
            </Card>
          </div>

          {/* 持仓表格 */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">持仓明细</CardTitle>
              <CardDescription className="text-xs">偏离度 &gt;5% 的标的已高亮警告</CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border/50 text-muted-foreground text-xs">
                      <th className="text-left p-3 font-medium">代码</th>
                      <th className="text-left p-3 font-medium">名称</th>
                      <th className="text-right p-3 font-medium">份额</th>
                      <th className="text-right p-3 font-medium">成本价</th>
                      <th className="text-right p-3 font-medium">现价</th>
                      <th className="text-right p-3 font-medium">市值</th>
                      <th className="text-right p-3 font-medium">盈亏</th>
                      <th className="text-right p-3 font-medium">偏离度</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.positions.map((pos: Position) => {
                      const isWarning = Math.abs(pos.deviation) > 5
                      return (
                        <tr key={pos.code} className={`border-b border-border/30 ${isWarning ? 'bg-red-500/5' : ''}`}>
                          <td className="p-3 font-mono font-medium">{pos.code}</td>
                          <td className="p-3">{pos.name}</td>
                          <td className="p-3 text-right">{pos.shares.toLocaleString()}</td>
                          <td className="p-3 text-right">¥{formatNum(pos.cost_price)}</td>
                          <td className="p-3 text-right">¥{formatNum(pos.current_price)}</td>
                          <td className="p-3 text-right font-medium">¥{fmtK(pos.market_value)}</td>
                          <td className={`p-3 text-right font-medium ${pos.profit_loss >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                            {pos.profit_loss >= 0 ? '+' : ''}¥{fmtK(pos.profit_loss)}
                            <span className="text-xs ml-1">({pos.profit_loss_pct >= 0 ? '+' : ''}{formatNum(pos.profit_loss_pct)}%)</span>
                          </td>
                          <td className="p-3 text-right">
                            {isWarning ? (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-red-500/20 text-red-400 text-xs font-medium">
                                <AlertTriangle className="h-3 w-3" />
                                {formatNum(pos.deviation)}%
                              </span>
                            ) : (
                              <span className={pos.deviation >= 0 ? 'text-green-400' : 'text-red-400'}>
                                {pos.deviation >= 0 ? '+' : ''}{formatNum(pos.deviation)}%
                              </span>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          {/* 现金 */}
          <Card className="mt-4">
            <CardContent className="py-3 flex items-center justify-between">
              <span className="text-sm text-muted-foreground">可用现金</span>
              <span className="font-semibold">¥{data.cash.toLocaleString()}</span>
            </CardContent>
          </Card>

          {/* 免责声明 */}
          <Card className="mt-4">
            <CardContent className="py-3">
              <p className="text-xs text-muted-foreground">⚠️ {data.disclaimer}</p>
            </CardContent>
          </Card>
        </>
      )}

      {!data && !error && !isLoading && (
        <div className="h-64 flex items-center justify-center">
          <div className="text-center">
            <div className="text-6xl mb-4">📦</div>
            <h3 className="text-xl font-semibold mb-2">暂无持仓数据</h3>
            <p className="text-muted-foreground">请先添加持仓记录</p>
          </div>
        </div>
      )}
    </div>
  )
}
