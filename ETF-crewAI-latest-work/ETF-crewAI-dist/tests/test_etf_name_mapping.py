"""
ETF名称映射单元测试

验证ETF代码到真实名称的映射准确性，特别是513180必须映射为"华夏恒生科技ETF"
"""

import sys
import os

# 添加项目路径到sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.crew_runner import get_etf_real_name, ETF_NAME_MAPPING


def run_tests():
    """运行所有测试"""
    tests = [
        ("test_etf_name_mapping_513180", test_etf_name_mapping_513180),
        ("test_etf_name_mapping_515180", test_etf_name_mapping_515180),
        ("test_etf_name_mapping_159758", test_etf_name_mapping_159758),
        ("test_etf_name_mapping_whitespace", test_etf_name_mapping_whitespace),
        ("test_etf_name_mapping_unknown_code", test_etf_name_mapping_unknown_code),
        ("test_etf_name_mapping_empty_string", test_etf_name_mapping_empty_string),
        ("test_all_mappings_are_non_empty", test_all_mappings_are_non_empty),
        ("test_mapping_contains_required_entries", test_mapping_contains_required_entries),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            print(f"✓ {test_name}: PASSED")
            passed += 1
        except AssertionError as e:
            print(f"✗ {test_name}: FAILED - {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test_name}: ERROR - {e}")
            failed += 1
    
    print(f"\n{'='*50}")
    print(f"测试结果: {passed} 个通过, {failed} 个失败")
    print(f"{'='*50}")
    
    return failed == 0


def test_etf_name_mapping_513180():
    """测试513180必须映射为'华夏恒生科技ETF'"""
    result = get_etf_real_name("513180")
    assert result == "华夏恒生科技ETF", f"期望'华夏恒生科技ETF'，实际得到'{result}'"


def test_etf_name_mapping_515180():
    """测试515180映射为'中证红利ETF'"""
    result = get_etf_real_name("515180")
    assert result == "中证红利ETF", f"期望'中证红利ETF'，实际得到'{result}'"


def test_etf_name_mapping_159758():
    """测试159758映射为'中证红利质量ETF'"""
    result = get_etf_real_name("159758")
    assert result == "中证红利质量ETF", f"期望'中证红利质量ETF'，实际得到'{result}'"


def test_etf_name_mapping_whitespace():
    """测试带空格的ETF代码能正确映射"""
    result = get_etf_real_name("  513180  ")
    assert result == "华夏恒生科技ETF", f"期望'华夏恒生科技ETF'，实际得到'{result}'"


def test_etf_name_mapping_unknown_code():
    """测试未知ETF代码返回代码本身"""
    result = get_etf_real_name("999999")
    assert result == "999999", f"期望'999999'，实际得到'{result}'"


def test_etf_name_mapping_empty_string():
    """测试空字符串返回空字符串"""
    result = get_etf_real_name("")
    assert result == "", f"期望空字符串，实际得到'{result}'"


def test_all_mappings_are_non_empty():
    """测试所有映射值都不为空"""
    for code, name in ETF_NAME_MAPPING.items():
        assert name.strip() != "", f"ETF代码{code}的映射名称为空"


def test_mapping_contains_required_entries():
    """测试映射字典包含必要的ETF代码"""
    required_codes = ["513180", "515180", "159758"]
    for code in required_codes:
        assert code in ETF_NAME_MAPPING, f"映射字典缺少必要的ETF代码: {code}"


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)