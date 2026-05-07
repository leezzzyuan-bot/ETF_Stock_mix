"""
交易确认机制测试
"""
import pytest
from data_manager import (
    preview_trade,
    confirm_and_execute_trade,
    load_positions,
    init_position
)


class TestTradePreview:
    """交易预览测试"""
    
    def test_preview_buy(self):
        """测试买入预览"""
        init_position("510050", 0, 0)
        result = preview_trade("510050", "买入", 1000, 2.5)
        assert result["valid"] is True
        assert result["direction"] == "买入"
        assert result["change_type"] == "增加"
        assert result["after"]["shares"] == 1000
        assert result["after"]["avg_price"] == 2.5
    
    def test_preview_sell(self):
        """测试卖出预览"""
        # 先初始化持仓
        init_position("510050", 2000, 2.5)
        
        result = preview_trade("510050", "卖出", 500, 2.6)
        assert result["valid"] is True
        assert result["direction"] == "卖出"
        assert result["change_type"] == "减少"
        assert result["after"]["shares"] == 1500
        assert result["after"]["avg_price"] == 2.5  # 减仓不改变均价
    
    def test_preview_sell_exceeds_position(self):
        """测试卖出数量超过持仓"""
        result = preview_trade("510050", "卖出", 9999, 2.5)
        assert result["valid"] is False
        assert "超过持仓数量" in result["error"]
    
    def test_preview_invalid_shares(self):
        """测试无效交易数量"""
        result = preview_trade("510050", "买入", -100, 2.5)
        # preview不做数量验证，execute_trade才做
        assert result["valid"] is True


class TestTradeExecution:
    """交易执行测试"""
    
    def test_execute_buy(self):
        """测试执行买入"""
        # 清理持仓
        init_position("510050", 0, 0)
        
        result = confirm_and_execute_trade("510050", "买入", 500, 3.0)
        assert result["success"] is True
        assert "交易成功" in result["message"]
        
        positions = load_positions()
        pos = positions.get("510050")
        assert pos["shares"] == 500
        assert pos["avg_price"] == 3.0
    
    def test_execute_sell(self):
        """测试执行卖出"""
        init_position("510050", 1000, 3.0)
        
        result = confirm_and_execute_trade("510050", "卖出", 300, 3.2)
        assert result["success"] is True
        
        positions = load_positions()
        pos = positions.get("510050")
        assert pos["shares"] == 700
        assert pos["avg_price"] == 3.0  # 均价不变
    
    def test_execute_invalid_shares(self):
        """测试无效数量"""
        result = confirm_and_execute_trade("510050", "买入", 0, 2.5)
        assert result["success"] is False
        assert "交易数量必须大于0" in result["error"]
    
    def test_execute_invalid_price(self):
        """测试无效价格"""
        result = confirm_and_execute_trade("510050", "买入", 100, 0)
        assert result["success"] is False
        assert "交易价格必须大于0" in result["error"]