"""
AI ETF 深度研报生成器
自动调用 CrewAI 4人小队（情报员、量化分析师、宏观分析师、策略师）生成专业投资研报
"""

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
project_root = Path(__file__).resolve().parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
from datetime import datetime

# 设置页面配置
st.set_page_config(
    page_title="AI 研报生成",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 侧边栏
st.sidebar.title("🤖 AI 研报生成器")
st.sidebar.markdown("使用 AI 分析师团队自动生成 ETF 投资研报")
st.sidebar.markdown("---")
st.sidebar.markdown("### 📋 使用说明")
st.sidebar.markdown("""
1. 输入目标 ETF 代码（如 513180）
2. 选择您的风险偏好
3. 点击「一键生成 AI 深度研报」
4. 等待 4 名 AI 分析师完成分析（约 1-3 分钟）
5. 查看精美排版的投资策略报告
""")

# 主区域
st.title("🤖 AI ETF 深度研报生成器")
st.caption("由 CrewAI 4人分析师团队为您撰写专业投资研报")

# 用户输入表单
st.markdown("---")
st.markdown("## 📊 输入参数")

col1, col2 = st.columns(2)

with col1:
    etf_code = st.text_input(
        "📈 ETF 代码",
        value="513180",
        placeholder="请输入 ETF 代码，如 513180",
        help="支持常见的宽基和行业 ETF"
    )

with col2:
    risk_level = st.selectbox(
        "🎯 风险偏好",
        ["保守型", "稳健型", "激进型"],
        index=2,  # 默认选择激进型
        help="根据您的风险承受能力选择"
    )

# 投资期限选项
investment_horizon = st.selectbox(
    "⏱️ 投资期限",
    ["短期（1个月内）", "中期（1-3个月）", "长期（3个月以上）", "定投3年"],
    index=3,  # 默认选择定投3年
    help="您计划持有该 ETF 的时间长度"
)

# 生成按钮
st.markdown("---")
generate_button = st.button(
    "🚀 一键生成 AI 深度研报",
    type="primary",
    use_container_width=True,
    help="点击后将调用 4 名 AI 分析师为您撰写研报"
)

# 结果展示区域
if generate_button:
    # 验证输入
    if not etf_code.strip():
        st.error("❌ 请输入 ETF 代码")
    else:
        with st.spinner('4名 AI 分析师正在为您紧急撰写研报，大概需要几分钟，请耐心等待...'):
            try:
                # 导入并调用 ETF Crew
                from crews.etf_crew import create_etf_crew
                
                # 获取当前日期（修复时间幻觉）
                current_date = datetime.now().strftime("%Y-%m-%d")
                
                # 创建并执行 Crew
                crew = create_etf_crew(
                    topic=etf_code.strip(),
                    user_risk_level=risk_level,
                    investment_horizon=investment_horizon,
                    current_date=current_date,
                )
                
                # 执行分析
                result = crew.kickoff()
                
                # 显示结果
                st.markdown("---")
                st.markdown("## 📝 AI 深度投资研报")
                st.caption(f"生成日期: {current_date} | ETF: {etf_code} | 风险偏好: {risk_level} | 投资期限: {investment_horizon}")
                st.markdown("---")
                
                # 用 Markdown 渲染研报
                st.markdown(result)
                
                # 添加复制按钮
                st.markdown("---")
                st.download_button(
                    label="📥 下载研报",
                    data=result,
                    file_name=f"ETF_研报_{etf_code}_{current_date}.md",
                    mime="text/markdown",
                    use_container_width=True
                )
                
            except Exception as e:
                st.error(f"❌ 生成研报时发生错误: {str(e)}")
                import traceback
                st.exception(traceback.format_exc())

# 示例展示
st.markdown("---")
st.markdown("## 📌 功能说明")
st.markdown("""
### 🔍 AI 分析师团队组成

| 角色 | 职责 |
|------|------|
| **市场情报员** | 搜集 ETF 实时行情、资金流向、相关新闻 |
| **量化分析师** | 计算均线、RSI、MACD 等技术指标 |
| **宏观分析师** | 分析宏观经济数据和行业研报 |
| **投资策略师** | 综合所有信息，输出投资评级和仓位建议 |

### ⚠️ 重要提示
- 研报仅供参考，不构成投资建议
- 投资有风险，入市需谨慎
- AI 分析结果可能存在偏差，请结合自身判断决策
""")
