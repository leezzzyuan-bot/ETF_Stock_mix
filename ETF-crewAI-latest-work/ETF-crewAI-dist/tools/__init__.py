"""
Tools package.

Custom tools extend ``BaseTool`` and are registered to agents via
the ``tools`` parameter.  Each tool should be a self-contained unit
of capability with a clear ``_run`` implementation.

Available tools:
- SuperSearchTool: 多级容错搜索工具（AKShare -> DuckDuckGo -> Serper）
- ETFDataTool: ETF数据工具（获取K线、成交量、资金流向）
- MacroDataTool: 宏观数据工具（获取CPI、PPI、GDP、M2等）
- TechnicalAnalysisTool: 技术指标分析工具
- HybridSearchTool: 混合搜索工具（向后兼容）
"""

from tools.base_tool import ProjectBaseTool  # noqa: F401
from tools.super_search_tool import SuperSearchTool  # noqa: F401
from tools.etf_data_tool import ETFDataTool  # noqa: F401
from tools.macro_data_tool import MacroDataTool  # noqa: F401
from tools.technical_analysis_tool import TechnicalAnalysisTool  # noqa: F401
from tools.search_tool import HybridSearchTool, WebSearchTool  # noqa: F401
