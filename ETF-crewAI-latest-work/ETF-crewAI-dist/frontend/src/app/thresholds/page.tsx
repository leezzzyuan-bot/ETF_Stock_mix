'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card'
import { getThresholds } from '@/lib/api'
import type { ThresholdData } from '@/types'
import { BookOpen, ArrowRight, AlertTriangle, Shield, Zap } from 'lucide-react'

export default function ThresholdsPage() {
  const [data, setData] = useState<ThresholdData | null>(null)
  const [error, setError] = useState<string | undefined>()
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    setIsLoading(true)
    getThresholds()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : '获取阈值数据失败'))
      .finally(() => setIsLoading(false))
  }, [])

  const etfList = data?.etf_list ?? []

  return (
    <div className="min-h-screen bg-background p-4 lg:p-6 overflow-y-auto">
      {/* 页面标题 */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/20">
          <BookOpen className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-xl font-semibold">阈值速查</h1>
          <p className="text-xs text-muted-foreground">ETF策略规则与宏观指标阈值一览</p>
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
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[1,2,3,4].map((i) => (
              <Card key={i}><CardContent className="p-6"><div className="h-32 bg-muted/50 rounded animate-pulse" /></CardContent></Card>
            ))}
          </div>
        </div>
      )}

      {data && !isLoading && (
        <>
          {/* ETF策略规则 */}
          <h2 className="text-base font-semibold mb-3 flex items-center gap-2">
            <Zap className="h-4 w-4 text-yellow-400" /> ETF 策略规则
          </h2>
          <div className="space-y-3 mb-6">
            {etfList.length > 0 ? (
              etfList.map((etf, idx) => {
                const code = String(etf.code || '')
                const team = etf.team ? String(etf.team) : ''
                const rules = data.strategy_rules?.[code]
                const ruleList = Array.isArray(rules) ? rules : []
                return (
                <Card key={code || idx}>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-2">
                      <span className="font-mono font-bold">{code}</span>
                      <span className="text-muted-foreground">{String(etf.name || '')}</span>
                      {team && <span className="text-xs text-muted-foreground">({team})</span>}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {ruleList.length > 0 ? (
                      <div className="space-y-2">
                        {ruleList.map((rule, ruleIdx) => {
                          const item = rule as Record<string, unknown>
                          const detail = item.detail ? String(item.detail) : ''
                          return (
                          <div key={`${code}-${ruleIdx}`} className="flex flex-wrap items-center gap-2 text-sm">
                            <span className="px-2 py-1 rounded bg-blue-500/10 text-blue-400 text-xs font-medium">
                              {String(item.trigger || `规则${ruleIdx + 1}`)}
                            </span>
                            <ArrowRight className="h-3 w-3 text-muted-foreground" />
                            <span className="px-2 py-1 rounded bg-green-500/10 text-green-400 text-xs font-medium">
                              {String(item.action || item.direction || '查看详情')}
                            </span>
                            {detail && <span className="text-xs text-muted-foreground">{detail}</span>}
                          </div>
                          )
                        })}
                      </div>
                    ) : (
                      <p className="text-sm text-muted-foreground">{JSON.stringify(etf)}</p>
                    )}
                  </CardContent>
                </Card>
                )
              })
            ) : (
              <Card>
                <CardContent className="p-4">
                  {data.strategy_rules && Object.keys(data.strategy_rules).length > 0 ? (
                    <div className="space-y-3">
                      {Object.entries(data.strategy_rules).map(([etf, rules]) => (
                        <div key={etf} className="border-b border-border/30 pb-3 last:border-0">
                          <p className="font-mono font-semibold text-sm mb-2">{etf}</p>
                          {typeof rules === 'object' && rules !== null ? (
                            <div className="space-y-1.5 ml-2">
                              {Object.entries(rules as Record<string, unknown>).map(([cond, action]) => (
                                <div key={cond} className="flex items-center gap-2 text-sm">
                                  <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 text-xs">{String(cond)}</span>
                                  <ArrowRight className="h-3 w-3 text-muted-foreground" />
                                  <span className="px-2 py-0.5 rounded bg-green-500/10 text-green-400 text-xs">{String(action)}</span>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <p className="text-sm text-muted-foreground ml-2">{String(rules)}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">暂无策略规则数据</p>
                  )}
                </CardContent>
              </Card>
            )}
          </div>

          {/* 宏观指标阈值 */}
          <h2 className="text-base font-semibold mb-3 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-blue-400" /> 宏观指标阈值
          </h2>
          <Card className="mb-6">
            <CardContent className="p-4">
              {data.indicators && Object.keys(data.indicators).length > 0 ? (
                <div className="space-y-2">
                  {Object.entries(data.indicators).map(([key, value]) => (
                    <div key={key} className="flex items-center justify-between py-2 border-b border-border/30 last:border-0">
                      <span className="text-sm font-medium">{key}</span>
                      <span className="text-sm text-muted-foreground font-mono">
                        {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">暂无宏观指标阈值数据</p>
              )}
            </CardContent>
          </Card>

          {/* 风控红线 */}
          <h2 className="text-base font-semibold mb-3 flex items-center gap-2">
            <Shield className="h-4 w-4 text-red-400" /> 风控红线
          </h2>
          <Card className="mb-6">
            <CardContent className="p-4">
              {data.risk_rules && Object.keys(data.risk_rules).length > 0 ? (
                <div className="space-y-2">
                  {Object.entries(data.risk_rules).map(([key, value]) => (
                    <div key={key} className="flex items-center justify-between py-2 border-b border-border/30 last:border-0">
                      <span className="text-sm font-medium text-muted-foreground">{key}</span>
                      <span className="text-sm font-mono">{value}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">暂无风控红线数据</p>
              )}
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
            <div className="text-6xl mb-4">📚</div>
            <h3 className="text-xl font-semibold mb-2">暂无阈值数据</h3>
            <p className="text-muted-foreground">阈值规则将在此展示</p>
          </div>
        </div>
      )}
    </div>
  )
}
