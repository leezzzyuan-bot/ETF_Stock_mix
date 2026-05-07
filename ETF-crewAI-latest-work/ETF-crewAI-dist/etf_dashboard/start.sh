#!/bin/bash
# 全天候宏观轮动配置系统 - 启动脚本
# 使用方法: 双击运行 或 终端执行 bash start.sh

cd "$(dirname "$0")"
echo "🚀 启动全天候宏观轮动配置系统..."
echo "📊 浏览器将自动打开 http://localhost:8501"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

/opt/homebrew/bin/streamlit run "🏠_首页.py" --server.port 8501 --server.headless true
