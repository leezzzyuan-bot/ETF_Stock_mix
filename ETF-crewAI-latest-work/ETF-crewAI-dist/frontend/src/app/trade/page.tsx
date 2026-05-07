'use client'

import { useState, useEffect } from 'react'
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
import { executeTrade, getTrades } from '@/lib/api'
import type { TradeRequest } from '@/types'
import { FileText, TrendingUp, TrendingDown, Clock } from 'lucide-react'

interface TradeRecord {
  id: string
  code: string
  name: string
  action: string
  shares: number
  price: number
  amount: number
  reason?: string
  date: string
}

export default function TradePage() {
  const [isLoading, setIsLoading] = useState(false)
  const [trades, setTrades] = useState<TradeRecord[]>([])
  const [error, setError] = useState<string | undefined>()
  const [success, setSuccess] = useState<string | undefined>()

  const [form, setForm] = useState<Omit<TradeRequest, 'amount'>>({
    code: '',
    name: '',
    action: '买入',
    shares: 0,
    price: 0,
    reason: '',
  })

  useEffect(() => {
    getTrades(20)
      .then((data) => setTrades(Array.isArray(data) ? data : data.trades || []))
      .catch(() => {})
  }, [])

  const handleChange = (key: string, value: string | number) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleSubmit = async () => {
    if (!form.code || !form.name || form.shares <= 0 || form.price <= 0) {
      alert('请填写完整的交易信息')
      return
    }
    setIsLoading(true)
    setError(undefined)
    setSuccess(undefined)
    try {
      const amount = form.shares * form.price
      await executeTrade({ ...form, amount })
      setSuccess(`成功记录${form.action}交易：${form.code} ${form.name} ${form.shares}股 @ ¥${form.price}`)
      // 刷新交易记录
      const data = await getTrades(20)
      setTrades(Array.isArray(data) ? data : data.trades || [])
      // 重置表单
      setForm({ code: '', name: '', action: '买入', shares: 0, price: 0, reason: '' })
    } catch (e) {
      setError(e instanceof Error ? e.message : '交易记录失败')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-background flex">
      {/* 左侧交易表单 */}
      <div className="w-full lg:w-[30%] xl:w-[350px] flex-shrink-0 border-r border-border/50">
        <Card className="h-full border-r border-border/50 bg-card/80 backdrop-blur-sm">
          <CardHeader className="pb-4">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 rounded-lg bg-primary/20">
                <FileText className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle className="text-lg">交易执行</CardTitle>
                <CardDescription className="text-xs">记录ETF买卖交易</CardDescription>
              </div>
            </div>
          </CardHeader>

          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="trade-code">ETF 代码</Label>
              <Input id="trade-code" placeholder="如 513180" value={form.code}
                onChange={(e) => handleChange('code', e.target.value)} disabled={isLoading}
                className="font-mono" />
            </div>

            <div className="space-y-2">
              <Label htmlFor="trade-name">ETF 名称</Label>
              <Input id="trade-name" placeholder="如 恒生科技ETF" value={form.name}
                onChange={(e) => handleChange('name', e.target.value)} disabled={isLoading} />
            </div>

            <div className="space-y-2">
              <Label>交易方向</Label>
              <Select value={form.action} onValueChange={(v) => handleChange('action', v)}>
                <SelectTrigger disabled={isLoading}><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="买入">🟢 买入</SelectItem>
                  <SelectItem value="卖出">🔴 卖出</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="trade-shares">份额</Label>
              <Input id="trade-shares" type="number" min="0" placeholder="如 10000"
                value={form.shares || ''} onChange={(e) => handleChange('shares', parseInt(e.target.value) || 0)}
                disabled={isLoading} />
            </div>

            <div className="space-y-2">
              <Label htmlFor="trade-price">价格 (¥)</Label>
              <Input id="trade-price" type="number" step="0.001" min="0" placeholder="如 0.520"
                value={form.price || ''} onChange={(e) => handleChange('price', parseFloat(e.target.value) || 0)}
                disabled={isLoading} />
            </div>

            {form.shares > 0 && form.price > 0 && (
              <div className="bg-muted/50 rounded-lg p-3">
                <p className="text-xs text-muted-foreground">预估金额</p>
                <p className="text-lg font-semibold">¥{(form.shares * form.price).toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="trade-reason">交易原因 (可选)</Label>
              <Input id="trade-reason" placeholder="如 突破加仓" value={form.reason || ''}
                onChange={(e) => handleChange('reason', e.target.value)} disabled={isLoading} />
            </div>

            <div className="border-t border-border my-4" />

            <Button size="lg" className={`w-full h-12 text-base font-semibold ${
              form.action === '买入'
                ? 'bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-600/90 hover:to-emerald-600/90'
                : 'bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-600/90 hover:to-rose-600/90'
            }`} onClick={handleSubmit} disabled={isLoading}>
              {isLoading ? (
                <><div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />提交中...</>
              ) : (
                <>{form.action === '买入' ? <TrendingUp className="h-5 w-5 mr-2" /> : <TrendingDown className="h-5 w-5 mr-2" />}
                  确认{form.action}</>
              )}
            </Button>

            {success && (
              <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-3">
                <p className="text-sm text-green-400">✅ {success}</p>
              </div>
            )}
            {error && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
                <p className="text-sm text-red-400">❌ {error}</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* 右侧交易记录 */}
      <div className="flex-1 p-4 lg:p-6 overflow-y-auto">
        <div className="flex items-center gap-3 mb-6">
          <Clock className="h-5 w-5 text-muted-foreground" />
          <h2 className="text-lg font-semibold">最近交易记录</h2>
        </div>

        {trades.length > 0 ? (
          <div className="space-y-3">
            {trades.map((trade) => (
              <Card key={trade.id || `${trade.code}-${trade.date}`}>
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className={`p-1.5 rounded-lg ${trade.action === '买入' ? 'bg-green-500/20' : 'bg-red-500/20'}`}>
                        {trade.action === '买入'
                          ? <TrendingUp className="h-4 w-4 text-green-400" />
                          : <TrendingDown className="h-4 w-4 text-red-400" />}
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-medium">{trade.code}</span>
                          <span className="text-sm text-muted-foreground">{trade.name}</span>
                          <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                            trade.action === '买入' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                          }`}>{trade.action}</span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-1">
                          {trade.shares.toLocaleString()}股 × ¥{trade.price.toFixed(3)}
                          {trade.reason && <span className="ml-2">· {trade.reason}</span>}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold">¥{trade.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
                      <p className="text-xs text-muted-foreground">{trade.date}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <div className="h-64 flex items-center justify-center">
            <div className="text-center">
              <div className="text-6xl mb-4">📝</div>
              <h3 className="text-xl font-semibold mb-2">暂无交易记录</h3>
              <p className="text-muted-foreground">在左侧表单记录您的第一笔交易</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
