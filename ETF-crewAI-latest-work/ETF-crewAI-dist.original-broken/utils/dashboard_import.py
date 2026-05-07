"""
公共工具：动态导入 etf_dashboard 模块（避免与 config/ 包名冲突）

config/ 包（含 settings.py）和 etf_dashboard/config.py 名字冲突。
解决方案：加载 etf_dashboard 模块时，临时隐藏 config/ 包。
"""

import sys
import importlib.util
from pathlib import Path

_etf_d = Path(__file__).resolve().parent.parent.parent / "etf_dashboard"

def _load(name):
    fpath = _etf_d / f"{name}.py"
    if not fpath.exists():
        raise ImportError(f"etf_dashboard/{name}.py not found")

    # 临时移除 config 包引用，避免 etf_dashboard 内的 import config 误导入 config/ 包
    saved_config = sys.modules.pop("config", None)
    # 临时将 etf_dashboard 路径插入 sys.path 最前面
    sys.path.insert(0, str(_etf_d))

    try:
        spec = importlib.util.spec_from_file_location(f"etf_dashboard_{name}", str(fpath))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        # 恢复 sys.path
        if sys.path[0] == str(_etf_d):
            sys.path.pop(0)
        # 恢复 config 包引用
        if saved_config is not None:
            sys.modules["config"] = saved_config

dm = _load("data_manager")
dashboard_config = _load("config")
strategy_engine = _load("strategy_engine")
