"""
数据验证模块测试
"""
import pytest
from data_validator import (
    validate_pmi,
    validate_bond_yield,
    validate_position,
    validate_trade,
    validate_observations,
    validate_all_positions
)


class TestPMIValidation:
    """PMI验证测试"""
    
    def test_pmi_valid(self):
        """测试有效PMI值"""
        result = validate_pmi(51.2)
        assert result["valid"] is True
        assert result["error"] is None
    
    def test_pmi_none(self):
        """测试PMI为空"""
        result = validate_pmi(None)
        assert result["valid"] is False
        assert "不能为空" in result["error"]
    
    def test_pmi_invalid_type(self):
        """测试PMI类型错误"""
        result = validate_pmi("invalid")
        assert result["valid"] is False
        assert "必须为数字" in result["error"]
    
    def test_pmi_out_of_range(self):
        """测试PMI超出范围"""
        result = validate_pmi(150)
        assert result["valid"] is False
        assert "必须在0-100之间" in result["error"]
    
    def test_pmi_boundary_warning(self):
        """测试PMI接近边界值"""
        result = validate_pmi(95)
        assert result["valid"] is True
        assert len(result["warnings"]) == 1


class TestBondYieldValidation:
    """债券收益率验证测试"""
    
    def test_bond_valid(self):
        """测试有效债券收益率"""
        result = validate_bond_yield(4.2, "美债10Y")
        assert result["valid"] is True
    
    def test_bond_negative(self):
        """测试负收益率"""
        result = validate_bond_yield(-0.5, "德国国债")
        assert result["valid"] is True
        assert "负值" in result["warnings"][0]
    
    def test_bond_out_of_range(self):
        """测试收益率超出范围"""
        result = validate_bond_yield(25, "高收益债")
        assert result["valid"] is False
        assert "必须在-5%到20%之间" in result["error"]


class TestPositionValidation:
    """持仓验证测试"""
    
    def test_position_valid(self):
        """测试有效持仓"""
        position = {"shares": 1000, "avg_price": 1.5, "total_cost": 1500}
        result = validate_position(position)
        assert result["valid"] is True
    
    def test_position_missing_fields(self):
        """测试缺少字段"""
        position = {"shares": 1000}
        result = validate_position(position)
        assert result["valid"] is False
        assert "缺少必填字段" in result["error"]
    
    def test_position_inconsistent(self):
        """测试数据不一致"""
        position = {"shares": 1000, "avg_price": 1.5, "total_cost": 1600}
        result = validate_position(position)
        assert result["valid"] is True
        assert "总成本计算不一致" in result["warnings"][0]


class TestTradeValidation:
    """交易验证测试"""
    
    def test_trade_valid_buy(self):
        """测试有效买入交易"""
        trade = {"code": "510050", "direction": "买入", "shares": 100, "price": 2.5}
        result = validate_trade(trade)
        assert result["valid"] is True
    
    def test_trade_valid_sell(self):
        """测试有效卖出交易"""
        trade = {"code": "510050", "direction": "卖出", "shares": 100, "price": 2.5}
        result = validate_trade(trade)
        assert result["valid"] is True
        assert "卖出操作" in result["warnings"][0]
    
    def test_trade_invalid_direction(self):
        """测试无效交易方向"""
        trade = {"code": "510050", "direction": "错误", "shares": 100, "price": 2.5}
        result = validate_trade(trade)
        assert result["valid"] is False
    
    def test_trade_invalid_shares(self):
        """测试无效交易数量"""
        trade = {"code": "510050", "direction": "买入", "shares": -100, "price": 2.5}
        result = validate_trade(trade)
        assert result["valid"] is False


class TestBatchValidation:
    """批量验证测试"""
    
    def test_observations_valid(self):
        """测试有效观测数据"""
        obs = {"pmi_last": 51.2, "us_bond_10y": 4.2, "cn_bond_10y": 1.9}
        result = validate_observations(obs)
        assert result["valid"] is True
    
    def test_observations_invalid(self):
        """测试无效观测数据"""
        obs = {"pmi_last": None, "us_bond_10y": "invalid", "cn_bond_10y": 1.9}
        result = validate_observations(obs)
        assert result["valid"] is False
    
    def test_all_positions_valid(self):
        """测试所有持仓有效"""
        positions = {
            "510050": {"shares": 1000, "avg_price": 2.5, "total_cost": 2500},
            "512000": {"shares": 500, "avg_price": 1.8, "total_cost": 900}
        }
        result = validate_all_positions(positions)
        assert result["valid"] is True