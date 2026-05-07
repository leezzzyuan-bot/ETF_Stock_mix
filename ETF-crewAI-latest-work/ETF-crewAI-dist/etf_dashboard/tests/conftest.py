"""
测试配置文件
"""

import os
import sys

# 添加项目根目录到路径
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)
sys.path.insert(0, PROJECT_ROOT)

# Dashboard modules intentionally import `config.py` from etf_dashboard.
# Root-level backend tests may import the application `config` package first,
# so clear that module before collecting dashboard tests.
if "config" in sys.modules:
    del sys.modules["config"]

# 测试数据目录
TEST_DATA_DIR = os.path.join(TEST_DIR, "test_data")
os.makedirs(TEST_DATA_DIR, exist_ok=True)
