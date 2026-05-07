'use client'

import { useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Label } from '@/components/ui/Label'
import { Button } from '@/components/ui/Button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/Select'
import { getSignals } from '@/lib/api'
import type { SignalRequest, SignalResponse, ETFSignal } from '@/types'
import { Sun, TrendingUp, TrendingDown, Minus, AlertTriangle } from 'lucide-react'

export default function SignalsPage() {
  const [isLoading, setIsLoading] = useState(false)
  const [result, setResult] = useState<SignalResponse | null>(null)
  const [error, setError] = useState<string | undefined>()

  const [form, setForm] = useState<SignalRequest>({
    us_bond_10y: 4.3,
    cn_bond_10y: 2.1,
    pmi_last: 50.5,
    pmi_prev: 50.0,
    relative_strength: '强势',
    southbound: '净流入',
    fed_policy: '暂停加息',
    tech_earnings_crash: false,
    policy_stimulus: false,
    dxy: 104.0,
    iopv_warning: false,
  })

  const handleChange = (key: keyof SignalRequest, value: string | number | boolean) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleAnalyze = useCallback(async () => {
    setIsLoading(true)
    setResult(null)
    setError(undefined)
    try {
      const resp = await getSignals(form)
      setResult(resp)
    } catch (e) {
      setError(e instanceof Error ? e.message : '策略信号推导失败')
    } finally {
      setIsLoading(false)
    }
  }, [form])

  const getActionIcon = (action: string) => {
    if (action.includes('加仓') || action.includes('抄底'))
      return <TrendingUp className="h-4 w-4 text-green-400" />
    if (action.includes('减仓') || action.includes('清仓'))
      return <TrendingDown className="h-4 w-4 text-red-400" />
    return <Minus className="h-4 w-4 text-yellow-400" />
  }

  return (
    <div className="min-h-screen bg-background flex">
      {/* 左侧输入表单 */}
      <div className="w-full lg:w-[30%] xl:w-[350px] flex-shrink-0 border-r border-border/50">
        <Card className="h-full border-r border-border/50 bg-card/80 backdrop-blur-sm">
          <CardHeader className="pb-4">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 rounded-lg bg-primary/20">
                <Sun className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle className="text-lg">策略信号推导</CardTitle>
                <CardDescription className="text-xs">基于宏观指标推导ETF交易信号</CardDescription>
              </div>
            </div>
          </CardHeader>

          <CardContent className="space-y-4 overflow-y-auto max-h-[calc(100vh-160px)]">
            {/* 利率指标 */}
            <div className="space-y-3">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">利率指标</p>
              <div className="space-y-2">
                <Label htmlFor="us-bond">美债10Y (%)</Label>
                <Input id="us-bond" type="number" step="0.1"
                  value={form.us_bond_10y}
                  onChange={(e) => handleChange('us_bond_10y', parseFloat(e.target.value) || 0)}
                  disabled={isLoading} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cn-bond">中债10Y (%)</Label>
                <Input id="cn-bond" type="number" step="0.1"
                  value={form.cn_bond_10y}
                  onChange={(e) => handleChange('cn_bond_10y', parseFloat(e.target.value) || 0)}
                  disabled={isLoading} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="dxy">美元指数 (DXY)</Label>
                <Input id="dxy" type="number" step="0.1"
                  value={form.dxy}
                  onChange={(e) => handleChange('dxy', parseFloat(e.target.value) || 0)}
                  disabled={isLoading} />
              </div>
            </div>

            <div className="border-t border-border" />

            {/* 经济指标 */}
            <div className="space-y-3">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">经济指标</p>
              <div className="space-y-2">
                <Label htmlFor="pmi-last">PMI 上月</Label>
                <Input id="pmi-last" type="number" step="0.1"
                  value={form.pmi_last}
                  onChange={(e) => handleChange('pmi_last', parseFloat(e.target.value) || 0)}
                  disabled={isLoading} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="pmi-prev">PMI 上上月</Label>
                <Input id="pmi-prev" type="number" step="0.1"
                  value={form.pmi_prev}
                  onChange={(e) => handleChange('pmi_prev', parseFloat(e.target.value) || 0)}
                  disabled={isLoading} />
              </div>
            </div>

            <div className="border-t border-border" />

            {/* 市场状态 */}
            <div className="space-y-3">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">市场状态</p>
              <div className="space-y-2">
                <Label>相对强弱</Label>
                <Select value={form.relative_strength} onValueChange={(v) => handleChange('relative_strength', v)}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="强势">强势</SelectItem>
                    <SelectItem value="弱势">弱势</SelectItem>
                    <SelectItem value="震荡">震荡</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>南向资金</Label>
                <Select value={form.southbound} onValueChange={(v) => handleChange('southbound', v)}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="净流入">净流入</SelectItem>
                    <SelectItem value="净流出">净流出</SelectItem>
                    <SelectItem value="平衡">平衡</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>美联储政策</Label>
                <Select value={form.fed_policy} onValueChange={(v) => handleChange('fed_policy', v)}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="暂停加息">暂停加息</SelectItem>
                    <SelectItem value="加息">加息</SelectItem>
                    <SelectItem value="降息">降息</SelectItem>
                    <SelectItem value="鹰派">鹰派</SelectItem>
                    <SelectItem value="鸽派">鸽派</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>IOPV溢价警告</Label>
                <Select value={form.iopv_warning ? 'true' : 'false'}
                  onValueChange={(v) => handleChange('iopv_warning', v === 'true')}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="true">是 ⚠️</SelectItem>
                    <SelectItem value="false">否</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="border-t border-border" />

            {/* 黑天鹅事件 */}
            <div className="space-y-3">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">黑天鹅否决</p>
              <div className="space-y-2">
                <Label>科技股崩盘</Label>
                <Select value={form.tech_earnings_crash ? 'true' : 'false'}
                  onValueChange={(v) => handleChange('tech_earnings_crash', v === 'true')}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="true">是 🐻</SelectItem>
                    <SelectItem value="false">否</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>强刺激政策</Label>
                <Select value={form.policy_stimulus ? 'true' : 'false'}
                  onValueChange={(v) => handleChange('policy_stimulus', v === 'true')}>
                  <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="true">是 🚀</SelectItem>
                    <SelectItem value="false">否</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="border-t border-border my-4" />

            <Button size="lg" className="w-full h-12 text-base font-semibold bg-gradient-to-r from-primary to-blue-600 hover:from-primary/90 hover:to-blue-600/90"
              onClick={handleAnalyze} disabled={isLoading}>
              {isLoading ? (
                <><div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />推导中...</>
              ) : (
                <><Sun className="h-5 w-5 mr-2" />推导策略信号</>
              )}
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* 右侧信号结果 */}
      <div className="flex-1 p-4 lg:p-6 overflow-y-auto">
        {error && (
          <Card className="mb-4 border-red-500/50">
            <CardContent className="py-6 text-center">
              <div className="text-3xl mb-2">❌</div>
              <h3 className="text-lg font-semibold text-red-400 mb-1">推导失败</h3>
              <p className="text-muted-foreground text-sm">{error}</p>
            </CardContent>
          </Card>
        )}

        {result && (
          <>
            {/* 市场摘要和风险等级 */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-yellow-400" /> 市场摘要
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm leading-relaxed">{result.market_summary}</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">风险等级</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium ${
                    result.risk_level === '高' ? 'bg-red-500/20 text-red-400' :
                    result.risk_level === '中' ? 'bg-yellow-500/20 text-yellow-400' :
                    'bg-green-500/20 text-green-400'
                  }`}>
                    {result.risk_level === '高' ? '🔴' : result.risk_level === '中' ? '🟡' : '🟢'}
                    {result.risk_level}风险
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* ETF信号列表 */}
            <div className="space-y-3">
              <h2 className="text-base font-semibold">ETF 交易信号</h2>
              {result.signals.map((signal: ETFSignal) => (
                <Card key={signal.code} className={`${signal.is_veto ? 'border-red-500/50 bg-red-500/5' : signal.is_override ? 'border-blue-500/50 bg-blue-500/5' : ''}`}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-lg">{signal.emoji}</span>
                          <span className="font-semibold">{signal.code}.{signal.name}</span>
                          <span className="text-xs text-muted-foreground px-2 py-0.5 rounded bg-muted/50">{signal.team}</span>
                          {signal.is_veto && <span className="text-xs px-2 py-0.5 rounded bg-red-500/20 text-red-400 font-medium">🚫 否决</span>}
                          {signal.is_override && <span className="text-xs px-2 py-0.5 rounded bg-blue-500/20 text-blue-400 font-medium">⚡ 覆盖</span>}
                        </div>
                        <div className="flex items-center gap-2 mt-2">
                          {getActionIcon(signal.action)}
                          <span className={`font-medium ${
                            signal.action.includes('加仓') || signal.action.includes('抄底') ? 'text-green-400' :
                            signal.action.includes('减仓') || signal.action.includes('清仓') ? 'text-red-400' :
                            'text-yellow-400'
                          }`}>{signal.action}</signal>
                          <span className="text-xs text-muted-foreground">{signal.direction}</span>
                        </div>
                        <p className="text-sm text-muted-foreground mt-2 leading-relaxed">{signal.detail}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* 免责声明 */}
            <Card className="mt-4">
              <CardContent className="py-3">
                <p className="text-xs text-muted-foreground">⚠️ {result.disclaimer}</p>
              </CardContent>
            </Card>
          </>
        )}

        {!result && !error && (
          <div className="h-full flex items-center justify-center">
            <div className="text-center">
              <div className="text-6xl mb-4">🌅</div>
              <h3 className="text-xl font-semibold mb-2">策略信号推导</h3>
              <p className="text-muted-foreground">填写左侧宏观指标，点击"推导策略信号"获取AI策略建议</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
