import pymysql.cursors
from flask import current_app
from datetime import datetime
import pandas as pd
from datetime import timedelta
import numpy as np
import threading
import time
import json
from app.logger import log_error, log_info, log_debug, log_warning


class MySQLBase:
    """
    MySQL数据库操作基类，提供连接池和统一的连接管理
    """

    # 连接池和线程锁
    _connection_pool = {}
    _lock = threading.Lock()

    def __init__(self, db_config=None):
        """
        初始化数据库连接配置
        """
        self.db_config = db_config
        self.connection = None
        self.cursor = None
        self._in_context = False
        self._connection_key = None

    def _get_connection_key(self):
        """生成连接标识键"""
        if self.db_config:
            return f"{self.db_config.get('host', '')}:{self.db_config.get('port', '')}:{self.db_config.get('database', '')}"
        else:
            return "app_global"

    def get_connection(self):
        """获取数据库连接（连接池版本）"""
        if self.connection and self._test_connection():
            return True

        connection_key = self._get_connection_key()

        with self._lock:
            # 检查连接池中是否有可用连接
            if connection_key in self._connection_pool:
                conn_info = self._connection_pool[connection_key]
                if self._test_connection(conn_info['connection']):
                    self.connection = conn_info['connection']
                    conn_info['last_used'] = time.time()
                    self._connection_key = connection_key
                    return True
                else:
                    # 移除无效连接
                    try:
                        conn_info['connection'].close()
                    except:
                        pass
                    del self._connection_pool[connection_key]

            # 创建新连接
            try:
                if self.db_config:
                    # 使用配置创建连接
                    port = self.db_config.get('port', 3310)
                    if isinstance(port, str):
                        port = int(port)

                    required_keys = ['host', 'user', 'password', 'database']
                    for key in required_keys:
                        if key not in self.db_config:
                            log_error(f"缺少必需的数据库配置: {key}")
                            return False

                    self.connection = pymysql.connect(
                        host=self.db_config['host'],
                        user=self.db_config['user'],
                        password=self.db_config['password'],
                        database=self.db_config['database'],
                        port=port,
                        charset='utf8mb4',
                        cursorclass=pymysql.cursors.DictCursor,
                        autocommit=True,
                        connect_timeout=10,
                        read_timeout=30,
                        write_timeout=30
                    )
                elif hasattr(current_app, 'mysql') and current_app.mysql:
                    # 使用应用全局连接
                    self.connection = current_app.mysql
                else:
                    log_error("没有可用的数据库配置")
                    return False

                # 测试连接
                self.connection.ping(reconnect=True)

                # 存入连接池
                self._connection_pool[connection_key] = {
                    'connection': self.connection,
                    'last_used': time.time()
                }
                self._connection_key = connection_key

                log_info(f"数据库连接成功: {connection_key}")
                return True

            except Exception as e:
                log_error(f"数据库连接失败: {e}")
                self.connection = None
                return False

    def _test_connection(self, conn=None):
        """测试连接是否有效"""
        test_conn = conn or self.connection
        if not test_conn:
            return False

        try:
            test_conn.ping(reconnect=False)
            return True
        except:
            return False

    def ensure_connection(self):
        """确保数据库连接有效"""
        return self.get_connection()

    def __enter__(self):
        """上下文管理器入口"""
        self._in_context = True
        if self.ensure_connection():
            try:
                self.cursor = self.connection.cursor(pymysql.cursors.DictCursor)
            except Exception as e:
                log_error(f"创建游标失败: {e}")
                self.cursor = None
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self._in_context = False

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
            except Exception as e:
                log_error(f"回滚失败: {e}")

    def execute_query(self, query, params=None, retry_count=2):
        """执行SQL查询（带重试机制）"""
        for attempt in range(retry_count + 1):
            try:
                if not self.ensure_connection():
                    raise RuntimeError("无法建立数据库连接")

                if not self.cursor and not self._in_context:
                    self.cursor = self.connection.cursor(pymysql.cursors.DictCursor)

                self.cursor.execute(query, params or ())
                return self.cursor

            except Exception as e:
                log_error(f"查询执行失败 (尝试 {attempt + 1}/{retry_count + 1}): {e}")
                if attempt < retry_count:
                    # 重置连接
                    self._close_connection()
                    time.sleep(1)
                else:
                    raise

    def fetch_one(self, query, params=None):
        """获取单条查询结果"""
        with self:
            self.execute_query(query, params)
            return self.cursor.fetchone() if self.cursor else None

    def fetch_all(self, query, params=None):
        """获取所有查询结果"""
        with self:
            self.execute_query(query, params)
            return self.cursor.fetchall() if self.cursor else None

    def _close_connection(self):
        """关闭当前实例的连接（不关闭连接池中的连接）"""
        if self.cursor:
            try:
                self.cursor.close()
            except Exception as e:
                log_error(f"关闭游标失败: {e}")
            self.cursor = None

        # 不关闭连接池中的连接，只重置引用
        self.connection = None
        self._connection_key = None

    def close(self):
        """关闭数据库连接（仅关闭当前实例的引用）"""
        self._close_connection()

    @classmethod
    def cleanup_connections(cls, max_idle_time=300):
        """清理空闲连接"""
        current_time = time.time()
        with cls._lock:
            keys_to_remove = []
            for key, conn_info in cls._connection_pool.items():
                if current_time - conn_info['last_used'] > max_idle_time:
                    try:
                        conn_info['connection'].close()
                        keys_to_remove.append(key)
                    except Exception as e:
                        log_error(f"关闭空闲连接失败: {e}")
                        keys_to_remove.append(key)

            for key in keys_to_remove:
                del cls._connection_pool[key]

            if keys_to_remove:
                log_info(f"清理了 {len(keys_to_remove)} 个空闲数据库连接")

    # 其他方法保持不变...
    def insert(self, table, data):
        """插入数据"""
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

        with self:
            self.execute_query(query, tuple(data.values()))
            return self.cursor.lastrowid if self.cursor else None

    def update(self, table, data, condition, params=None):
        """更新数据"""
        set_clause = ', '.join([f"{key} = %s" for key in data.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE {condition}"

        update_params = tuple(data.values())
        if params:
            update_params += params if isinstance(params, tuple) else (params,)

        return self.execute_update(query, update_params)

    def execute_update(self, query, params=None):
        """执行更新操作"""
        with self:
            self.execute_query(query, params)
            return self.cursor.rowcount if self.cursor else 0

    def delete(self, table, condition, params=None):
        """删除数据"""
        query = f"DELETE FROM {table} WHERE {condition}"
        return self.execute_update(query, params)

    def exists(self, table, condition, params=None):
        """检查记录是否存在"""
        query = f"SELECT EXISTS(SELECT 1 FROM {table} WHERE {condition}) as exists_flag"
        result = self.fetch_one(query, params)
        return result['exists_flag'] if result else False


class GameOrders(MySQLBase):
    """
    游戏订单数据模型类
    """
    TABLE_NAME = 'game_orders'

    def __init__(self, db_config=None):
        super().__init__(db_config)

    def get_game_orders_data(self, start_date=None, end_date=None, game_codes=None,
                             fail_reasons=None, machine_ids=None):
        """
        从数据库获取游戏订单数据，支持筛选条件
        """
        try:
            # 构建查询条件
            conditions = []
            params = []

            if start_date:
                conditions.append("create_time >= %s")
                params.append(start_date)

            if end_date:
                conditions.append("create_time <= %s")
                params.append(end_date)

            if game_codes and len(game_codes) > 0:
                # 处理游戏代码映射
                game_codes_processed = []
                for code in game_codes:
                    if code == '王者荣耀':
                        game_codes_processed.append('13')
                    elif code == '三角洲行动':
                        game_codes_processed.append('172')
                    elif code == '暗区突围':
                        game_codes_processed.append('69')
                    else:
                        game_codes_processed.append(code)

                placeholders = ','.join(['%s'] * len(game_codes_processed))
                conditions.append(f"game_code IN ({placeholders})")
                params.extend(game_codes_processed)

            if fail_reasons and len(fail_reasons) > 0:
                if "无失败" in fail_reasons:
                    fail_reasons.remove("无失败")
                    if fail_reasons:
                        placeholders = ','.join(['%s'] * len(fail_reasons))
                        conditions.append(f"(fail_reason IN ({placeholders}) OR fail_reason = '')")
                        params.extend(fail_reasons)
                    else:
                        conditions.append("fail_reason = ''")
                else:
                    placeholders = ','.join(['%s'] * len(fail_reasons))
                    conditions.append(f"fail_reason IN ({placeholders})")
                    params.extend(fail_reasons)

            if machine_ids and len(machine_ids) > 0:
                placeholders = ','.join(['%s'] * len(machine_ids))
                conditions.append(f"machine_id IN ({placeholders})")
                params.extend(machine_ids)

            # 构建完整查询
            where_clause = " AND ".join(conditions) if conditions else "1=1"

            query = f"""
            SELECT
                id,
                game_code,
                user_id,
                status_code,
                fail_reason,
                machine_id,
                create_time
            FROM {self.TABLE_NAME}
            WHERE {where_clause}
            ORDER BY create_time DESC
            """

            log_debug(f"查询SQL: {query}")
            log_debug(f"参数: {params}")

            # 执行查询
            results = self.fetch_all(query, params)

            # 将结果转换为DataFrame
            if results:
                df = pd.DataFrame(results)
                # 处理游戏代码映射
                df['game_code'] = df['game_code'].replace({'13': '王者荣耀', '172': '三角洲行动', '69': '暗区突围'})
                # 将machine_id转换为字符串类型
                df['machine_id'] = df['machine_id'].astype(str)
                return df
            else:
                return pd.DataFrame()

        except Exception as e:
            log_error(f"数据查询失败: {e}")
            # 关闭连接并重新创建
            self.close()
            return self.generate_sample_data(start_date, end_date)

    def get_available_filters(self):
        """获取可用的筛选选项"""
        try:
            # 获取游戏代码选项
            game_query = f"SELECT DISTINCT game_code FROM {self.TABLE_NAME}"
            game_results = self.fetch_all(game_query)
            game_codes = sorted([str(item['game_code']) for item in game_results])

            # 获取失败原因选项
            fail_query = f"SELECT DISTINCT fail_reason FROM {self.TABLE_NAME} WHERE fail_reason != ''"
            fail_results = self.fetch_all(fail_query)
            fail_reasons = sorted([item['fail_reason'] for item in fail_results])

            # 获取机器ID选项
            machine_query = f"SELECT DISTINCT machine_id FROM {self.TABLE_NAME}"
            machine_results = self.fetch_all(machine_query)
            machine_ids = sorted([str(item['machine_id']) for item in machine_results])

            return {
                'game_codes': game_codes,
                'fail_reasons': fail_reasons,
                'machine_ids': machine_ids,
            }

        except Exception as e:
            log_error(f"获取筛选选项失败: {e}")
            # 关闭连接并重新创建
            self.close()
            # 返回模拟数据
            sample_data = self.generate_sample_data()
            return {
                'game_codes': sorted(sample_data['game_code'].unique().tolist()),
                'fail_reasons': sorted(sample_data[sample_data['fail_reason'] != '']['fail_reason'].unique().tolist()),
                'machine_ids': sorted(sample_data['machine_id'].unique().tolist()),
            }

    def generate_sample_data(self, start_date=None, end_date=None):
        """生成模拟数据用于测试"""
        np.random.seed(42)

        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        if isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d')

        game_codes = ['王者荣耀', '暗区突围', '三角洲行动']
        status_codes = ['9002', "9003", "9004"]
        fail_reasons = ['王者营地账号错误，查询异常', '截图成功', '截图失败，请重新发布', '召唤师隐藏了皮肤列表，无法查看',
                        '人工客服繁忙，请在10分钟后重新授权',
                        '召唤师隐藏了英雄列表，无法查看', '当前失败次数过多，请重新发布',
                        '人工客服繁忙，请在10分钟后重新授权', '王者营地账号错误，请重新输入']
        machine_ids = ['2', '3', '4', '5', '6', '7', '8']

        data = []
        num_records = 2000

        for i in range(num_records):
            create_time = start_date + (end_date - start_date) * np.random.random()
            game_code = np.random.choice(game_codes)
            status_code = np.random.choice(status_codes)

            # 根据状态设置失败原因
            if status_code != '9002':  # 失败
                fail_reason = np.random.choice([r for r in fail_reasons if r != '截图成功'])
            else:
                fail_reason = ""

            data.append({
                'id': i + 1,
                'game_code': game_code,
                'user_id': np.random.randint(10000, 99999),
                'status_code': status_code,
                'fail_reason': fail_reason,
                'machine_id': np.random.choice(machine_ids),
                'create_time': create_time
            })

        df = pd.DataFrame(data)
        df['create_time'] = pd.to_datetime(df['create_time'])
        return df


class User(MySQLBase):
    """
    用户模型类
    """
    TABLE_NAME = 'users'

    def create_user(self, username, email, password_hash, role='user', status=1):
        """
        创建新用户

        Args:
            username: 用户名
            email: 邮箱
            password_hash: 密码哈希
            role: 用户角色
            status: 状态（1-启用，0-禁用）

        Returns:
            用户ID
        """
        data = {
            'username': username,
            'email': email,
            'password_hash': password_hash,
            'role': role,
            'status': status,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        return self.insert(self.TABLE_NAME, data)

    def get_user_by_id(self, user_id):
        """
        根据ID获取用户
        """
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE id = %s"
        return self.fetch_one(query, (user_id,))

    def get_user_by_username(self, username):
        """
        根据用户名获取用户
        """
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE username = %s"
        return self.fetch_one(query, (username,))

    def get_user_by_email(self, email):
        """
        根据邮箱获取用户
        """
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE email = %s"
        return self.fetch_one(query, (email,))

    def update_user(self, user_id, data):
        """
        更新用户信息
        """
        data['updated_at'] = datetime.now()
        return self.update(self.TABLE_NAME, data, "id = %s", (user_id,))

    def get_all_users(self, limit=100, offset=0):
        """
        获取所有用户
        """
        query = f"SELECT * FROM {self.TABLE_NAME} LIMIT %s OFFSET %s"
        return self.fetch_all(query, (limit, offset))


class Activity(MySQLBase):
    """
    活动记录模型类
    """
    TABLE_NAME = 'activities'

    def create_activity(self, user_id, action, description, ip_address=None):
        """
        创建活动记录

        Args:
            user_id: 用户ID
            action: 操作类型
            description: 操作描述
            ip_address: IP地址

        Returns:
            记录ID
        """
        data = {
            'user_id': user_id,
            'action': action,
            'description': description,
            'ip_address': ip_address,
            'created_at': datetime.now()
        }
        return self.insert(self.TABLE_NAME, data)

    def get_recent_activities(self, limit=10):
        """
        获取最近活动记录
        """
        query = f"""
            SELECT a.*, u.username 
            FROM {self.TABLE_NAME} a
            LEFT JOIN users u ON a.user_id = u.id
            ORDER BY a.created_at DESC
            LIMIT %s
        """
        return self.fetch_all(query, (limit,))


class FileUpload(MySQLBase):
    """
    文件上传模型类
    """
    TABLE_NAME = 'file_uploads'

    def create_upload_record(self, user_id, filename, file_path, file_type, business_type, file_size):
        """
        创建文件上传记录

        Args:
            user_id: 用户ID
            filename: 文件名
            file_path: 文件路径
            file_type: 文件类型
            business_type: 业务类型
            file_size: 文件大小（字节）

        Returns:
            记录ID
        """
        data = {
            'user_id': user_id,
            'filename': filename,
            'file_path': file_path,
            'file_type': file_type,
            'business_type': business_type,
            'file_size': file_size,
            'uploaded_at': datetime.now()
        }
        return self.insert(self.TABLE_NAME, data)

    def get_files_by_business_type(self, business_type, limit=50, offset=0):
        """
        根据业务类型获取文件列表
        """
        query = f"""
            SELECT f.*, u.username 
            FROM {self.TABLE_NAME} f
            LEFT JOIN users u ON f.user_id = u.id
            WHERE f.business_type = %s
            ORDER BY f.uploaded_at DESC
            LIMIT %s OFFSET %s
        """
        return self.fetch_all(query, (business_type, limit, offset))


class Menu(MySQLBase):
    """
    菜单模型类
    """
    TABLE_NAME = 'menus'

    def get_menu_hierarchy(self):
        """
        获取菜单层级结构
        """
        # 获取顶级菜单
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE parent_id IS NULL ORDER BY sort_order ASC"
        main_menus = self.fetch_all(query)

        # 为每个顶级菜单获取子菜单
        for menu in main_menus:
            sub_query = f"SELECT * FROM {self.TABLE_NAME} WHERE parent_id = %s ORDER BY sort_order ASC"
            menu['submenus'] = self.fetch_all(sub_query, (menu['id'],))

        return main_menus


class Fawu(MySQLBase):
    """
    法务数据模型类
    """
    TABLE_NAME = 'rpa_legal_litigationdata'

    def __init__(self, mysql_connection=None):
        super().__init__(mysql_connection)

    def get_data(self, start_datetime, end_datetime, order_id=None):  # 修改order_id默认值
        """
        获取法务数据
        """
        try:
            if order_id:
                query = f"SELECT * FROM {self.TABLE_NAME} WHERE create_time BETWEEN %s AND %s AND order_Number = %s"
                return self.fetch_all(query, (start_datetime, end_datetime, order_id))
            else:
                query = f"SELECT * FROM {self.TABLE_NAME} WHERE create_time BETWEEN %s AND %s"
                return self.fetch_all(query, (start_datetime, end_datetime))
        except Exception as e:
            print(f"查询数据失败: {e}")
            return []

    def get_data_by_order_Number(self, order_Number):  # 统一参数名
        """
        根据订单号获取数据
        """
        try:
            query = f"SELECT id FROM {self.TABLE_NAME} WHERE order_Number = %s"
            return self.fetch_one(query, (order_Number,))
        except Exception as e:
            print(f"查询订单数据失败: {e}")
            return None

    def insert_data_fawu(self, data):
        """
        插入法务数据
        """
        try:
            return self.insert(self.TABLE_NAME, data)
        except Exception as e:
            print(f"插入数据失败: {e}")
            return None


class BlackUser(MySQLBase):
    """
    黑号库模型类
    """
    TABLE_NAME = 'blackuser'

    def __init__(self, db_config=None):
        super().__init__(db_config)

    def add_blackuser(self, type_val, heihao):
        """
        添加黑号
        """
        data = {
            'type': type_val,
            'heihao': heihao,
            'create_time': datetime.now()
        }
        return self.insert(self.TABLE_NAME, data)

    def delete_blackuser(self, blackuser_id):
        """
        删除黑号
        """
        return self.delete(self.TABLE_NAME, "id = %s", (blackuser_id,))

    def exists(self, heihao):
        """
        检查黑号是否存在 - 简化版本
        """
        try:
            query = f"SELECT COUNT(*) as count FROM {self.TABLE_NAME} WHERE heihao = %s"
            result = self.fetch_one(query, (heihao,))
            return result['count'] > 0 if result else False
        except Exception as e:
            print(f"检查黑号存在性失败: {e}")
            return False

    def get_blackuser_by_id(self, blackuser_id):
        """
        根据ID获取黑号信息
        """
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE id = %s"
        return self.fetch_one(query, (blackuser_id,))

    def get_all_blackusers(self, limit=1000, offset=0):
        """
        获取所有黑号
        """
        query = f"SELECT * FROM {self.TABLE_NAME} ORDER BY create_time DESC LIMIT %s OFFSET %s"
        return self.fetch_all(query, (limit, offset))


class Live(MySQLBase):
    """
    直播数据模型类
    """
    TABLE_NAME = 'rpa_live_duration'

    def __init__(self, db_config=None):
        """初始化时接受数据库配置"""
        log_debug(f"Live类初始化，数据库配置: {db_config}")
        super().__init__(db_config)

    def get_data(self, start_datetime, end_datetime, anchor_name=None):  # 修改anchor_name默认值
        """
        获取直播数据
        """
        try:
            if anchor_name:
                query = f"SELECT * FROM {self.TABLE_NAME} WHERE create_time BETWEEN %s AND %s AND anchor_name = %s"
                return self.fetch_all(query, (start_datetime, end_datetime, anchor_name))
            else:
                query = f"SELECT * FROM {self.TABLE_NAME} WHERE create_time BETWEEN %s AND %s"
                return self.fetch_all(query, (start_datetime, end_datetime))
        except Exception as e:
            log_error(f"查询数据失败: {e}")
            return []

    def get_data_by_anchor_name(self, anchor_name, live_room_url=None):
        """
        根据主播名称和直播间地址获取数据
        """
        try:
            if live_room_url:
                query = f"SELECT id FROM {self.TABLE_NAME} WHERE anchor_name = %s AND live_room_url = %s"
                return self.fetch_one(query, (anchor_name, live_room_url))
            else:
                query = f"SELECT id FROM {self.TABLE_NAME} WHERE anchor_name = %s"
                return self.fetch_one(query, (anchor_name,))
        except Exception as e:
            log_error(f"查询主播数据失败: {e}")
            return None

    def check_machine_limit(self, machine_id):
        """
        检查该机器ID下status_code为0或00的记录数量是否超过20
        限制是按每个机器ID单独计算的
        """
        try:
            # 按机器ID单独计数status_code为0或00的记录
            query = f"SELECT COUNT(*) as count FROM {self.TABLE_NAME} WHERE machine_id = %s AND status_code IN ('0', '00')"
            result = self.fetch_one(query, (machine_id,))
            if result and isinstance(result, dict):
                count = int(result.get('count', 0))
                log_debug(f"[按机器ID限制] 机器ID {machine_id} 的status_code为0或00的记录数量: {count}")
                return count
            return 0
        except Exception as e:
            log_error(f"检查机器ID {machine_id} 的限制失败: {e}")
            return 0

    def insert_data_live(self, data, check_duplicate=True):
        """
        插入直播数据    live
        check_duplicate: 是否检查重复数据
        """
        try:
            log_info(f"准备插入数据到{self.TABLE_NAME}表，数据内容: {data}")
            log_debug(f"是否检查重复: {check_duplicate}")

            # 检查机器ID限制（按每个机器ID单独计算）
            if 'machine_id' in data:
                machine_id = data['machine_id']
                # 调用check_machine_limit获取该机器ID下的记录数
                current_count = self.check_machine_limit(machine_id)
                max_limit = 20  # 每个机器ID的最大限制数量
                remaining_slots = max_limit - current_count

                if remaining_slots <= 0:
                    log_warning(f"[按机器ID限制] 机器ID {machine_id} 的status_code为0或00的记录数量已超过{max_limit}条限制")
                    return {'error': 'limit_exceeded', 'message': f'机器ID {machine_id} 已监测超过规定数无法新增数据'}
                else:
                    log_debug(
                        f"[按机器ID限制] 机器ID {machine_id} 当前有{current_count}条记录，还可以插入{remaining_slots}条记录")
                    # 不再强制设置status_code

            # 构建SQL插入语句
            columns = []
            values = []
            placeholders = []

            # 首先记录传入的machine_id值
            original_machine_id = data.get('machine_id')
            log_debug(f"原始传入的machine_id值: {original_machine_id}，类型: {type(original_machine_id)}")

            # 确保所有必要字段都有值
            required_fields = ['anchor_name', 'live_room_url', 'machine_id']
            for field in required_fields:
                if field not in data or data[field] is None or data[field] == '':
                    log_warning(f"警告: 缺少必要字段 {field}")
                    # 为缺失的字段设置默认值
                    if field == 'anchor_name':
                        data[field] = '未知主播'
                    elif field == 'live_room_url':
                        data[field] = 'unknown_url'
                    elif field == 'machine_id':
                        data[field] = '100'  # 只有当完全没有提供machine_id时才使用默认值
                        log_info(f"machine_id缺失，使用默认值: 100")

            # 再次确认最终使用的machine_id
            final_machine_id = data.get('machine_id')
            log_debug(f"最终确认使用的machine_id: {final_machine_id}，类型: {type(final_machine_id)}")

            # 构建字段和值列表（排除可能存在的id字段，让数据库自动生成）
            for key, value in data.items():
                if key != 'id':  # 排除id字段，避免主键冲突
                    columns.append(key)
                    values.append(value)
                    placeholders.append('%s')

            # 检查重复数据（如果需要）
            if check_duplicate and 'anchor_name' in data and 'live_room_url' in data:
                existing_data = self.get_data_by_anchor_name(data['anchor_name'], data['live_room_url'])
                if existing_data:
                    log_info(f"检测到重复数据: {data['anchor_name']} - {data['live_room_url']}")
                    return {'error': 'duplicate', 'message': '主播和直播房间URL已存在'}
            else:
                log_debug(f"跳过重复检查，允许插入重复数据")

            # 生成SQL语句
            columns_str = ', '.join(columns)
            placeholders_str = ', '.join(placeholders)
            # 统一使用普通INSERT语句，当不检查重复时允许插入重复数据
            query = f"INSERT INTO {self.TABLE_NAME} ({columns_str}) VALUES ({placeholders_str})"

            log_debug(f"执行SQL: {query}")
            log_debug(f"SQL参数: {values}")

            # 直接执行SQL插入
            with self:
                # 重新获取连接和游标
                if not self.connection or (hasattr(self.connection, '_closed') and self.connection._closed):
                    log_info("重新获取数据库连接")
                    self._get_connection()

                if not self.cursor or (hasattr(self.cursor, 'closed') and self.cursor.closed):
                    log_info("重新创建游标")
                    self.cursor = self.connection.cursor()

                try:
                    # 执行插入
                    affected_rows = self.cursor.execute(query, tuple(values))
                    self.connection.commit()

                    if affected_rows > 0:
                        result = self.cursor.lastrowid if self.cursor else None
                        log_info(f"插入数据成功，影响行数: {affected_rows}，返回ID: {result}")
                        return result  # 返回插入成功的ID
                    else:
                        log_error(f"数据插入失败，影响行数: {affected_rows}")
                        return None
                except Exception as query_error:
                    log_error(f"SQL执行错误: {str(query_error)}")
                    # 只处理1062错误（主键冲突），其他错误继续抛出
                    if '1062' in str(query_error):  # 主键冲突错误码
                        log_info("检测到主键冲突，数据已存在")
                        if check_duplicate:
                            return {'error': 'duplicate', 'message': '主播和直播房间URL已存在'}
                        else:
                            # 如果不检查重复，则忽略主键冲突，认为插入成功
                            log_debug(f"不检查重复模式下忽略主键冲突，继续处理")
                            return True  # 模拟返回插入成功
                    self.connection.rollback()
                    raise

        except Exception as e:
            log_error(f"插入数据失败: {str(e)}", exc_info=True)
            log_error(f"错误类型: {type(e).__name__}")
            log_error(f"数据表: {self.TABLE_NAME}")
            log_error(f"数据内容: {data}")
            return None

    def get_anchor_count(self):
        """
        获取主播总数（去重）
        """
        try:
            query = f"SELECT COUNT(DISTINCT anchor_name) as count FROM {self.TABLE_NAME} WHERE anchor_name IS NOT NULL AND anchor_name != ''"
            result = self.fetch_one(query, ())
            if result:
                # 处理字典类型结果
                if isinstance(result, dict):
                    return int(result.get('count', 0))
                # 处理元组或列表类型结果
                elif isinstance(result, (list, tuple)) and len(result) > 0:
                    return int(result[0]) if result[0] is not None else 0
            return 0
        except Exception as e:
            log_error(f"获取主播总数失败: {e}")
            return 0

    def get_total_records(self):
        """
        获取总记录数
        """
        try:
            query = f"SELECT COUNT(*) as count FROM {self.TABLE_NAME}"
            result = self.fetch_one(query, ())
            if result:
                # 处理字典类型结果
                if isinstance(result, dict):
                    return int(result.get('count', 0))
                # 处理元组或列表类型结果
                elif isinstance(result, (list, tuple)) and len(result) > 0:
                    return int(result[0]) if result[0] is not None else 0
            return 0
        except Exception as e:
            log_error(f"获取总记录数失败: {e}")
            return 0

    def get_today_count(self):
        """
        获取今日新增记录数
        """
        try:
            query = f"SELECT COUNT(*) as count FROM {self.TABLE_NAME} WHERE DATE(create_time) = CURDATE()"
            result = self.fetch_one(query, ())
            if result:
                # 处理字典类型结果
                if isinstance(result, dict):
                    return int(result.get('count', 0))
                # 处理元组或列表类型结果
                elif isinstance(result, (list, tuple)) and len(result) > 0:
                    return int(result[0]) if result[0] is not None else 0
            return 0
        except Exception as e:
            log_error(f"获取今日新增失败: {e}")
            return 0

    def get_completed_records(self):
        """
        获取已完成数据数量（status_code为1）
        """
        try:
            query = f"SELECT COUNT(*) as count FROM {self.TABLE_NAME} WHERE status_code = 1"
            result = self.fetch_one(query, ())
            if result:
                # 处理字典类型结果
                if isinstance(result, dict):
                    return int(result.get('count', 0))
                # 处理元组或列表类型结果
                elif isinstance(result, (list, tuple)) and len(result) > 0:
                    return int(result[0]) if result[0] is not None else 0
            return 0
        except Exception as e:
            log_error(f"获取已完成数据数量失败: {e}")
            return 0

    def get_machine_ids(self):
        """
        获取rpa_live_machine表中的machine_id列表
        """
        try:
            query = "SELECT machine_id FROM rpa_live_machine ORDER BY machine_id"
            results = self.fetch_all(query, ())
            machine_ids = []
            for result in results:
                if isinstance(result, dict):
                    machine_ids.append(str(result.get('machine_id', '')))
                elif isinstance(result, (list, tuple)) and len(result) > 0:
                    machine_ids.append(str(result[0]))
            return machine_ids
        except Exception as e:
            log_error(f"获取machine_id列表失败: {e}")
            return ['100']  # 默认返回100

    def get_recent_days_data(self, anchor_name=None, start_date=None, end_date=None):
        """
        获取指定条件的在榜时长和不在榜时长趋势数据
        """
        try:
            # 构建基础查询
            base_query = f"""
                SELECT 
                    DATE(create_time) as date, 
                    SUM(CASE WHEN on_rank_duration != '' AND on_rank_duration IS NOT NULL THEN CAST(on_rank_duration AS SIGNED) ELSE 0 END) as in_rank_duration,
                    SUM(CASE WHEN off_rank_duration != '' AND off_rank_duration IS NOT NULL THEN CAST(off_rank_duration AS SIGNED) ELSE 0 END) as not_in_rank_duration
                FROM {self.TABLE_NAME} 
                WHERE 1=1 
            """

            # 添加筛选条件
            params = []

            if anchor_name:
                base_query += " AND anchor_name = %s"
                params.append(anchor_name)

            if start_date:
                base_query += " AND create_time >= %s"
                params.append(start_date)

            if end_date:
                # 结束日期加一天，确保包含结束日期当天的数据
                from datetime import datetime, timedelta
                try:
                    end_date_obj = datetime.strptime(end_date, '%Y-%m-%d')
                    end_date_plus_1 = (end_date_obj + timedelta(days=1)).strftime('%Y-%m-%d')
                    base_query += " AND create_time < %s"
                    params.append(end_date_plus_1)
                except:
                    # 如果日期格式不正确，仍然使用原始结束日期
                    base_query += " AND create_time <= %s"
                    params.append(end_date)

            # 如果没有指定日期范围，默认查询最近7天
            if not start_date and not end_date:
                base_query += " AND create_time >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)"

            # 分组和排序
            base_query += " GROUP BY DATE(create_time) ORDER BY date"

            data = self.fetch_all(base_query, params) or []

            recent_days = []
            recent_in_rank_durations = []
            recent_not_in_rank_durations = []
            for item in data:
                try:
                    # 处理字典类型结果
                    if isinstance(item, dict):
                        date = item.get('date')
                        in_rank_duration = item.get('in_rank_duration')
                        not_in_rank_duration = item.get('not_in_rank_duration')
                    # 处理元组或列表类型结果
                    elif isinstance(item, (list, tuple)) and len(item) >= 3:
                        date, in_rank_duration, not_in_rank_duration = item[0], item[1], item[2]
                    else:
                        continue

                    # 处理日期和时长
                    if hasattr(date, 'strftime'):
                        recent_days.append(date.strftime('%Y-%m-%d'))
                    else:
                        recent_days.append(str(date))
                    recent_in_rank_durations.append(int(in_rank_duration) if in_rank_duration is not None else 0)
                    recent_not_in_rank_durations.append(
                        int(not_in_rank_duration) if not_in_rank_duration is not None else 0)
                except Exception as e:
                    print(f"处理日期数据时出错: {e}")
                    continue

            return recent_days, recent_in_rank_durations, recent_not_in_rank_durations
        except Exception as e:
            print(f"获取趋势数据失败: {e}")
            return [], [], []

    def get_anchor_statistics(self):
        """
        获取各主播的直播数据统计
        """
        try:
            query = f"SELECT anchor_name, COUNT(*) as record_count FROM {self.TABLE_NAME} WHERE anchor_name IS NOT NULL AND anchor_name != '' GROUP BY anchor_name ORDER BY record_count DESC LIMIT 10"
            anchor_stats = self.fetch_all(query, ()) or []

            anchor_names = []
            record_counts = []
            for item in anchor_stats:
                try:
                    # 处理字典类型结果
                    if isinstance(item, dict):
                        anchor_name = item.get('anchor_name')
                        count = item.get('record_count')
                    # 处理元组或列表类型结果
                    elif isinstance(item, (list, tuple)) and len(item) >= 2:
                        anchor_name, count = item[0], item[1]
                    else:
                        continue

                    anchor_names.append(str(anchor_name) if anchor_name is not None else 'Unknown')
                    record_counts.append(int(count) if count is not None else 0)
                except Exception as e:
                    print(f"处理主播统计数据时出错: {e}")
                    continue

            return anchor_names, record_counts
        except Exception as e:
            print(f"获取主播统计数据失败: {e}")
            return [], []

    def get_distinct_anchors(self):
        """
        获取去重后的主播列表
        """
        query = """
        SELECT DISTINCT anchor_name 
        FROM rpa_live_duration 
        WHERE anchor_name IS NOT NULL AND anchor_name != '' 
        ORDER BY anchor_name;
        """

        with self:
            cursor = self.execute_query(query)
            if cursor:
                return [row['anchor_name'] for row in cursor.fetchall()]
            return []

    def get_recent_days_duration_stats(self):
        """
        获取最近7天的时长统计数据（只统计status_code为'1'的数据）
        统计：主播名称、日期、在榜时长、不在时长、监测开始时间、监测结束时间
        """
        try:
            # 查询最近7天的数据，按主播名称和日期分组统计
            query = f"""
                SELECT 
                    anchor_name,
                    DATE(create_time) as date,
                    SUM(CASE WHEN on_rank_duration != '' AND on_rank_duration IS NOT NULL THEN CAST(on_rank_duration AS SIGNED) ELSE 0 END) as in_rank_duration,
                    SUM(CASE WHEN off_rank_duration != '' AND off_rank_duration IS NOT NULL THEN CAST(off_rank_duration AS SIGNED) ELSE 0 END) as not_in_rank_duration,
                    MIN(monitor_start_time) as min_monitor_time,
                    MAX(monitor_end_time) as max_monitor_time,
                    COUNT(*) as record_count
                FROM {self.TABLE_NAME} 
                WHERE status_code = '1' AND create_time >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)
                GROUP BY anchor_name, DATE(create_time) 
                ORDER BY anchor_name, date
            """
            data = self.fetch_all(query, ()) or []

            stats_data = []
            for item in data:
                try:
                    stat_item = {}
                    # 处理字典类型结果
                    if isinstance(item, dict):
                        stat_item['anchor_name'] = item.get('anchor_name', '未知主播')
                        stat_item['date'] = item.get('date')
                        stat_item['in_rank_duration'] = item.get('in_rank_duration', 0)
                        stat_item['not_in_rank_duration'] = item.get('not_in_rank_duration', 0)
                        stat_item['min_monitor_time'] = item.get('min_monitor_time')
                        stat_item['max_monitor_time'] = item.get('max_monitor_time')
                        stat_item['record_count'] = item.get('record_count', 0)
                    # 处理元组或列表类型结果
                    elif isinstance(item, (list, tuple)) and len(item) >= 7:
                        stat_item['anchor_name'] = item[0] or '未知主播'
                        stat_item['date'] = item[1]
                        stat_item['in_rank_duration'] = item[2] or 0
                        stat_item['not_in_rank_duration'] = item[3] or 0
                        stat_item['min_monitor_time'] = item[4]
                        stat_item['max_monitor_time'] = item[5]
                        stat_item['record_count'] = item[6] or 0
                    else:
                        continue

                    # 格式化日期和时间
                    if stat_item['date']:
                        if hasattr(stat_item['date'], 'strftime'):
                            stat_item['date'] = stat_item['date'].strftime('%Y-%m-%d')
                        else:
                            stat_item['date'] = str(stat_item['date'])

                    for time_field in ['min_monitor_time', 'max_monitor_time']:
                        if stat_item[time_field]:
                            if hasattr(stat_item[time_field], 'strftime'):
                                stat_item[time_field] = stat_item[time_field].strftime('%Y-%m-%d %H:%M:%S')
                            else:
                                stat_item[time_field] = str(stat_item[time_field])

                    # 转换为整数类型
                    stat_item['in_rank_duration'] = int(stat_item['in_rank_duration']) if stat_item[
                                                                                              'in_rank_duration'] is not None else 0
                    stat_item['not_in_rank_duration'] = int(stat_item['not_in_rank_duration']) if stat_item[
                                                                                                      'not_in_rank_duration'] is not None else 0
                    stat_item['record_count'] = int(stat_item['record_count']) if stat_item[
                                                                                      'record_count'] is not None else 0

                    stats_data.append(stat_item)
                except Exception as e:
                    print(f"处理时长统计数据时出错: {e}")
                    continue

            return stats_data
        except Exception as e:
            print(f"获取时长统计数据失败: {e}")
            return []


class RecyclingPriceRecord(MySQLBase):
    """
    回收价格记录数据模型类
    """
    TABLE_NAME = 'recycling_price_record'

    def __init__(self, db_config=None):
        super().__init__(db_config)

    def get_recycling_price_data(self, start_date=None, end_date=None,
                                 get_data_status=None, update_data_status=None):
        """
        获取回收价格记录数据，支持筛选条件
        """
        try:
            # 构建查询条件
            conditions = []
            params = []

            if start_date:
                conditions.append("update_data_time >= %s")
                params.append(start_date)

            if end_date:
                conditions.append("update_data_time <= %s")
                params.append(end_date)

            if get_data_status is not None and get_data_status != '':
                conditions.append("get_data_fromzhunxing_status = %s")
                params.append(get_data_status)

            if update_data_status is not None and update_data_status != '':
                conditions.append("update_data_status = %s")
                params.append(update_data_status)

            # 构建完整查询
            where_clause = " AND ".join(conditions) if conditions else "1=1"

            query = f"""
            SELECT
                id,
                get_data_fromzhunxing_status,
                get_data_fromzhunxing_data,
                get_data_fromzhunxing_time,
                update_data_status,
                update_data_time,
                update_data,
                fail_reason
            FROM {self.TABLE_NAME}
            WHERE {where_clause}
            ORDER BY update_data_time DESC
            """

            print("查询的sql为：")
            print(query)
            print("参数：", params)

            # 执行查询
            results = self.fetch_all(query, params)
            print(results)
            # 处理JSON数据
            if results:
                for record in results:
                    # 解析JSON数据
                    if record.get('get_data_fromzhunxing_data'):
                        try:
                            record['parsed_data'] = json.loads(record['get_data_fromzhunxing_data'])
                        except:
                            record['parsed_data'] = None
                    else:
                        record['parsed_data'] = None

                return results
            else:
                return []

        except Exception as e:
            print(f"数据查询失败: {e}")
            # 关闭连接并重新创建
            self.close()
            return []

    def get_statistics(self):
        """
        获取统计数据
        """
        try:
            # 总记录数
            total_query = f"SELECT COUNT(*) as total_count FROM {self.TABLE_NAME}"
            total_result = self.fetch_one(total_query)
            print(total_result)
            total_count = total_result['total_count'] if total_result else 0

            # 今日新增
            today_query = f"SELECT COUNT(*) as today_count FROM {self.TABLE_NAME} WHERE DATE(update_data_time) = CURDATE()"
            today_result = self.fetch_one(today_query)
            print(today_result)
            today_count = today_result['today_count'] if today_result else 0

            # 获取数据成功数
            get_success_query = f"SELECT COUNT(*) as success_count FROM {self.TABLE_NAME} WHERE get_data_fromzhunxing_status = 1"
            get_success_result = self.fetch_one(get_success_query)
            print(get_success_result)
            get_success_count = get_success_result['success_count'] if get_success_result else 0

            # 更新数据成功数
            update_success_query = f"SELECT COUNT(*) as success_count FROM {self.TABLE_NAME} WHERE update_data_status = 1"
            update_success_result = self.fetch_one(update_success_query)
            print(update_success_result)
            update_success_count = update_success_result['success_count'] if update_success_result else 0

            return {
                'total_count': total_count,
                'today_count': today_count,
                'get_success_count': get_success_count,
                'update_success_count': update_success_count
            }

        except Exception as e:
            print(f"获取统计数据失败: {e}")
            return {
                'total_count': 0,
                'today_count': 0,
                'get_success_count': 0,
                'update_success_count': 0
            }