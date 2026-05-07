import pytest
from strategy_engine import classify_indicator
def test_classify_us_bond(): assert classify_indicator("us_bond_10y", 4.5) == (">4.3%", "强压制")
def test_classify_cn_bond(): assert classify_indicator("cn_bond_10y", 1.7) == ("<1.8%", "资产荒")
def test_classify_unknown(): assert classify_indicator("unknown", 5.0) == ("未知", "无数据")
