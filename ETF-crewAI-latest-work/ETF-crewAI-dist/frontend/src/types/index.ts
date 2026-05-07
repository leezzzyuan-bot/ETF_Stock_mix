export interface StreamChunk {
  task_id: string
  phase: string
  phase_description: string
  content: string
  is_final: boolean
  error?: string
}

export interface AnalyzeRequest {
  etf_code: string
  risk_level: '保守' | '稳健' | '中等' | '积极' | '激进'
  investment_horizon: '短期（1个月内）' | '中期（1-3个月）' | '长期（3个月以上）'
  enhanced?: boolean
}

export type RiskLevel = AnalyzeRequest['risk_level']
export type InvestmentHorizon = AnalyzeRequest['investment_horizon']

// 策略信号
export interface SignalRequest {
  us_bond_10y: number
  cn_bond_10y: number
  pmi_last: number
  pmi_prev: number
  relative_strength: string
  southbound: string
  fed_policy: string
  tech_earnings_crash: boolean
  policy_stimulus: boolean
  dxy: number
  iopv_warning: boolean
}

export interface ETFSignal {
  code: string
  name: string
  team: string
  action: string
  direction: string
  emoji: string
  detail: string
  is_veto: boolean
  is_override: boolean
}

export interface SignalResponse {
  signals: ETFSignal[]
  market_summary: string
  risk_level: string
  disclaimer: string
}

// 持仓
export interface Position {
  code: string
  name: string
  shares: number
  cost_price: number
  current_price: number
  market_value: number
  profit_loss: number
  profit_loss_pct: number
  target_pct: number
  current_pct: number
  deviation: number
}

export interface PortfolioSummary {
  total_value: number
  total_cost: number
  total_profit_loss: number
  total_profit_loss_pct: number
  positions: Position[]
  cash: number
  disclaimer: string
}

// 交易
export interface TradeRequest {
  code: string
  name: string
  action: '买入' | '卖出'
  shares: number
  price: number
  amount: number
  reason?: string
  date?: string
}

// 风控
export interface CircuitBreaker {
  level: string
  label: string
  triggered: boolean
  message: string
}

export interface RiskStatus {
  circuit_breaker: CircuitBreaker
  iopv_warning: boolean
  tech_crash: boolean
  policy_stimulus: boolean
  position_warnings: string[]
  risk_rules: Record<string, string>
  disclaimer: string
}

// 业绩
export interface PerformanceData {
  total_value: number
  total_cost: number
  total_pnl: number
  total_pnl_pct: number
  period_return: number
  win_rate: number
  avg_return: number
  max_return: number
  min_return: number
  total_recommendations: number
  tracked_recommendations: number
  disclaimer: string
}

// 阈值
export interface ThresholdData {
  strategy_rules: Record<string, unknown>
  indicators: Record<string, unknown>
  risk_rules: Record<string, string>
  etf_list: Record<string, unknown>[]
  disclaimer: string
}
