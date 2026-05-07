'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card'
import { getRiskStatus } from '@/lib/api'
import type { RiskStatus } from '@/types'
import { Shield, ShieldAlert, ShieldCheck, ShieldOff, AlertTriangle, XCircle, CheckCircle, Info } from 'lucide-react'

export default function RiskPage() {
  const [data, setData] = useState<RiskStatus | null>(null)
  const [error, setError] = useState<string | undefined>()
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    setIsLoading(true)
    getRiskStatus()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : '获取风控状态失败'))
      .finally(() => setIsLoading(false))
  }, [])

  const getBreakerIcon = (level: string, triggered: boolean) => {
    if (!triggered) return <ShieldCheck className="h-5 w-5 text-green-400" />
    if (level === '三级') return <ShieldOff className="h-5 w-5 text-red-400" />
    if (level === '二级') return <ShieldAlert className="h-5 w-5 text-orange-400" />
    return <Shield className="h-5 w-5 text-yellow-400" />
  }

  const getBreakerColor = (level: string, triggered: boolean) => {
    if (!triggered) return 'border-green-500/30 bg-green-500/5'
    if (level === '三级') return 'border-red-500/50 bg-red-500/10'
    if (level === '二级') return 'border-orange-500/50 bg-orange-500/10'
    return 'border-yellow-500/50 bg-yellow-500/10'
  }

  const getBreakerLabel = (level: string, triggered: boolean) => {
    if (!triggered) return '未触发'
    return '已触发'
  }

  return (
    <div className="min-h-screen bg-background p-4 lg:p-6 overflow-y-auto">
      {/* 页面标题 */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/20">
          <Shield className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-xl font-semibold">风控熔断</h1>
          <p className="text-xs text-muted-foreground">实时监控风控状态与熔断级别</p>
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
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[1,2,3].map((i) => (
              <Card key={i}><CardContent className="p-6"><div className="h-24 bg-muted/50 rounded animate-pulse" /></CardContent></Card>
            ))}
          </div>
        </div>
      )}

      {data && !isLoading && (
        <>
          {/* 熔断级别总览 */}
          <Card className={`mb-6 ${getBreakerColor(data.circuit_breaker.level, data.circuit_breaker.triggered)}`}>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  {getBreakerIcon(data.circuit_breaker.level, data.circuit_breaker.triggered)}
                  <div>
                    <h2 className="text-xl font-bold">
                      {data.circuit_breaker.label}
                    </h2>
                    <p className="text-sm text-muted-foreground mt-1">{data.circuit_breaker.message}</p>
                  </div>
                </div>
                <div className={`px-4 py-2 rounded-lg text-sm font-semibold ${
                  data.circuit_breaker.triggered
                    ? 'bg-red-500/20 text-red-400'
                    : 'bg-green-500/20 text-green-400'
                }`}>
                  {getBreakerLabel(data.circuit_breaker.level, data.circuit_breaker.triggered)}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* 否决权状态 */}
          <h2 className="text-base font-semibold mb-3">否决权状态</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <Card className={data.iopv_warning ? 'border-red-500/50 bg-red-500/5' : ''}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  {data.iopv_warning ? <XCircle className="h-4 w-4 text-red-400" /> : <CheckCircle className="h-4 w-4 text-green-400" />}
                  IOPV溢价警告
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-lg font-semibold ${data.iopv_warning ? 'text-red-400' : 'text-green-400'}`}>
                  {data.iopv_warning ? '⚠️ 已触发' : '✅ 正常'}
                </p>
                <p className="text-xs text-muted-foreground mt-1">ETF溢价超过阈值时触发</p>
              </CardContent>
            </Card>

            <Card className={data.tech_crash ? 'border-red-500/50 bg-red-500/5' : ''}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  {data.tech_crash ? <XCircle className="h-4 w-4 text-red-400" /> : <CheckCircle className="h-4 w-4 text-green-400" />}
                  科技股崩盘
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-lg font-semibold ${data.tech_crash ? 'text-red-400' : 'text-green-400'}`}>
                  {data.tech_crash ? '🐻 已触发' : '✅ 正常'}
                </p>
                <p className="text-xs text-muted-foreground mt-1">科技股财报大幅不及预期</p>
              </CardContent>
            </Card>

            <Card className={data.policy_stimulus ? 'border-blue-500/50 bg-blue-500/5' : ''}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  {data.policy_stimulus ? <Info className="h-4 w-4 text-blue-400" /> : <CheckCircle className="h-4 w-4 text-green-400" />}
                  强刺激政策
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-lg font-semibold ${data.policy_stimulus ? 'text-blue-400' : 'text-green-400'}`}>
                  {data.policy_stimulus ? '🚀 已触发' : '✅ 正常'}
                </p>
                <p className="text-xs text-muted-foreground mt-1">超预期政策刺激覆盖策略</p>
              </CardContent>
            </Card>
          </div>

          {/* 持仓风险警告 */}
          {data.position_warnings.length > 0 && (
            <>
              <h2 className="text-base font-semibold mb-3">持仓风险警告</h2>
              <Card className="mb-6 border-yellow-500/30">
                <CardContent className="p-4">
                  <ul className="space-y-2">
                    {data.position_warnings.map((warning, idx) => (
                      <li key={idx} className="flex items-start gap-2 text-sm">
                        <AlertTriangle className="h-4 w-4 text-yellow-400 mt-0.5 flex-shrink-0" />
                        <span>{warning}</span>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            </>
          )}

          {/* 风控红线规则 */}
          <h2 className="text-base font-semibold mb-3">风控红线规则</h2>
          <Card className="mb-6">
            <CardContent className="p-4">
              <div className="space-y-3">
                {Object.entries(data.risk_rules).map(([key, value]) => (
                  <div key={key} className="flex items-start justify-between gap-4 py-2 border-b border-border/30 last:border-0">
                    <span className="text-sm font-medium text-muted-foreground">{key}</span>
                    <span className="text-sm text-right">{value}</span>
                  </div>
                ))}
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
            <div className="text-6xl mb-4">🛡️</div>
            <h3 className="text-xl font-semibold mb-2">暂无风控数据</h3>
            <p className="text-muted-foreground">风控系统未返回数据</p>
          </div>
        </div>
      )}
    </div>
  )
}
