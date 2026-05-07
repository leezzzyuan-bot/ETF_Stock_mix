#!/bin/bash
# ETF 量化分析系统 - 一键启动脚本
# 适用于 Mac OS 和 Linux

# 设置项目路径（脚本所在目录）
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -d "$PROJECT_DIR/.venv" ]; then
    VENV_DIR="$PROJECT_DIR/.venv"
else
    VENV_DIR="$PROJECT_DIR/venv"
fi
DASHBOARD_DIR="$PROJECT_DIR/etf_dashboard"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 欢迎信息
echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║              🤖 ETF 量化分析系统 - 启动脚本                      ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# 检查虚拟环境
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${RED}❌ 错误：虚拟环境不存在${NC}"
    echo "请先创建虚拟环境："
    echo "cd $PROJECT_DIR && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# 激活虚拟环境
echo -e "${YELLOW}🔧 激活虚拟环境...${NC}"
source "$VENV_DIR/bin/activate"

# 检查依赖
echo -e "${YELLOW}🔧 检查依赖...${NC}"
if ! command -v streamlit &> /dev/null; then
    echo -e "${YELLOW}⚠️  安装缺失的依赖...${NC}"
    pip install streamlit crewai akshare duckduckgo-search httpx yfinance pandas numpy --quiet
fi

# 切换到 dashboard 目录
cd "$DASHBOARD_DIR"

# 启动 Streamlit
echo ""
echo -e "${GREEN}🚀 启动 ETF 量化分析看板...${NC}"
echo ""
echo -e "${YELLOW}💡 提示：启动后会自动在浏览器中打开页面${NC}"
echo -e "${YELLOW}📊 访问地址：http://localhost:8501${NC}"
echo ""
echo "────────────────────────────────────────────────────────────────"
echo ""

# 启动 Streamlit 服务
streamlit run "🏠_首页.py" --server.headless false --browser.gatherUsageStats false

# 退出虚拟环境
deactivate

echo ""
echo -e "${GREEN}✅ 服务已停止${NC}"
