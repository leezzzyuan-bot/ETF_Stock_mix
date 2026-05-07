import ReactECharts from 'echarts-for-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'

export function KLineChart() {
  const option = {
    backgroundColor: 'transparent',
    title: {
      text: 'ETF K线图',
      left: 'center',
      textStyle: {
        color: '#f1f5f9',
        fontSize: 14,
        fontWeight: 'bold',
      },
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross',
        crossStyle: {
          color: '#999',
        },
      },
      backgroundColor: 'rgba(30, 41, 59, 0.9)',
      borderColor: '#475569',
      textStyle: {
        color: '#f1f5f9',
      },
    },
    legend: {
      data: ['开盘价', '收盘价', '最高价', '最低价'],
      textStyle: {
        color: '#94a3b8',
      },
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: ['2024-01', '2024-02', '2024-03', '2024-04', '2024-05', '2024-06'],
      axisLine: {
        lineStyle: {
          color: '#475569',
        },
      },
      axisLabel: {
        color: '#94a3b8',
      },
      splitLine: {
        show: false,
      },
    },
    yAxis: {
      type: 'value',
      axisLine: {
        lineStyle: {
          color: '#475569',
        },
      },
      axisLabel: {
        color: '#94a3b8',
      },
      splitLine: {
        lineStyle: {
          color: '#334155',
        },
      },
    },
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: [
          [1.25, 1.35, 1.18, 1.32],
          [1.32, 1.42, 1.28, 1.38],
          [1.38, 1.45, 1.35, 1.42],
          [1.42, 1.50, 1.38, 1.48],
          [1.48, 1.55, 1.42, 1.52],
          [1.52, 1.60, 1.48, 1.58],
        ],
        itemStyle: {
          color: '#10b981',
          color0: '#ef4444',
          borderColor: '#10b981',
          borderColor0: '#ef4444',
        },
      },
    ],
  }

  return (
    <Card className="bg-card/50">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-green-500" />
          ETF K线图
        </CardTitle>
      </CardHeader>
      <CardContent className="p-0">
        <ReactECharts
          option={option}
          style={{ height: '250px', width: '100%' }}
          opts={{ renderer: 'canvas' }}
        />
      </CardContent>
    </Card>
  )
}
