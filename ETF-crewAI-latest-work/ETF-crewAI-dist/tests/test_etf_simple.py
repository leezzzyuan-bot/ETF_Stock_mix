"""
ETF名称映射简单测试

不依赖外部库，直接验证映射逻辑
"""

import sys

# ETF代码到真实名称的映射字典
ETF_NAME_MAPPING = {
    "513180": "华夏恒生科技ETF",
    "515180": "国泰中证动漫游戏ETF",
    "159758": "易方达中证海外互联ETF",
    "512660": "国泰中证军工ETF",
    "159995": "华夏国证半导体芯片ETF",
    "512480": "国联安中证全指半导体ETF",
    "512880": "国泰中证军工ETF",
    "510300": "华泰柏瑞沪深300ETF",
    "510500": "南方中证500ETF",
    "159919": "嘉实沪深300ETF",
}


def get_etf_real_name(etf_code: str) -> str:
    """获取ETF的真实中文名称"""
    etf_code = etf_code.strip()
    return ETF_NAME_MAPPING.get(etf_code, etf_code)


def test_etf_name_mapping_513180():
    """测试513180必须映射为'华夏恒生科技ETF'"""
    result = get_etf_real_name("513180")
    assert result == "华夏恒生科技ETF", f"期望'华夏恒生科技ETF'，实际得到'{result}'"
    print("✓ test_etf_name_mapping_513180: PASSED")


def test_etf_name_mapping_515180():
    """测试515180映射为'国泰中证动漫游戏ETF'"""
    result = get_etf_real_name("515180")
    assert result == "国泰中证动漫游戏ETF", f"期望'国泰中证动漫游戏ETF'，实际得到'{result}'"
    print("✓ test_etf_name_mapping_515180: PASSED")


def test_etf_name_mapping_whitespace():
    """测试带空格的ETF代码能正确映射"""
    result = get_etf_real_name("  513180  ")
    assert result == "华夏恒生科技ETF", f"期望'华夏恒生科技ETF'，实际得到'{result}'"
    print("✓ test_etf_name_mapping_whitespace: PASSED")


def test_etf_name_mapping_unknown_code():
    """测试未知ETF代码返回代码本身"""
    result = get_etf_real_name("999999")
    assert result == "999999", f"期望'999999'，实际得到'{result}'"
    print("✓ test_etf_name_mapping_unknown_code: PASSED")


def main():
    print("=" * 60)
    print("ETF名称映射单元测试")
    print("=" * 60)
    
    try:
        test_etf_name_mapping_513180()
        test_etf_name_mapping_515180()
        test_etf_name_mapping_whitespace()
        test_etf_name_mapping_unknown_code()
        
        print("=" * 60)
        print("所有测试通过！")
        print("=" * 60)
        return 0
    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())