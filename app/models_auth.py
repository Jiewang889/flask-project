"""
认证相关的数据模型
"""
from passlib.context import CryptContext
from flask import current_app, g
import pymysql
import threading

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# 线程本地存储，用于存储每个线程的数据库连接
_thread_local = threading.local()


def get_db():
    """获取数据库连接（每个线程独立连接，带连接检查和自动重连）"""
    # 检查当前线程是否已有连接
    if not hasattr(_thread_local, 'db') or _thread_local.db is None:
        # 创建新连接
        try:
            _thread_local.db = pymysql.connect(
                host=current_app.config['MYSQL_HOST'],
                port=current_app.config['MYSQL_PORT'],
                user=current_app.config['MYSQL_USER'],
                password=current_app.config['MYSQL_PASSWORD'],
                database=current_app.config['MYSQL_DB'],
                charset=current_app.config['MYSQL_CHARSET'],
                autocommit=current_app.config['MYSQL_AUTOCOMMIT'],
                connect_timeout=10,
                read_timeout=30,
                write_timeout=30
            )
        except Exception as e:
            raise RuntimeError(f"无法建立数据库连接: {str(e)}")
    
    try:
        # 检查连接是否有效
        _thread_local.db.ping(reconnect=True)
        return _thread_local.db
    except Exception as e:
        # 连接失效，重新创建
        try:
            _thread_local.db = pymysql.connect(
                host=current_app.config['MYSQL_HOST'],
                port=current_app.config['MYSQL_PORT'],
                user=current_app.config['MYSQL_USER'],
                password=current_app.config['MYSQL_PASSWORD'],
                database=current_app.config['MYSQL_DB'],
                charset=current_app.config['MYSQL_CHARSET'],
                autocommit=current_app.config['MYSQL_AUTOCOMMIT'],
                connect_timeout=10,
                read_timeout=30,
                write_timeout=30
            )
            return _thread_local.db
        except Exception as re:
            raise RuntimeError(f"无法重新建立数据库连接: {str(re)}") from e


def close_thread_db():
    """关闭当前线程的数据库连接"""
    if hasattr(_thread_local, 'db') and _thread_local.db:
        try:
            _thread_local.db.close()
        except:
            pass
        _thread_local.db = None


def get_dict_cursor():
    """获取字典格式的游标"""
    return get_db().cursor(pymysql.cursors.DictCursor)


class User:
    """用户模型"""
    
    @staticmethod
    def get_by_username(username):
        """根据用户名获取用户"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_user WHERE username = %s", (username,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_by_id(user_id):
        """根据ID获取用户"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_user WHERE id = %s", (user_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def create(username, password, email=None, real_name=None, phone=None, dept_id=None, auto_approve=False):
        """创建新用户"""
        password_hash = pwd_context.hash(password)
        cursor = get_dict_cursor()
        
        if auto_approve:
            status = 1
            approval_status = 1
        else:
            status = 0
            approval_status = 0
        
        cursor.execute("""
            INSERT INTO sys_user (username, email, password_hash, real_name, phone, status, dept_id, approval_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (username, email, password_hash, real_name, phone, status, dept_id, approval_status))
        get_db().commit()
        user_id = cursor.lastrowid
        cursor.close()
        
        # 为新用户分配默认角色（仅当自动批准时）
        if auto_approve:
            User.assign_default_role(user_id)
        
        return user_id
    
    @staticmethod
    def assign_default_role(user_id):
        """为用户分配默认角色"""
        # 查找或创建普通用户角色
        default_role = Role.get_by_name('user')
        
        if not default_role:
            # 如果不存在普通用户角色，创建一个
            role_id = Role.create('user', '普通用户')
        else:
            role_id = default_role['id']
        
        # 为用户分配角色
        UserRole.assign(user_id, role_id)
    
    @staticmethod
    def update(user_id, data):
        """更新用户信息"""
        cursor = get_dict_cursor()
        fields = []
        values = []
        
        if 'email' in data:
            fields.append('email = %s')
            values.append(data['email'])
        if 'real_name' in data:
            fields.append('real_name = %s')
            values.append(data['real_name'])
        if 'phone' in data:
            fields.append('phone = %s')
            values.append(data['phone'])
        if 'status' in data:
            fields.append('status = %s')
            values.append(data['status'])
        if 'dept_id' in data:
            fields.append('dept_id = %s')
            values.append(data['dept_id'])
        
        if fields:
            values.append(user_id)
            cursor.execute(f"UPDATE sys_user SET {', '.join(fields)} WHERE id = %s", tuple(values))
            get_db().commit()
        
        cursor.close()
    
    @staticmethod
    def update_password(user_id, new_password):
        """更新密码"""
        password_hash = pwd_context.hash(new_password)
        cursor = get_dict_cursor()
        cursor.execute("UPDATE sys_user SET password_hash = %s WHERE id = %s", (password_hash, user_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def update_last_login(user_id):
        """更新最后登录时间"""
        cursor = get_dict_cursor()
        cursor.execute("UPDATE sys_user SET last_login_at = NOW() WHERE id = %s", (user_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def verify_password(password_hash, password):
        """验证密码"""
        return pwd_context.verify(password, password_hash)
    
    @staticmethod
    def get_all(page=1, per_page=20):
        """获取用户列表"""
        offset = (page - 1) * per_page
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_user ORDER BY created_at DESC LIMIT %s OFFSET %s", (per_page, offset))
        users = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) as total FROM sys_user")
        total = cursor.fetchone()['total']
        cursor.close()
        return users, total
    
    @staticmethod
    def get_pending_users(page=1, per_page=20):
        """获取待审批用户列表"""
        offset = (page - 1) * per_page
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT u.*, d.name as dept_name 
            FROM sys_user u
            LEFT JOIN sys_dept d ON u.dept_id = d.id
            WHERE u.approval_status = 0
            ORDER BY u.created_at DESC LIMIT %s OFFSET %s
        """, (per_page, offset))
        users = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) as total FROM sys_user WHERE approval_status = 0")
        total = cursor.fetchone()['total']
        cursor.close()
        return users, total
    
    @staticmethod
    def approve_user(user_id, approved_by=None):
        """批准用户"""
        cursor = get_dict_cursor()
        cursor.execute("""
            UPDATE sys_user 
            SET approval_status = 1, status = 1, approved_by = %s, approved_at = NOW()
            WHERE id = %s AND approval_status = 0
        """, (approved_by, user_id))
        affected = cursor.rowcount
        get_db().commit()
        cursor.close()
        
        if affected > 0:
            User.assign_default_role(user_id)
        
        return affected > 0
    
    @staticmethod
    def reject_user(user_id, reject_reason=None, rejected_by=None):
        """拒绝用户"""
        cursor = get_dict_cursor()
        cursor.execute("""
            UPDATE sys_user 
            SET approval_status = 2, status = 0, reject_reason = %s, approved_by = %s, approved_at = NOW()
            WHERE id = %s AND approval_status = 0
        """, (reject_reason, rejected_by, user_id))
        affected = cursor.rowcount
        get_db().commit()
        cursor.close()
        return affected > 0


class Role:
    """角色模型"""
    
    @staticmethod
    def get_by_name(name):
        """根据名称获取角色"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM roles WHERE name = %s", (name,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_by_id(role_id):
        """根据ID获取角色"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM roles WHERE id = %s", (role_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def create(name, description=''):
        """创建角色"""
        cursor = get_dict_cursor()
        cursor.execute("INSERT INTO roles (name, description, status) VALUES (%s, %s, %s)", (name, description, 1))
        get_db().commit()
        role_id = cursor.lastrowid
        cursor.close()
        return role_id
    
    @staticmethod
    def update(role_id, data):
        """更新角色"""
        cursor = get_dict_cursor()
        fields = []
        values = []
        
        if 'name' in data:
            fields.append('name = %s')
            values.append(data['name'])
        if 'description' in data:
            fields.append('description = %s')
            values.append(data['description'])
        if 'status' in data:
            fields.append('status = %s')
            values.append(data['status'])
        
        if fields:
            values.append(role_id)
            cursor.execute(f"UPDATE roles SET {', '.join(fields)} WHERE id = %s", tuple(values))
            get_db().commit()
        
        cursor.close()
    
    @staticmethod
    def delete(role_id):
        """删除角色"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM roles WHERE id = %s", (role_id,))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_all():
        """获取所有角色"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM roles ORDER BY id")
        roles = cursor.fetchall()
        cursor.close()
        return roles


class Permission:
    """权限模型"""
    
    @staticmethod
    def get_by_code(code):
        """根据权限码获取权限"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM permissions WHERE code = %s", (code,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_by_id(perm_id):
        """根据ID获取权限"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM permissions WHERE id = %s", (perm_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def create(name, code, description='', module=''):
        """创建权限"""
        cursor = get_dict_cursor()
        cursor.execute("INSERT INTO permissions (name, code, description, module) VALUES (%s, %s, %s, %s)", 
                      (name, code, description, module))
        get_db().commit()
        perm_id = cursor.lastrowid
        cursor.close()
        return perm_id
    
    @staticmethod
    def get_all():
        """获取所有权限"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM permissions ORDER BY module, id")
        perms = cursor.fetchall()
        cursor.close()
        return perms
    
    @staticmethod
    def get_by_module():
        """按模块分组获取权限"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM permissions ORDER BY module, id")
        perms = cursor.fetchall()
        
        result = {}
        for perm in perms:
            module = perm['module'] if perm['module'] else '其他'
            if module not in result:
                result[module] = []
            result[module].append(perm)
        
        cursor.close()
        return result


class UserRole:
    """用户角色关联模型"""
    
    @staticmethod
    def assign(user_id, role_id):
        """为用户分配角色"""
        cursor = get_dict_cursor()
        cursor.execute("INSERT IGNORE INTO user_roles (user_id, role_id) VALUES (%s, %s)", (user_id, role_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def remove(user_id, role_id):
        """移除用户角色"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM user_roles WHERE user_id = %s AND role_id = %s", (user_id, role_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_user_roles(user_id):
        """获取用户的角色列表"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT r.* FROM roles r
            JOIN user_roles ur ON r.id = ur.role_id
            WHERE ur.user_id = %s AND r.status = 1
        """, (user_id,))
        roles = cursor.fetchall()
        cursor.close()
        return roles
    
    @staticmethod
    def get_role_users(role_id):
        """获取角色下的用户列表"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT u.* FROM sys_user u
            JOIN user_roles ur ON u.id = ur.user_id
            WHERE ur.role_id = %s AND u.status = 1
        """, (role_id,))
        users = cursor.fetchall()
        cursor.close()
        return users


class RolePermission:
    """角色权限关联模型"""
    
    @staticmethod
    def assign(role_id, permission_id):
        """为角色分配权限"""
        cursor = get_dict_cursor()
        cursor.execute("INSERT IGNORE INTO role_permissions (role_id, permission_id) VALUES (%s, %s)", 
                      (role_id, permission_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def remove(role_id, permission_id):
        """移除角色权限"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM role_permissions WHERE role_id = %s AND permission_id = %s", 
                      (role_id, permission_id))
        get_db().commit()
        cursor.close()
    
    @staticmethod
    def get_role_permissions(role_id):
        """获取角色的权限列表"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT p.* FROM permissions p
            JOIN role_permissions rp ON p.id = rp.permission_id
            WHERE rp.role_id = %s
        """, (role_id,))
        perms = cursor.fetchall()
        cursor.close()
        return perms
    
    @staticmethod
    def get_user_permissions(user_id):
        """获取用户的所有权限"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT DISTINCT p.* FROM permissions p
            JOIN role_permissions rp ON p.id = rp.permission_id
            JOIN user_roles ur ON rp.role_id = ur.role_id
            WHERE ur.user_id = %s
        """, (user_id,))
        perms = cursor.fetchall()
        cursor.close()
        return perms
    
    @staticmethod
    def set_role_permissions(role_id, permission_ids):
        """设置角色的权限（先清空再添加）"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM role_permissions WHERE role_id = %s", (role_id,))
        
        for perm_id in permission_ids:
            cursor.execute("INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)", 
                          (role_id, perm_id))
        
        get_db().commit()
        cursor.close()
