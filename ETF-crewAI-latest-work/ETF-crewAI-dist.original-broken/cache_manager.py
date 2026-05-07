"""
SQLite 本地缓存管理器

提供统一的本地数据缓存机制，支持：
1. 数据查询前先检查缓存
2. 数据获取成功后自动写入缓存
3. 支持按日期清理过期缓存
4. 线程安全的数据库操作

数据库表设计：
- etf_data: ETF K线数据、成交量、资金流向
- macro_data: 宏观经济数据（CPI、PPI、非农等）
- search_cache: 搜索结果缓存
- task_cache: 任务执行结果缓存

Usage:
    from data.cache_manager import CacheManager
    
    cache = CacheManager()
    
    # 检查缓存
    data = cache.get_etf_cache('513180', '2024-01-15')
    if data:
        return data
    
    # 获取新数据后写入缓存
    cache.set_etf_cache('513180', '2024-01-15', data_dict)
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any


class CacheManager:
    """SQLite 本地缓存管理器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, db_path: Optional[str] = None):
        """单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, db_path: Optional[str] = None):
        """初始化缓存管理器"""
        if self._initialized:
            return
        
        if db_path is None:
            project_root = Path(__file__).resolve().parent.parent
            self.db_path = str(project_root / "data" / "etf_cache.db")
        else:
            self.db_path = db_path
        
        self._conn = None
        self._lock = threading.Lock()
        self._initialize_database()
        self._initialized = True
    
    @property
    def connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._conn.execute("PRAGMA journal_mode=WAL;")
        return self._conn
    
    def _initialize_database(self):
        """初始化数据库表结构"""
        with self._lock:
            cursor = self.connection.cursor()
            
            # ETF 数据缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS etf_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    etf_code TEXT NOT NULL,
                    data_date TEXT NOT NULL,
                    data_type TEXT NOT NULL,  -- kline, volume, fund_flow
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    UNIQUE(etf_code, data_date, data_type)
                )
            ''')
            
            # 宏观数据缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS macro_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    indicator_code TEXT NOT NULL,  -- cpi, ppi, nonfarm, gdp
                    data_date TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    UNIQUE(indicator_code, data_date)
                )
            ''')
            
            # 搜索结果缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS search_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    UNIQUE(query)
                )
            ''')
            
            # 任务执行结果缓存表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS task_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_name TEXT NOT NULL,
                    inputs TEXT NOT NULL,  -- JSON 序列化的输入参数
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    UNIQUE(task_name, inputs)
                )
            ''')
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_etf_code ON etf_data(etf_code)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_macro_indicator ON macro_data(indicator_code)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_search_query ON search_cache(query)')
            
            self.connection.commit()
    
    def _get_expires_at(self, days: int = 7) -> str:
        """计算过期时间"""
        expires = datetime.now() + timedelta(days=days)
        return expires.strftime("%Y-%m-%d %H:%M:%S")
    
    def _get_current_time(self) -> str:
        """获取当前时间字符串"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def _is_expired(self, expires_at: str) -> bool:
        """检查是否过期"""
        try:
            expire_time = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
            return datetime.now() > expire_time
        except:
            return True
    
    def get_etf_cache(self, etf_code: str, data_date: str, data_type: str = "kline") -> Optional[Dict]:
        """获取 ETF 数据缓存"""
        with self._lock:
            cursor = self.connection.cursor()
            cursor.execute('''
                SELECT data_json, expires_at FROM etf_data
                WHERE etf_code = ? AND data_date = ? AND data_type = ?
            ''', (etf_code, data_date, data_type))
            
            row = cursor.fetchone()
            if row:
                data_json, expires_at = row
                if not self._is_expired(expires_at):
                    try:
                        return json.loads(data_json)
                    except:
                        return None
        return None
    
    def set_etf_cache(self, etf_code: str, data_date: str, data: Dict, 
                      data_type: str = "kline", expires_days: int = 7) -> bool:
        """设置 ETF 数据缓存"""
        try:
            with self._lock:
                cursor = self.connection.cursor()
                data_json = json.dumps(data, ensure_ascii=False)
                created_at = self._get_current_time()
                expires_at = self._get_expires_at(expires_days)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO etf_data
                    (etf_code, data_date, data_type, data_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (etf_code, data_date, data_type, data_json, created_at, expires_at))
                
                self.connection.commit()
                return True
        except Exception as e:
            print(f"设置 ETF 缓存失败: {e}")
            return False
    
    def get_macro_cache(self, indicator_code: str, data_date: str) -> Optional[Dict]:
        """获取宏观数据缓存"""
        with self._lock:
            cursor = self.connection.cursor()
            cursor.execute('''
                SELECT data_json, expires_at FROM macro_data
                WHERE indicator_code = ? AND data_date = ?
            ''', (indicator_code, data_date))
            
            row = cursor.fetchone()
            if row:
                data_json, expires_at = row
                if not self._is_expired(expires_at):
                    try:
                        return json.loads(data_json)
                    except:
                        return None
        return None
    
    def set_macro_cache(self, indicator_code: str, data_date: str, data: Dict, 
                        expires_days: int = 30) -> bool:
        """设置宏观数据缓存"""
        try:
            with self._lock:
                cursor = self.connection.cursor()
                data_json = json.dumps(data, ensure_ascii=False)
                created_at = self._get_current_time()
                expires_at = self._get_expires_at(expires_days)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO macro_data
                    (indicator_code, data_date, data_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (indicator_code, data_date, data_json, created_at, expires_at))
                
                self.connection.commit()
                return True
        except Exception as e:
            print(f"设置宏观数据缓存失败: {e}")
            return False
    
    def get_search_cache(self, query: str) -> Optional[Dict]:
        """获取搜索结果缓存"""
        with self._lock:
            cursor = self.connection.cursor()
            cursor.execute('''
                SELECT data_json, expires_at FROM search_cache
                WHERE query = ?
            ''', (query,))
            
            row = cursor.fetchone()
            if row:
                data_json, expires_at = row
                if not self._is_expired(expires_at):
                    try:
                        return json.loads(data_json)
                    except:
                        return None
        return None
    
    def set_search_cache(self, query: str, data: Dict, expires_days: int = 1) -> bool:
        """设置搜索结果缓存"""
        try:
            with self._lock:
                cursor = self.connection.cursor()
                data_json = json.dumps(data, ensure_ascii=False)
                created_at = self._get_current_time()
                expires_at = self._get_expires_at(expires_days)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO search_cache
                    (query, data_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?)
                ''', (query, data_json, created_at, expires_at))
                
                self.connection.commit()
                return True
        except Exception as e:
            print(f"设置搜索缓存失败: {e}")
            return False
    
    def get_task_cache(self, task_name: str, inputs: Dict) -> Optional[Dict]:
        """获取任务执行结果缓存"""
        inputs_key = json.dumps(inputs, sort_keys=True)
        with self._lock:
            cursor = self.connection.cursor()
            cursor.execute('''
                SELECT result_json, expires_at FROM task_cache
                WHERE task_name = ? AND inputs = ?
            ''', (task_name, inputs_key))
            
            row = cursor.fetchone()
            if row:
                result_json, expires_at = row
                if not self._is_expired(expires_at):
                    try:
                        return json.loads(result_json)
                    except:
                        return None
        return None
    
    def set_task_cache(self, task_name: str, inputs: Dict, result: Dict, 
                       expires_days: int = 1) -> bool:
        """设置任务执行结果缓存"""
        try:
            inputs_key = json.dumps(inputs, sort_keys=True)
            with self._lock:
                cursor = self.connection.cursor()
                result_json = json.dumps(result, ensure_ascii=False)
                created_at = self._get_current_time()
                expires_at = self._get_expires_at(expires_days)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO task_cache
                    (task_name, inputs, result_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (task_name, inputs_key, result_json, created_at, expires_at))
                
                self.connection.commit()
                return True
        except Exception as e:
            print(f"设置任务缓存失败: {e}")
            return False
    
    def clean_expired_cache(self) -> int:
        """清理过期缓存"""
        with self._lock:
            cursor = self.connection.cursor()
            now = self._get_current_time()
            
            # 清理过期的 ETF 数据
            cursor.execute('DELETE FROM etf_data WHERE expires_at < ?', (now,))
            etf_deleted = cursor.rowcount
            
            # 清理过期的宏观数据
            cursor.execute('DELETE FROM macro_data WHERE expires_at < ?', (now,))
            macro_deleted = cursor.rowcount
            
            # 清理过期的搜索缓存
            cursor.execute('DELETE FROM search_cache WHERE expires_at < ?', (now,))
            search_deleted = cursor.rowcount
            
            # 清理过期的任务缓存
            cursor.execute('DELETE FROM task_cache WHERE expires_at < ?', (now,))
            task_deleted = cursor.rowcount
            
            self.connection.commit()
            total_deleted = etf_deleted + macro_deleted + search_deleted + task_deleted
            return total_deleted
    
    def get_cache_stats(self) -> Dict:
        """获取缓存统计信息"""
        with self._lock:
            cursor = self.connection.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM etf_data')
            etf_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM macro_data')
            macro_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM search_cache')
            search_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM task_cache')
            task_count = cursor.fetchone()[0]
            
            return {
                'etf_data_count': etf_count,
                'macro_data_count': macro_count,
                'search_cache_count': search_count,
                'task_cache_count': task_count,
                'total': etf_count + macro_count + search_count + task_count
            }
    
    def close(self):
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None


# 全局缓存管理器实例
cache_manager = CacheManager()


def get_cache_manager() -> CacheManager:
    """获取全局缓存管理器实例"""
    return cache_manager
