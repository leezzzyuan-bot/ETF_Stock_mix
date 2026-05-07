"""
测试配置文件
"""

import os
import sys

# 添加项目根目录到路径
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)
sys.path.insert(0, PROJECT_ROOT)

# 测试数据目录
TEST_DATA_DIR = os.path.join(TEST_DIR, "test_data")
os.makedirs(TEST_DATA_DIR, exist_ok=True)
