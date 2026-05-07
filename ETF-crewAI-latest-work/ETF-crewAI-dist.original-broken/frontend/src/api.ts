import type {
  AnalyzeRequest,
  StreamChunk,
  SignalRequest,
  SignalResponse,
  RiskStatus,
  PerformanceData,
  ThresholdData,
  PortfolioSummary,
  TradeRequest,
} from '@/types'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

// ===== AI 研报生成（流式） =====

export async function* analyzeETF(request: AnalyzeRequest): AsyncGenerator<StreamChunk> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), 180000)

  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
    signal: controller.signal,
  })
  clearTimeout(timeoutId)

  if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)

  const reader = response.body?.getReader()
  if (!reader) throw new Error('Response body is null')

  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    while (buffer.includes('\n\n')) {
      const [event, rest] = buffer.split('\n\n', 2)
      buffer = rest
      if (event.startsWith('data: ')) {
        try {
          yield JSON.parse(event.slice(6)) as StreamChunk
        } catch { /* skip */ }
      }
    }
  }
}

// ===== 策略信号推导 =====

export async function getSignals(request: SignalRequest): Promise<SignalResponse> {
  const res = await fetch(`${API_BASE_URL}/api/signals`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!res.ok) throw new Error(`Signal API error: ${res.status}`)
  return res.json()
}

// ===== 持仓管理 =====

export async function getPositions(): Promise<PortfolioSummary> {
  const res = await fetch(`${API_BASE_URL}/api/positions`)
  if (!res.ok) throw new Error(`Positions API error: ${res.status}`)
  return res.json()
}

export async function updatePosition(code: string, shares: number, costPrice: number) {
  const res = await fetch(`${API_BASE_URL}/api/positions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, shares, cost_price: costPrice }),
  })
  return res.json()
}

// ===== 交易执行 =====

export async function executeTrade(trade: TradeRequest) {
  const res = await fetch(`${API_BASE_URL}/api/trade`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(trade),
  })
  if (!res.ok) throw new Error(`Trade API error: ${res.status}`)
  return res.json()
}

export async function getTrades(limit = 50) {
  const res = await fetch(`${API_BASE_URL}/api/trades?limit=${limit}`)
  return res.json()
}

// ===== 风控熔断 =====

export async function getRiskStatus(): Promise<RiskStatus> {
  const res = await fetch(`${API_BASE_URL}/api/risk`)
  if (!res.ok) throw new Error(`Risk API error: ${res.status}`)
  return res.json()
}

// ===== 业绩归因 =====

export async function getPerformance(days = 30): Promise<PerformanceData> {
  const res = await fetch(`${API_BASE_URL}/api/performance?days=${days}`)
  if (!res.ok) throw new Error(`Performance API error: ${res.status}`)
  return res.json()
}

// ===== 阈值速查 =====

export async function getThresholds(): Promise<ThresholdData> {
  const res = await fetch(`${API_BASE_URL}/api/thresholds`)
  if (!res.ok) throw new Error(`Thresholds API error: ${res.status}`)
  return res.json()
}

// ===== 健康检查 =====

export async function healthCheck(): Promise<{ status: string; service: string }> {
  const response = await fetch(`${API_BASE_URL}/api/health`)
  return response.json()
}
