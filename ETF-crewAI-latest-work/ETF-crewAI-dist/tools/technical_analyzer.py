#!/usr/bin/env python3
"""
技术指标分析工具 - 为CrewAI量化分析师角色设计

功能：
1. 获取ETF过去6个月的历史交易数据
2. 计算MA20、MACD、RSI技术指标
3. 提供清晰的输出格式和错误处理

依赖：yfinance, pandas, numpy

使用示例：
    python technical_analyzer.py SPY
    python technical_analyzer.py 510050.SS
"""

import argparse
import re
import sys
from datetime import datetime

import pandas as pd


class TechnicalAnalyzer:
    """技术指标分析器"""

    def __init__(self):
        self.yf = None
        self._setup_yfinance()

    def _setup_yfinance(self):
        """延迟导入yfinance，避免启动时加载"""
        try:
            import yfinance as yf
            self.yf = yf
            self._yfinance_error = ""
        except ImportError as exc:
            self.yf = None
            self._yfinance_error = str(exc)

    def get_historical_data(self, ticker: str, period: str = "6mo") -> pd.DataFrame:
        """
        获取ETF历史交易数据
        
        Args:
            ticker: ETF代码（如SPY, 510050.SS）
            period: 数据周期，默认6个月
        
        Returns:
            DataFrame包含Open, High, Low, Close, Volume
        
        Raises:
            ValueError: 无效的ETF代码
            ConnectionError: 网络连接问题
            RuntimeError: 数据获取失败
        """
        errors = []

        a_share_code = self._extract_a_share_code(ticker)
        if a_share_code:
            try:
                data = self._get_akshare_data(a_share_code, period)
                if self._has_required_columns(data):
                    return data
            except Exception as exc:
                errors.append(f"AKShare: {exc}")

        if self.yf is None:
            errors.append(f"yfinance 未安装: {self._yfinance_error or 'pip install yfinance'}")
        else:
            yf_tickers = self._yfinance_candidates(ticker, a_share_code)
            for yf_ticker in yf_tickers:
                try:
                    data = self.yf.download(
                        yf_ticker,
                        period=period,
                        progress=False,
                        auto_adjust=False,
                        threads=False,
                    )
                    data = self._flatten_yfinance_columns(data)
                    if data is not None and not data.empty and self._has_required_columns(data):
                        return data
                    errors.append(f"yfinance {yf_ticker}: 空数据")
                except Exception as exc:
                    errors.append(f"yfinance {yf_ticker}: {exc}")

        raise RuntimeError("；".join(errors) if errors else f"未找到 {ticker} 的数据")

    def _extract_a_share_code(self, ticker: str) -> str | None:
        match = re.search(r"\b(\d{6})\b", ticker)
        return match.group(1) if match else None

    def _yfinance_candidates(self, ticker: str, a_share_code: str | None) -> list[str]:
        clean = ticker.strip()
        if not a_share_code:
            return [clean]
        suffix = ".SZ" if a_share_code.startswith(("15", "16", "18")) else ".SS"
        return [f"{a_share_code}{suffix}", clean]

    def _get_akshare_data(self, etf_code: str, period: str) -> pd.DataFrame:
        import akshare as ak

        raw = ak.fund_etf_hist_em(symbol=etf_code, adjust="qfq")
        if raw is None or raw.empty:
            raise ValueError("AKShare 返回空数据")

        column_map = {
            "日期": "Date",
            "开盘": "Open",
            "开盘价": "Open",
            "收盘": "Close",
            "收盘价": "Close",
            "最高": "High",
            "最高价": "High",
            "最低": "Low",
            "最低价": "Low",
            "成交量": "Volume",
        }
        data = raw.rename(columns={k: v for k, v in column_map.items() if k in raw.columns}).copy()
        if "Date" in data.columns:
            data["Date"] = pd.to_datetime(data["Date"])
            data = data.set_index("Date")
        data = data.sort_index()
        data = self._filter_period(data, period)

        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col in data.columns:
                data[col] = pd.to_numeric(data[col], errors="coerce")
        data = data.dropna(subset=["Open", "High", "Low", "Close"])
        if data.empty:
            raise ValueError("AKShare 行情字段为空")
        return data

    def _filter_period(self, data: pd.DataFrame, period: str) -> pd.DataFrame:
        period_days = {
            "1mo": 31,
            "3mo": 93,
            "6mo": 186,
            "1y": 366,
            "2y": 732,
        }
        days = period_days.get(period)
        if days is None or data.empty:
            return data
        cutoff = data.index.max() - pd.Timedelta(days=days)
        return data[data.index >= cutoff]

    def _flatten_yfinance_columns(self, data: pd.DataFrame) -> pd.DataFrame:
        if data is None or data.empty:
            return data
        if isinstance(data.columns, pd.MultiIndex):
            data = data.copy()
            data.columns = data.columns.get_level_values(0)
        return data

    def _has_required_columns(self, data: pd.DataFrame | None) -> bool:
        if data is None or data.empty:
            return False
        required_columns = ["Open", "High", "Low", "Close", "Volume"]
        return all(col in data.columns and not data[col].dropna().empty for col in required_columns)

    def calculate_ma20(self, data: pd.DataFrame) -> float:
        """
        计算20日移动平均线
        
        Args:
            data: 包含Close列的DataFrame
        
        Returns:
            当前MA20值
        """
        if 'Close' not in data.columns:
            raise ValueError("数据缺少Close列")
        
        # 使用pandas的rolling计算
        ma20 = data['Close'].rolling(window=20).mean()
        if len(ma20) >= 20:
            ma20_value = ma20.iloc[-1]
            if isinstance(ma20_value, pd.Series):
                ma20_value = ma20_value.values[0]
            return round(float(ma20_value), 2)
        return None

    def calculate_macd(self, data: pd.DataFrame, fast_period: int = 12, 
                       slow_period: int = 26, signal_period: int = 9) -> dict:
        """
        计算MACD指标
        
        Args:
            data: 包含Close列的DataFrame
            fast_period: 快速EMA周期，默认12
            slow_period: 慢速EMA周期，默认26
            signal_period: 信号线周期，默认9
        
        Returns:
            dict包含macd_line, signal_line, histogram
        """
        if 'Close' not in data.columns:
            raise ValueError("数据缺少Close列")
        
        # 计算EMA
        ema_fast = data['Close'].ewm(span=fast_period, adjust=False).mean()
        ema_slow = data['Close'].ewm(span=slow_period, adjust=False).mean()
        
        # MACD线 = 快速EMA - 慢速EMA
        macd_line = ema_fast - ema_slow
        
        # 信号线 = MACD线的EMA
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        
        # 柱状线 = MACD线 - 信号线
        histogram = macd_line - signal_line
        
        # 确保返回标量值
        def _to_scalar(val):
            if isinstance(val, pd.Series):
                val = val.values[0]
            return round(float(val), 4)
        
        return {
            'macd_line': _to_scalar(macd_line.iloc[-1]),
            'signal_line': _to_scalar(signal_line.iloc[-1]),
            'histogram': _to_scalar(histogram.iloc[-1])
        }

    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> float:
        """
        计算相对强弱指数(RSI)
        
        Args:
            data: 包含Close列的DataFrame
            period: RSI周期，默认14
        
        Returns:
            当前RSI值（0-100）
        """
        if 'Close' not in data.columns:
            raise ValueError("数据缺少Close列")
        
        # 计算价格变化
        delta = data['Close'].diff()
        
        # 分离上涨和下跌
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        # 计算平均上涨和平均下跌
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        # 计算RS和RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        if len(rsi) >= period:
            rsi_value = rsi.iloc[-1]
            if isinstance(rsi_value, pd.Series):
                rsi_value = rsi_value.values[0]
            return round(float(rsi_value), 2)
        return None

    def analyze(self, ticker: str, period: str = "6mo") -> dict:
        """
        综合分析ETF技术指标
        
        Args:
            ticker: ETF代码
        
        Returns:
            dict包含所有技术指标结果
        """
        try:
            # 获取数据
            data = self.get_historical_data(ticker, period=period)
            
            # 获取最新收盘价（确保返回标量值）
            latest_close = data['Close'].iloc[-1]
            if isinstance(latest_close, pd.Series):
                latest_close = latest_close.values[0]
            latest_close = round(float(latest_close), 2)
            
            # 计算指标
            result = {
                'ticker': ticker,
                'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'data_points': len(data),
                'period': period,
                'latest_close': latest_close,
                'ma20': self.calculate_ma20(data),
                'macd': self.calculate_macd(data),
                'rsi': self.calculate_rsi(data),
                'success': True,
                'error': None
            }
            
            return result
        
        except Exception as e:
            return {
                'ticker': ticker,
                'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'period': period,
                'success': False,
                'error': str(e)
            }

    def print_analysis(self, result: dict):
        """
        格式化输出分析结果
        
        Args:
            result: analyze方法返回的结果字典
        """
        print("=" * 50)
        print(f"技术指标分析报告")
        print("=" * 50)
        
        if not result['success']:
            print(f"❌ 分析失败")
            print(f"   错误信息: {result['error']}")
            print("=" * 50)
            return
        
        print(f"📈 ETF代码: {result['ticker']}")
        print(f"📅 分析时间: {result['analysis_date']}")
        print(f"📊 数据点数: {result['data_points']}")
        print(f"💰 最新收盘价: ${result['latest_close']}")
        print()
        
        print("--- 移动平均线(MA20) ---")
        ma20 = result['ma20']
        if ma20 is not None:
            print(f"   MA20: ${ma20}")
            # 判断均线方向
            price_position = "在均线上方" if result['latest_close'] > ma20 else "在均线下方"
            print(f"   当前价格{price_position}")
        else:
            print(f"   数据不足，无法计算MA20")
        print()
        
        print("--- MACD指标 ---")
        macd = result['macd']
        print(f"   MACD线: {macd['macd_line']}")
        print(f"   信号线: {macd['signal_line']}")
        print(f"   柱状线: {macd['histogram']}")
        # 判断MACD状态
        if macd['macd_line'] > macd['signal_line']:
            print(f"   状态: 🟢 MACD金叉")
        else:
            print(f"   状态: 🔴 MACD死叉")
        print()
        
        print("--- 相对强弱指数(RSI) ---")
        rsi = result['rsi']
        if rsi is not None:
            print(f"   RSI(14): {rsi}")
            # RSI状态判断
            if rsi >= 70:
                print(f"   状态: 🔴 超买区域 (≥70)")
            elif rsi <= 30:
                print(f"   状态: 🟢 超卖区域 (≤30)")
            else:
                print(f"   状态: ⚪ 正常区域 (30-70)")
        else:
            print(f"   数据不足，无法计算RSI")
        print()
        
        print("=" * 50)
        print("⚠️  提示: 技术指标仅供参考，不构成投资建议")
        print("=" * 50)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='ETF技术指标分析工具')
    parser.add_argument('ticker', type=str, help='ETF代码（如SPY, 510050.SS）')
    parser.add_argument('--period', type=str, default='6mo', 
                        help='数据周期（如1mo, 3mo, 6mo, 1y）')
    
    args = parser.parse_args()
    
    try:
        analyzer = TechnicalAnalyzer()
        result = analyzer.analyze(args.ticker, period=args.period)
        analyzer.print_analysis(result)
        
        if not result['success']:
            sys.exit(1)
    
    except ImportError as e:
        print(f"❌ 缺少依赖库: {e}")
        print("请安装依赖: pip install yfinance pandas numpy")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 程序运行出错: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
