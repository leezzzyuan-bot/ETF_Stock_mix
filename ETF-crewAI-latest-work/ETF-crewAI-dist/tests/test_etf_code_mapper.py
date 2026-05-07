"""
ETF代码映射器测试用例

测试覆盖场景：
1. 上海交易所代码转换测试
2. 深圳交易所代码转换测试
3. 特殊代码格式测试
4. 错误代码修正测试
5. 边界值测试
"""

import pytest
from backend.utils.etf_code_mapper import (
    ETFCodeMapper,
    ETFCodeErrorHandler,
    convert_etf_code,
    handle_code_error,
    validate_code
)


class TestETFCodeMapper:

    def test_shanghai_exchange_conversion(self):
        assert ETFCodeMapper.convert_to_yahoo('513180.SH') == '151318.SS'
        assert ETFCodeMapper.convert_to_yahoo('515180.SH') == '151518.SS'
        assert ETFCodeMapper.convert_to_yahoo('510300.SH') == '151030.SS'
        assert ETFCodeMapper.convert_to_yahoo('513180') == '151318.SS'
        assert ETFCodeMapper.convert_to_yahoo('515180') == '151518.SS'
        assert ETFCodeMapper.convert_to_yahoo('510300') == '151030.SS'

    def test_shenzhen_exchange_conversion(self):
        assert ETFCodeMapper.convert_to_yahoo('159758.SZ') == '159758.SZ'
        assert ETFCodeMapper.convert_to_yahoo('159995.SZ') == '159995.SZ'
        assert ETFCodeMapper.convert_to_yahoo('159919.SZ') == '159919.SZ'
        assert ETFCodeMapper.convert_to_yahoo('159758') == '159758.SZ'
        assert ETFCodeMapper.convert_to_yahoo('159995') == '159995.SZ'
        assert ETFCodeMapper.convert_to_yahoo('159919') == '159919.SZ'

    def test_special_code_mapping(self):
        assert ETFCodeMapper.convert_to_yahoo('513180.SH') == '151318.SS'
        assert ETFCodeMapper.convert_to_yahoo('510050.SH') == '151005.SS'
        assert ETFCodeMapper.convert_to_yahoo('510100.SH') == '151010.SS'

    def test_code_parsing(self):
        assert ETFCodeMapper.parse_etf_code('513180.SH') == ('513180', 'SH')
        assert ETFCodeMapper.parse_etf_code('159758.SZ') == ('159758', 'SZ')
        assert ETFCodeMapper.parse_etf_code('513180SH') == ('513180', 'SH')
        assert ETFCodeMapper.parse_etf_code('159758SZ') == ('159758', 'SZ')
        assert ETFCodeMapper.parse_etf_code('513180') == ('513180', None)
        assert ETFCodeMapper.parse_etf_code('159758') == ('159758', None)
        assert ETFCodeMapper.parse_etf_code('513180.sh') == ('513180', 'SH')
        assert ETFCodeMapper.parse_etf_code('159758.sz') == ('159758', 'SZ')

    def test_exchange_detection(self):
        assert ETFCodeMapper.detect_exchange('513180') == 'SH'
        assert ETFCodeMapper.detect_exchange('510300') == 'SH'
        assert ETFCodeMapper.detect_exchange('510050') == 'SH'
        assert ETFCodeMapper.detect_exchange('159758') == 'SZ'
        assert ETFCodeMapper.detect_exchange('159995') == 'SZ'
        assert ETFCodeMapper.detect_exchange('159919') == 'SZ'
        assert ETFCodeMapper.detect_exchange('000000') is None
        assert ETFCodeMapper.detect_exchange('600000') is None

    def test_yahoo_code_validation(self):
        assert ETFCodeMapper.validate_yahoo_code('151318.SS') is True
        assert ETFCodeMapper.validate_yahoo_code('151030.SS') is True
        assert ETFCodeMapper.validate_yahoo_code('159758.SZ') is True
        assert ETFCodeMapper.validate_yahoo_code('159995.SZ') is True
        assert ETFCodeMapper.validate_yahoo_code('513180.SH') is False
        assert ETFCodeMapper.validate_yahoo_code('513180') is False
        assert ETFCodeMapper.validate_yahoo_code('151318') is False
        assert ETFCodeMapper.validate_yahoo_code('abc.SS') is False

    def test_code_suggestions(self):
        suggestions = ETFCodeMapper.suggest_codes('513180')
        assert '151318.SS' in suggestions
        assert '513180.SH' in suggestions
        
        suggestions = ETFCodeMapper.suggest_codes('159758')
        assert '159758.SZ' in suggestions
        
        suggestions = ETFCodeMapper.suggest_codes('513180.SH')
        assert '151318.SS' in suggestions

    def test_invalid_code_conversion(self):
        assert ETFCodeMapper.convert_to_yahoo('51318') is None
        assert ETFCodeMapper.convert_to_yahoo('5131800') is None
        assert ETFCodeMapper.convert_to_yahoo('ABC123') is None
        assert ETFCodeMapper.convert_to_yahoo('') is None
        assert ETFCodeMapper.convert_to_yahoo('513180.BJ') is None


class TestETFCodeErrorHandler:

    def test_handle_404_error_standard_conversion(self):
        code, msg = ETFCodeErrorHandler.handle_404_error('513180.SH')
        assert code == '151318.SS'
        assert '代码格式已修正' in msg

    def test_handle_404_error_special_mapping(self):
        code, msg = ETFCodeErrorHandler.handle_404_error('510050.SH')
        assert code == '151005.SS'

    def test_handle_404_error_remove_suffix(self):
        code, msg = ETFCodeErrorHandler.handle_404_error('513180.SH')
        assert code is not None

    def test_handle_404_error_valid_code(self):
        code, msg = ETFCodeErrorHandler.handle_404_error('999999.SH')
        assert code == '199999.SS'

    def test_handle_404_error_invalid_code(self):
        code, msg = ETFCodeErrorHandler.handle_404_error('INVALID')
        assert code is None
        assert '无法找到有效的Yahoo Finance代码映射' in msg

    def test_validate_and_correct(self):
        code, msg = ETFCodeErrorHandler.validate_and_correct('513180.SH')
        assert code == '513180.SH'
        assert '验证通过' in msg
        
        code, msg = ETFCodeErrorHandler.validate_and_correct('513180')
        assert code == '513180.SH'
        assert '自动添加交易所后缀' in msg
        
        code, msg = ETFCodeErrorHandler.validate_and_correct('invalid')
        assert code == 'invalid'
        assert '格式不规范' in msg


class TestConvenienceFunctions:

    def test_convert_etf_code(self):
        assert convert_etf_code('513180') == '151318.SS'
        assert convert_etf_code('159758') == '159758.SZ'

    def test_handle_code_error(self):
        code, msg = handle_code_error('513180.SH')
        assert code == '151318.SS'

    def test_validate_code(self):
        code, msg = validate_code('513180')
        assert code == '513180.SH'


class TestBoundaryCases:

    def test_edge_case_min_code(self):
        assert ETFCodeMapper.convert_to_yahoo('100000') is None
        assert ETFCodeMapper.convert_to_yahoo('500000') == '150000.SS'
        assert ETFCodeMapper.convert_to_yahoo('150000') == '150000.SZ'

    def test_edge_case_max_code(self):
        assert ETFCodeMapper.convert_to_yahoo('599999') == '159999.SS'
        assert ETFCodeMapper.convert_to_yahoo('159999') == '159999.SZ'

    def test_edge_case_empty_string(self):
        assert ETFCodeMapper.convert_to_yahoo('') is None
        assert ETFCodeMapper.convert_to_yahoo('   ') is None

    def test_edge_case_special_characters(self):
        assert ETFCodeMapper.convert_to_yahoo('513180.SH ') == '151318.SS'
        assert ETFCodeMapper.convert_to_yahoo(' 513180.SH') == '151318.SS'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
