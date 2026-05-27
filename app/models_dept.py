"""
部门管理相关的数据模型
"""
from flask import current_app
import pymysql

def get_db():
    """获取数据库连接（带连接检查和自动重连）"""
    db = current_app.mysql
    
    if db is None:
        raise RuntimeError("数据库连接未初始化")
    
    try:
        # 检查连接是否有效
        db.ping(reconnect=True)
        return db
    except Exception as e:
        # 连接失效，重新创建
        try:
            db = pymysql.connect(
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
            current_app.mysql = db
            return db
        except Exception as re:
            raise RuntimeError(f"无法重新建立数据库连接: {str(re)}") from e

def get_dict_cursor():
    """获取字典格式的游标"""
    return get_db().cursor(pymysql.cursors.DictCursor)


class Department:
    """部门模型"""
    
    @staticmethod
    def get_all():
        """获取所有部门"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_dept ORDER BY id")
        depts = cursor.fetchall()
        cursor.close()
        return depts
    
    @staticmethod
    def get_by_id(dept_id):
        """根据ID获取部门"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_dept WHERE id = %s", (dept_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def get_by_name(name):
        """根据名称获取部门"""
        cursor = get_dict_cursor()
        cursor.execute("SELECT * FROM sys_dept WHERE name = %s", (name,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def create(name, description=''):
        """创建部门"""
        cursor = get_dict_cursor()
        cursor.execute("INSERT INTO sys_dept (name, description, status) VALUES (%s, %s, %s)", 
                      (name, description, 1))
        get_db().commit()
        dept_id = cursor.lastrowid
        cursor.close()
        return dept_id
    
    @staticmethod
    def update(dept_id, data):
        """更新部门"""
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
            values.append(dept_id)
            cursor.execute(f"UPDATE sys_dept SET {', '.join(fields)} WHERE id = %s", tuple(values))
            get_db().commit()
        
        cursor.close()
    
    @staticmethod
    def delete(dept_id):
        """删除部门"""
        cursor = get_dict_cursor()
        cursor.execute("DELETE FROM sys_dept WHERE id = %s", (dept_id,))
        get_db().commit()
        cursor.close()


class UserApplication:
    """用户申请模型"""
    
    @staticmethod
    def apply(real_name, phone, email, dept_id, username=None):
        """提交账号申请"""
        # 验证部门是否存在
        dept = Department.get_by_id(dept_id)
        if not dept:
            return False, '部门不存在'
        
        # 检查同部门同姓名是否已存在（包括已注册用户和待审核申请）
        cursor = get_dict_cursor()
        
        # 检查已注册用户
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM sys_user 
            WHERE real_name = %s AND dept_id = %s AND status = 1
        """, (real_name, dept_id))
        if cursor.fetchone()['cnt'] > 0:
            cursor.close()
            return False, '同部门已存在同名用户'
        
        # 检查待审核申请
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM user_applications 
            WHERE real_name = %s AND dept_id = %s AND status IN (0, 1)
        """, (real_name, dept_id))
        if cursor.fetchone()['cnt'] > 0:
            cursor.close()
            return False, '同部门已有同名用户申请待审核'
        
        # 检查邮箱是否已使用
        cursor.execute("SELECT COUNT(*) as cnt FROM sys_user WHERE email = %s", (email,))
        if cursor.fetchone()['cnt'] > 0:
            cursor.close()
            return False, '该邮箱已被注册'
        
        # 检查手机号是否已使用
        cursor.execute("SELECT COUNT(*) as cnt FROM sys_user WHERE phone = %s", (phone,))
        if cursor.fetchone()['cnt'] > 0:
            cursor.close()
            return False, '该手机号已被注册'
        
        # 创建申请记录
        cursor.execute("""
            INSERT INTO user_applications (real_name, phone, email, dept_id, username, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (real_name, phone, email, dept_id, username, 0))
        get_db().commit()
        app_id = cursor.lastrowid
        cursor.close()
        
        return True, app_id
    
    @staticmethod
    def get_all(status=None, page=1, per_page=20):
        """获取申请列表"""
        offset = (page - 1) * per_page
        cursor = get_dict_cursor()
        
        if status is not None:
            cursor.execute("""
                SELECT ua.*, d.name as dept_name 
                FROM user_applications ua
                LEFT JOIN sys_dept d ON ua.dept_id = d.id
                WHERE ua.status = %s
                ORDER BY ua.created_at DESC LIMIT %s OFFSET %s
            """, (status, per_page, offset))
        else:
            cursor.execute("""
                SELECT ua.*, d.name as dept_name 
                FROM user_applications ua
                LEFT JOIN sys_dept d ON ua.dept_id = d.id
                ORDER BY ua.created_at DESC LIMIT %s OFFSET %s
            """, (per_page, offset))
        
        apps = cursor.fetchall()
        
        if status is not None:
            cursor.execute("SELECT COUNT(*) as total FROM user_applications WHERE status = %s", (status,))
        else:
            cursor.execute("SELECT COUNT(*) as total FROM user_applications")
        
        total = cursor.fetchone()['total']
        cursor.close()
        
        return apps, total
    
    @staticmethod
    def get_by_id(app_id):
        """根据ID获取申请"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT ua.*, d.name as dept_name 
            FROM user_applications ua
            LEFT JOIN sys_dept d ON ua.dept_id = d.id
            WHERE ua.id = %s
        """, (app_id,))
        result = cursor.fetchone()
        cursor.close()
        return result
    
    @staticmethod
    def approve(app_id, approved_by=None):
        """批准申请"""
        from app.models_auth import User
        
        app = UserApplication.get_by_id(app_id)
        if not app:
            return False, '申请不存在'
        
        if app['status'] != 0:
            return False, '申请状态不允许操作'
        
        # 生成用户名（使用姓名拼音或手机号）
        username = app['username'] or app['phone'][-8:]
        
        # 检查用户名是否已存在
        if User.get_by_username(username):
            # 如果用户名重复，添加数字后缀
            suffix = 1
            while User.get_by_username(f"{username}{suffix}"):
                suffix += 1
            username = f"{username}{suffix}"
        
        # 创建用户（默认密码为手机号后6位）
        password = app['phone'][-6:]
        user_id = User.create(
            username=username,
            password=password,
            email=app['email'],
            real_name=app['real_name'],
            phone=app['phone'],
            dept_id=app['dept_id']
        )
        
        # 更新申请状态
        cursor = get_dict_cursor()
        cursor.execute("""
            UPDATE user_applications 
            SET status = 1, approved_by = %s, approved_at = NOW(), username = %s
            WHERE id = %s
        """, (approved_by, username, app_id))
        get_db().commit()
        cursor.close()
        
        return True, {'user_id': user_id, 'username': username, 'password': password}
    
    @staticmethod
    def reject(app_id, reject_reason=None, rejected_by=None):
        """拒绝申请"""
        app = UserApplication.get_by_id(app_id)
        if not app:
            return False, '申请不存在'
        
        if app['status'] != 0:
            return False, '申请状态不允许操作'
        
        cursor = get_dict_cursor()
        cursor.execute("""
            UPDATE user_applications 
            SET status = 2, reject_reason = %s, rejected_by = %s, rejected_at = NOW()
            WHERE id = %s
        """, (reject_reason, rejected_by, app_id))
        get_db().commit()
        cursor.close()
        
        return True, '申请已拒绝'