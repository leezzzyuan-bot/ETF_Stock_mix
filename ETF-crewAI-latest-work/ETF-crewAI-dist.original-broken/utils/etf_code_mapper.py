"""
A股ETF代码与Yahoo Finance代码映射模块

核心功能：
1. 建立标准化的代码映射规则体系
2. 自动转换A股ETF代码为Yahoo Finance格式
3. 多层次错误处理与自动修正机制

映射规则说明：
- 上海证券交易所(SH)：标准代码6位数字，Yahoo Finance格式为"1" + 前5位 + ".SS"
  示例：513180.SH → 151318.SS
- 深圳证券交易所(SZ)：标准代码6位数字，Yahoo Finance格式为代码 + ".SZ"
  示例：159758.SZ → 159758.SZ

特殊情况：
- 部分ETF可能使用不同的映射规则，需要维护特殊映射表
- 当自动转换失败时，尝试特殊映射表查找
"""

import logging
import re
from typing import Optional, Tuple, Dict, List

logger = logging.getLogger(__name__)

EXCHANGE_SUFFIX_MAP = {
    'SH': 'SS',
    'SZ': 'SZ',
}

SPECIAL_CODE_MAPPING = {
    '513180.SH': '151318.SS',
    '513180': '151318.SS',
    '515180.SH': '151518.SS',
    '515180': '151518.SS',
    '159758.SZ': '159758.SZ',
    '159758': '159758.SZ',
    '512660.SH': '151266.SS',
    '512660': '151266.SS',
    '159995.SZ': '159995.SZ',
    '159995': '159995.SZ',
    '512480.SH': '151248.SS',
    '512480': '151248.SS',
    '510300.SH': '151030.SS',
    '510300': '151030.SS',
    '510500.SH': '151050.SS',
    '510500': '151050.SS',
    '159919.SZ': '159919.SZ',
    '159919': '159919.SZ',
    '510330.SH': '151033.SS',
    '510330': '151033.SS',
    '510310.SH': '151031.SS',
    '510310': '151031.SS',
    '510360.SH': '151036.SS',
    '510360': '151036.SS',
    '510050.SH': '151005.SS',
    '510050': '151005.SS',
    '510100.SH': '151010.SS',
    '510100': '151010.SS',
}


class ETFCodeMapper:

    @staticmethod
    def parse_etf_code(code: str) -> Tuple[str, Optional[str]]:
        code = code.strip()
        pattern = r'^(\d{6})\.?(SH|SZ)$'
        match = re.match(pattern, code, re.IGNORECASE)
        if match:
            return match.group(1), match.group(2).upper()
        if code.isdigit() and len(code) == 6:
            return code, None
        return code, None

    @staticmethod
    def detect_exchange(code: str) -> Optional[str]:
        if len(code) == 6 and code.isdigit():
            if code.startswith('5'):
                return 'SH'
            elif code.startswith('15'):
                return 'SZ'
        return None

    @staticmethod
    def convert_to_yahoo(code: str) -> Optional[str]:
        if code in SPECIAL_CODE_MAPPING:
            result = SPECIAL_CODE_MAPPING[code]
            logger.debug(f"使用特殊映射表转换: {code} → {result}")
            return result
        
        code_body, exchange = ETFCodeMapper.parse_etf_code(code)
        
        if exchange is None:
            exchange = ETFCodeMapper.detect_exchange(code_body)
            if exchange is None:
                logger.warning(f"无法确定交易所，代码: {code}")
                return None
        
        if len(code_body) != 6 or not code_body.isdigit():
            logger.error(f"无效的ETF代码格式: {code}")
            return None
        
        try:
            if exchange == 'SH':
                yahoo_code = f"1{code_body[:5]}.SS"
            elif exchange == 'SZ':
                yahoo_code = f"{code_body}.SZ"
            else:
                logger.error(f"不支持的交易所: {exchange}")
                return None
            
            logger.debug(f"代码转换成功: {code} → {yahoo_code}")
            return yahoo_code
        
        except Exception as e:
            logger.error(f"代码转换失败: {code}, 错误: {e}")
            return None

    @staticmethod
    def validate_yahoo_code(code: str) -> bool:
        sh_pattern = r'^1\d{5}\.SS$'
        sz_pattern = r'^\d{6}\.SZ$'
        return bool(re.match(sh_pattern, code)) or bool(re.match(sz_pattern, code))

    @staticmethod
    def suggest_codes(code: str) -> List[str]:
        suggestions = []
        
        code_body, exchange = ETFCodeMapper.parse_etf_code(code)
        
        if len(code_body) == 6 and code_body.isdigit():
            sh_suggestion = f"1{code_body[:5]}.SS"
            suggestions.append(sh_suggestion)
            
            sz_suggestion = f"{code_body}.SZ"
            if sz_suggestion != sh_suggestion:
                suggestions.append(sz_suggestion)
            
            if exchange is None:
                if code_body.startswith('5'):
                    suggestions.append(f"{code_body}.SH")
                elif code_body.startswith('15'):
                    suggestions.append(f"{code_body}.SZ")
        
        return suggestions

    @staticmethod
    def get_all_special_mappings() -> Dict[str, str]:
        return SPECIAL_CODE_MAPPING.copy()

    @staticmethod
    def add_special_mapping(original_code: str, yahoo_code: str) -> None:
        SPECIAL_CODE_MAPPING[original_code] = yahoo_code
        logger.info(f"添加特殊映射: {original_code} → {yahoo_code}")


class ETFCodeErrorHandler:

    @staticmethod
    def handle_404_error(original_code: str) -> Tuple[Optional[str], str]:
        logger.warning(f"Yahoo Finance返回404错误，原始代码: {original_code}")
        
        converted = ETFCodeMapper.convert_to_yahoo(original_code)
        if converted and converted != original_code:
            logger.info(f"尝试使用标准转换: {original_code} → {converted}")
            return converted, f"代码格式已修正: {original_code} → {converted}"
        
        if original_code in SPECIAL_CODE_MAPPING:
            special_code = SPECIAL_CODE_MAPPING[original_code]
            logger.info(f"尝试使用特殊映射: {original_code} → {special_code}")
            return special_code, f"使用特殊映射: {original_code} → {special_code}"
        
        code_body, _ = ETFCodeMapper.parse_etf_code(original_code)
        if code_body != original_code:
            converted_no_suffix = ETFCodeMapper.convert_to_yahoo(code_body)
            if converted_no_suffix:
                logger.info(f"移除后缀后转换: {original_code} → {code_body} → {converted_no_suffix}")
                return converted_no_suffix, f"移除交易所后缀后转换: {original_code} → {converted_no_suffix}"
        
        return None, f"无法找到有效的Yahoo Finance代码映射。可能的正确代码: {', '.join(ETFCodeMapper.suggest_codes(original_code))}"

    @staticmethod
    def validate_and_correct(code: str) -> Tuple[str, str]:
        code_body, exchange = ETFCodeMapper.parse_etf_code(code)
        
        if len(code_body) != 6 or not code_body.isdigit():
            return code, f"警告: 代码格式不规范 ({code})"
        
        if exchange is None:
            detected_exchange = ETFCodeMapper.detect_exchange(code_body)
            if detected_exchange:
                corrected = f"{code_body}.{detected_exchange}"
                return corrected, f"自动添加交易所后缀: {code} → {corrected}"
        
        return code, "代码格式验证通过"


def convert_etf_code(code: str) -> Optional[str]:
    return ETFCodeMapper.convert_to_yahoo(code)


def handle_code_error(original_code: str) -> Tuple[Optional[str], str]:
    return ETFCodeErrorHandler.handle_404_error(original_code)


def validate_code(code: str) -> Tuple[str, str]:
    return ETFCodeErrorHandler.validate_and_correct(code)
