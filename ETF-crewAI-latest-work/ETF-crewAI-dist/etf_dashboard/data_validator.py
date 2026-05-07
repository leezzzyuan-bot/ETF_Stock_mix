"""
数据验证模块 - 提供统一的数据验证接口

功能特性：
1. 支持PMI、债券收益率等核心宏观指标的验证
2. 支持持仓数据和交易数据的验证
3. 统一返回结构，便于错误处理
4. 提供批量验证接口
"""

class ValidationError(Exception):
    """验证异常类"""
    pass


def _result(valid=True, error=None, warnings=None):
    """统一返回结构"""
    return {
        "valid": valid,
        "error": error,
        "warnings": warnings or []
    }


def validate_pmi(value):
    """验证PMI值（范围0-100）
    
    Args:
        value: PMI值（数字或字符串）
    
    Returns:
        dict: {"valid": bool, "error": str or None, "warnings": list}
    """
    if value is None:
        return _result(False, "PMI值不能为空")
    
    try:
        val = float(value)
    except (TypeError, ValueError):
        return _result(False, f"PMI值必须为数字，当前值: {value}")
    
    if val < 0 or val > 100:
        return _result(False, f"PMI值必须在0-100之间，当前值: {val}")
    
    # 添加警告：接近边界值
    warnings = []
    if val < 10 or val > 90:
        warnings.append(f"PMI值({val})接近边界，建议核实数据来源")
    
    return _result(True, warnings=warnings)


def validate_bond_yield(value, field_name="债券收益率"):
    """验证债券收益率（范围-5%到20%）
    
    Args:
        value: 收益率值（数字或字符串）
        field_name: 字段名称，用于错误提示
    
    Returns:
        dict: {"valid": bool, "error": str or None, "warnings": list}
    """
    if value is None:
        return _result(False, f"{field_name}不能为空")
    
    try:
        val = float(value)
    except (TypeError, ValueError):
        return _result(False, f"{field_name}必须为数字，当前值: {value}")
    
    if val < -5 or val > 20:
        return _result(False, f"{field_name}必须在-5%到20%之间，当前值: {val}")
    
    warnings = []
    if val < 0:
        warnings.append(f"{field_name}为负值({val}%)，请确认数据正确性")
    elif val > 15:
        warnings.append(f"{field_name}较高({val}%)，可能影响权益资产估值")
    
    return _result(True, warnings=warnings)


def validate_position(position):
    """验证持仓数据
    
    Args:
        position: 持仓字典
    
    Returns:
        dict: {"valid": bool, "error": str or None, "warnings": list}
    """
    if not isinstance(position, dict):
        return _result(False, "持仓数据必须为字典类型")
    
    required_fields = ["shares", "avg_price", "total_cost"]
    missing_fields = [f for f in required_fields if f not in position]
    if missing_fields:
        return _result(False, f"缺少必填字段: {', '.join(missing_fields)}")
    
    # 验证字段类型
    try:
        shares = float(position["shares"])
        avg_price = float(position["avg_price"])
        total_cost = float(position["total_cost"])
    except (TypeError, ValueError):
        return _result(False, "持仓字段类型错误，shares/avg_price/total_cost必须为数字")
    
    # 验证逻辑一致性
    warnings = []
    if shares > 0 and avg_price > 0:
        calculated_cost = shares * avg_price
        if abs(calculated_cost - total_cost) / max(total_cost, 0.0001) > 0.001:
            warnings.append(f"总成本计算不一致: 份额×均价={calculated_cost:.2f} ≠ 总成本={total_cost:.2f}")
    
    if shares < 0:
        warnings.append("持仓份额为负数，请检查数据")
    
    return _result(True, warnings=warnings)


def validate_trade(trade):
    """验证交易数据
    
    Args:
        trade: 交易字典
    
    Returns:
        dict: {"valid": bool, "error": str or None, "warnings": list}
    """
    if not isinstance(trade, dict):
        return _result(False, "交易数据必须为字典类型")
    
    required_fields = ["code", "direction", "shares", "price"]
    missing_fields = [f for f in required_fields if f not in trade]
    if missing_fields:
        return _result(False, f"缺少必填字段: {', '.join(missing_fields)}")
    
    valid_directions = {"买入", "加仓", "定投", "卖出", "减仓", "斩仓"}
    if trade.get("direction") not in valid_directions:
        return _result(False, f"交易方向必须为: {', '.join(valid_directions)}")
    
    try:
        shares = int(trade["shares"])
        price = float(trade["price"])
    except (TypeError, ValueError):
        return _result(False, "shares必须为整数，price必须为数字")
    
    warnings = []
    if shares <= 0:
        warnings.append("交易数量必须大于0")
    
    if price <= 0:
        warnings.append("交易价格必须大于0")
    
    if trade.get("direction") in {"卖出", "减仓", "斩仓"}:
        warnings.append("请注意：这是卖出操作，请确认持仓充足")
    
    if shares <= 0 or price <= 0:
        return _result(False, "; ".join(warnings))
    
    return _result(True, warnings=warnings)


def validate_observations(observations):
    """批量验证所有观测数据
    
    Args:
        observations: 观测数据字典
    
    Returns:
        dict: {"valid": bool, "errors": list}
    """
    errors = []
    
    # 验证PMI
    pmi = observations.get("pmi") or observations.get("pmi_last")
    pmi_result = validate_pmi(pmi)
    if not pmi_result["valid"]:
        errors.append(f"PMI: {pmi_result['error']}")
    
    # 验证美债收益率
    us_bond = observations.get("us_bond_10y")
    us_result = validate_bond_yield(us_bond, "美债10Y收益率")
    if not us_result["valid"]:
        errors.append(f"美债10Y: {us_result['error']}")
    
    # 验证中债收益率
    cn_bond = observations.get("cn_bond_10y")
    cn_result = validate_bond_yield(cn_bond, "中债10Y收益率")
    if not cn_result["valid"]:
        errors.append(f"中债10Y: {cn_result['error']}")
    
    if errors:
        return _result(False, error="; ".join(errors), warnings=errors)
    
    return _result(True)


def validate_all_positions(positions):
    """批量验证所有持仓数据
    
    Args:
        positions: 持仓字典（key=ETF代码，value=持仓数据）
    
    Returns:
        dict: {"valid": bool, "errors": dict, "warnings": dict}
    """
    errors = {}
    warnings = {}
    
    for code, position in positions.items():
        result = validate_position(position)
        if not result["valid"]:
            errors[code] = result["error"]
        if result["warnings"]:
            warnings[code] = result["warnings"]
    
    if errors:
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    return {"valid": True, "errors": {}, "warnings": warnings}