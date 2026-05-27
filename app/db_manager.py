"""
数据库连接管理器
提供统一的数据库连接管理和连接池功能
"""
import pymysql
import threading
import time
from flask import current_app
from app.logger import log_error, log_info, log_debug, log_warning


class ConnectionPool:
    """
    数据库连接池管理器
    提供线程安全的连接池实现
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        """单例模式"""
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance
    
    def __init__(self):
        """初始化连接池"""
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self._pool = {}
        self._lock = threading.Lock()
        self._max_connections = 10
        self._max_idle_time = 300  # 5分钟
        self._connection_timeout = 10
        self._initialized = True
    
    def _get_connection_key(self, db_config):
        """生成连接标识键"""
        if db_config:
            return f"{db_config.get('host', '')}:{db_config.get('port', '')}:{db_config.get('database', '')}"
        return "app_global"
    
    def _create_connection(self, db_config=None):
        """创建新的数据库连接"""
        try:
            if db_config:
                port = db_config.get('port', 3306)
                if isinstance(port, str):
                    port = int(port)
                
                required_keys = ['host', 'user', 'password', 'database']
                for key in required_keys:
                    if key not in db_config:
                        log_error(f"缺少必需的数据库配置: {key}")
                        return None
                
                conn = pymysql.connect(
                    host=db_config['host'],
                    user=db_config['user'],
                    password=db_config['password'],
                    database=db_config['database'],
                    port=port,
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=True,
                    connect_timeout=self._connection_timeout,
                    read_timeout=30,
                    write_timeout=30
                )
            elif hasattr(current_app, 'mysql') and current_app.mysql:
                conn = current_app.mysql
            else:
                log_error("没有可用的数据库配置")
                return None
            
            conn.ping(reconnect=True)
            log_debug(f"创建新数据库连接成功")
            return conn
        
        except Exception as e:
            log_error(f"创建数据库连接失败: {e}")
            return None
    
    def _test_connection(self, conn):
        """测试连接是否有效"""
        if not conn:
            return False
        
        try:
            conn.ping(reconnect=False)
            return True
        except Exception:
            return False
    
    def get_connection(self, db_config=None):
        """
        获取数据库连接
        
        Args:
            db_config: 数据库配置字典，包含 host, port, user, password, database
            
        Returns:
            pymysql连接对象，如果获取失败返回None
        """
        connection_key = self._get_connection_key(db_config)
        
        with self._lock:
            # 检查连接池中是否有可用连接
            if connection_key in self._pool:
                conn_info = self._pool[connection_key]
                
                # 检查连接是否有效且未超时
                if self._test_connection(conn_info['connection']):
                    # 检查是否超时
                    if time.time() - conn_info['last_used'] <= self._max_idle_time:
                        conn_info['last_used'] = time.time()
                        return conn_info['connection']
                    else:
                        # 连接超时，关闭并移除
                        try:
                            conn_info['connection'].close()
                        except Exception as e:
                            log_error(f"关闭超时连接失败: {e}")
                        del self._pool[connection_key]
                
                else:
                    # 连接无效，移除
                    try:
                        conn_info['connection'].close()
                    except Exception as e:
                        log_error(f"关闭无效连接失败: {e}")
                    del self._pool[connection_key]
            
            # 检查连接池是否已满
            if len(self._pool) >= self._max_connections:
                log_warning(f"连接池已满，当前连接数: {len(self._pool)}")
                # 尝试清理过期连接
                self.cleanup_expired_connections()
                
                # 清理后再次检查
                if len(self._pool) >= self._max_connections:
                    log_error("连接池已满，无法创建新连接")
                    return None
            
            # 创建新连接
            conn = self._create_connection(db_config)
            if conn:
                self._pool[connection_key] = {
                    'connection': conn,
                    'last_used': time.time(),
                    'created_at': time.time()
                }
                log_info(f"数据库连接池: 新增连接，当前池大小: {len(self._pool)}")
            
            return conn
    
    def release_connection(self, conn):
        """
        释放连接（放回连接池）
        
        Args:
            conn: 要释放的连接对象
        """
        with self._lock:
            for key, conn_info in self._pool.items():
                if conn_info['connection'] == conn:
                    conn_info['last_used'] = time.time()
                    log_debug(f"连接已放回连接池: {key}")
                    return
    
    def cleanup_expired_connections(self):
        """清理过期的空闲连接"""
        current_time = time.time()
        removed_count = 0
        
        with self._lock:
            keys_to_remove = []
            for key, conn_info in self._pool.items():
                if current_time - conn_info['last_used'] > self._max_idle_time:
                    try:
                        conn_info['connection'].close()
                        keys_to_remove.append(key)
                        removed_count += 1
                    except Exception as e:
                        log_error(f"关闭过期连接失败: {e}")
                        keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self._pool[key]
        
        if removed_count > 0:
            log_info(f"清理了 {removed_count} 个过期数据库连接，当前池大小: {len(self._pool)}")
    
    def close_all_connections(self):
        """关闭所有连接"""
        with self._lock:
            for key, conn_info in self._pool.items():
                try:
                    conn_info['connection'].close()
                    log_debug(f"关闭连接: {key}")
                except Exception as e:
                    log_error(f"关闭连接失败: {e}")
            
            self._pool.clear()
            log_info("所有数据库连接已关闭")
    
    def get_pool_status(self):
        """获取连接池状态"""
        with self._lock:
            status = {
                'total_connections': len(self._pool),
                'max_connections': self._max_connections,
                'max_idle_time': self._max_idle_time,
                'connections': []
            }
            
            for key, conn_info in self._pool.items():
                status['connections'].append({
                    'key': key,
                    'age_seconds': int(time.time() - conn_info['created_at']),
                    'idle_seconds': int(time.time() - conn_info['last_used'])
                })
            
            return status


class DatabaseContext:
    """
    数据库操作上下文管理器
    提供便捷的数据库操作接口
    """
    
    def __init__(self, db_config=None):
        self.db_config = db_config
        self.connection = None
        self.cursor = None
        self.pool = ConnectionPool()
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connection = self.pool.get_connection(self.db_config)
        if self.connection:
            try:
                self.cursor = self.connection.cursor(pymysql.cursors.DictCursor)
            except Exception as e:
                log_error(f"创建游标失败: {e}")
                self.cursor = None
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        # 关闭游标
        if self.cursor:
            try:
                self.cursor.close()
            except Exception as e:
                log_error(f"关闭游标失败: {e}")
            finally:
                self.cursor = None
        
        # 处理异常
        if exc_type and self.connection:
            try:
                self.connection.rollback()
                log_info("数据库事务已回滚")
            except Exception as e:
                log_error(f"回滚失败: {e}")
        
        # 释放连接回池
        if self.connection:
            self.pool.release_connection(self.connection)
    
    def execute(self, query, params=None):
        """执行SQL查询"""
        if not self.cursor:
            raise RuntimeError("数据库游标不可用")
        
        try:
            log_debug(f"执行SQL: {query}, 参数: {params}")
            self.cursor.execute(query, params or ())
            return self.cursor
        except Exception as e:
            log_error(f"SQL执行失败: {e}", exc_info=True)
            raise
    
    def fetch_one(self, query, params=None):
        """获取单条记录"""
        with self:
            self.execute(query, params)
            return self.cursor.fetchone() if self.cursor else None
    
    def fetch_all(self, query, params=None):
        """获取所有记录"""
        with self:
            self.execute(query, params)
            return self.cursor.fetchall() if self.cursor else None
    
    def insert(self, table, data):
        """插入数据"""
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        with self:
            self.execute(query, tuple(data.values()))
            return self.cursor.lastrowid if self.cursor else None
    
    def update(self, table, data, condition, params=None):
        """更新数据"""
        set_clause = ', '.join([f"{key} = %s" for key in data.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE {condition}"
        
        update_params = tuple(data.values())
        if params:
            update_params += params if isinstance(params, tuple) else (params,)
        
        with self:
            self.execute(query, update_params)
            return self.cursor.rowcount if self.cursor else 0
    
    def delete(self, table, condition, params=None):
        """删除数据"""
        query = f"DELETE FROM {table} WHERE {condition}"
        
        with self:
            self.execute(query, params)
            return self.cursor.rowcount if self.cursor else 0


# 便捷函数
def get_db_connection(db_config=None):
    """获取数据库连接"""
    return ConnectionPool().get_connection(db_config)


def release_db_connection(conn):
    """释放数据库连接"""
    ConnectionPool().release_connection(conn)


def cleanup_db_connections():
    """清理过期连接"""
    ConnectionPool().cleanup_expired_connections()


def close_all_db_connections():
    """关闭所有连接"""
    ConnectionPool().close_all_connections()