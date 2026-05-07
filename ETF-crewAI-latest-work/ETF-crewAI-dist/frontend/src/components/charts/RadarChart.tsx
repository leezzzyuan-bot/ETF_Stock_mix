import ReactECharts from 'echarts-for-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'

export function RadarChart() {
  const option = {
    backgroundColor: 'transparent',
    title: {
      text: '综合评分雷达图',
      left: 'center',
      textStyle: {
        color: '#f1f5f9',
        fontSize: 14,
        fontWeight: 'bold',
      },
    },
    tooltip: {
      backgroundColor: 'rgba(30, 41, 59, 0.9)',
      borderColor: '#475569',
      textStyle: {
        color: '#f1f5f9',
      },
    },
    legend: {
      data: ['当前评分', '基准评分'],
      textStyle: {
        color: '#94a3b8',
      },
      bottom: 0,
    },
    radar: {
      indicator: [
        { name: '估值水平', max: 100 },
        { name: '流动性', max: 100 },
        { name: '成长性', max: 100 },
        { name: '风险等级', max: 100 },
        { name: '技术面', max: 100 },
        { name: '基本面', max: 100 },
      ],
      shape: 'polygon',
      splitNumber: 4,
      axisName: {
        color: '#94a3b8',
      },
      splitLine: {
        lineStyle: {
          color: '#334155',
        },
      },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(59, 130, 246, 0.05)', 'rgba(59, 130, 246, 0.1)'],
        },
      },
      axisLine: {
        lineStyle: {
          color: '#475569',
        },
      },
    },
    series: [
      {
        name: '评分对比',
        type: 'radar',
        data: [
          {
            value: [75, 82, 68, 70, 78, 85],
            name: '当前评分',
            lineStyle: {
              color: '#3b82f6',
            },
            areaStyle: {
              color: 'rgba(59, 130, 246, 0.3)',
            },
            itemStyle: {
              color: '#3b82f6',
            },
          },
          {
            value: [60, 65, 60, 65, 60, 65],
            name: '基准评分',
            lineStyle: {
              color: '#64748b',
              type: 'dashed',
            },
            itemStyle: {
              color: '#64748b',
            },
          },
        ],
      },
    ],
  }

  return (
    <Card className="bg-card/50">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-blue-500" />
          综合评分雷达图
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
