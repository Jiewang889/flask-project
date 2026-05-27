"""
数据库初始化脚本 - 创建认证相关表结构
"""
import pymysql
from passlib.context import CryptContext

# 数据库配置
DB_CONFIG = {
    'host': '121.43.136.162',
    'port': 3310,
    'user': 'rpa_user',
    'password': 'Yzk3NT@#%asd14598',
    'database': 'ysy-rpa-database',
    'charset': 'utf8mb4'
}

# 密码加密上下文（使用pbkdf2_sha256避免bcrypt依赖问题）
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def create_tables(conn):
    """创建认证相关表"""
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    # 创建角色表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS roles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL UNIQUE COMMENT '角色名称',
            description VARCHAR(200) DEFAULT '' COMMENT '角色描述',
            status TINYINT DEFAULT 1 COMMENT '状态: 0-禁用, 1-启用',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_role_name (name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色表';
    """)
    
    # 创建权限表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS permissions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL UNIQUE COMMENT '权限名称',
            code VARCHAR(50) NOT NULL UNIQUE COMMENT '权限标识',
            description VARCHAR(200) DEFAULT '' COMMENT '权限描述',
            module VARCHAR(50) DEFAULT '' COMMENT '所属模块',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_permission_code (code)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='权限表';
    """)
    
    # 创建角色权限关联表（不使用外键约束）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS role_permissions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            role_id INT NOT NULL,
            permission_id INT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_rp_role (role_id),
            INDEX idx_rp_permission (permission_id),
            UNIQUE KEY uk_role_permission (role_id, permission_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色权限关联表';
    """)
    
    # 创建用户表（如果已存在则不创建）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sys_user (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
            email VARCHAR(100) UNIQUE COMMENT '邮箱',
            password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
            real_name VARCHAR(50) DEFAULT '' COMMENT '真实姓名',
            phone VARCHAR(20) DEFAULT '' COMMENT '手机号',
            status TINYINT DEFAULT 1 COMMENT '状态: 0-禁用, 1-启用',
            last_login_at DATETIME NULL COMMENT '最后登录时间',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_username (username),
            INDEX idx_email (email)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
    """)
    
    # 创建用户角色关联表（不使用外键约束）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_roles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            role_id INT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_ur_user (user_id),
            INDEX idx_ur_role (role_id),
            UNIQUE KEY uk_user_role (user_id, role_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户角色关联表';
    """)
    
    conn.commit()
    cursor.close()
    print("[INFO] 表结构创建完成")


def insert_initial_data(conn):
    """插入初始数据"""
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    # 插入默认角色
    roles = [
        ('admin', '超级管理员', 1),
        ('manager', '管理员', 1),
        ('operator', '操作员', 1),
        ('viewer', '查看者', 1)
    ]
    
    for name, desc, status in roles:
        cursor.execute("""
            INSERT IGNORE INTO roles (name, description, status)
            VALUES (%s, %s, %s)
        """, (name, desc, status))
    
    # 插入默认权限
    permissions = [
        ('用户管理', 'user_manage', '管理用户信息', '系统管理'),
        ('角色管理', 'role_manage', '管理角色信息', '系统管理'),
        ('权限管理', 'permission_manage', '管理权限配置', '系统管理'),
        ('数据查看', 'data_view', '查看数据', '数据权限'),
        ('数据导出', 'data_export', '导出数据', '数据权限'),
        ('数据导入', 'data_import', '导入数据', '数据权限'),
        ('文件上传', 'file_upload', '上传文件', '文件管理'),
        ('文件下载', 'file_download', '下载文件', '文件管理'),
        ('文件删除', 'file_delete', '删除文件', '文件管理'),
        ('直播管理', 'live_manage', '管理直播数据', '业务管理'),
        ('游戏截图', 'game_screenshot', '游戏截图功能', '业务管理'),
        ('黑号管理', 'blackuser_manage', '管理黑号库', '业务管理'),
        ('法务管理', 'legal_manage', '法务相关功能', '业务管理'),
        ('报表查看', 'report_view', '查看报表', '报表中心'),
        ('报表导出', 'report_export', '导出报表', '报表中心')
    ]
    
    for name, code, desc, module in permissions:
        cursor.execute("""
            INSERT IGNORE INTO permissions (name, code, description, module)
            VALUES (%s, %s, %s, %s)
        """, (name, code, desc, module))
    
    # 为超级管理员分配所有权限
    cursor.execute("SELECT id FROM roles WHERE name = 'admin'")
    admin_role_id = cursor.fetchone()['id']
    
    cursor.execute("SELECT id FROM permissions")
    permission_ids = [row['id'] for row in cursor.fetchall()]
    
    for perm_id in permission_ids:
        cursor.execute("""
            INSERT IGNORE INTO role_permissions (role_id, permission_id)
            VALUES (%s, %s)
        """, (admin_role_id, perm_id))
    
    # 为管理员分配部分权限
    cursor.execute("SELECT id FROM roles WHERE name = 'manager'")
    manager_role_id = cursor.fetchone()['id']
    
    manager_perms = ['user_manage', 'role_manage', 'data_view', 'data_export', 'file_upload', 'file_download', 'live_manage', 'report_view', 'report_export']
    for perm_code in manager_perms:
        cursor.execute("SELECT id FROM permissions WHERE code = %s", (perm_code,))
        perm = cursor.fetchone()
        if perm:
            cursor.execute("""
                INSERT IGNORE INTO role_permissions (role_id, permission_id)
                VALUES (%s, %s)
            """, (manager_role_id, perm['id']))
    
    # 为操作员分配基础权限
    cursor.execute("SELECT id FROM roles WHERE name = 'operator'")
    operator_role_id = cursor.fetchone()['id']
    
    operator_perms = ['data_view', 'data_export', 'data_import', 'file_upload', 'file_download', 'live_manage', 'game_screenshot', 'blackuser_manage']
    for perm_code in operator_perms:
        cursor.execute("SELECT id FROM permissions WHERE code = %s", (perm_code,))
        perm = cursor.fetchone()
        if perm:
            cursor.execute("""
                INSERT IGNORE INTO role_permissions (role_id, permission_id)
                VALUES (%s, %s)
            """, (operator_role_id, perm['id']))
    
    # 为查看者分配只读权限
    cursor.execute("SELECT id FROM roles WHERE name = 'viewer'")
    viewer_role_id = cursor.fetchone()['id']
    
    viewer_perms = ['data_view', 'report_view', 'file_download']
    for perm_code in viewer_perms:
        cursor.execute("SELECT id FROM permissions WHERE code = %s", (perm_code,))
        perm = cursor.fetchone()
        if perm:
            cursor.execute("""
                INSERT IGNORE INTO role_permissions (role_id, permission_id)
                VALUES (%s, %s)
            """, (viewer_role_id, perm['id']))
    
    # 创建默认管理员用户
    admin_password = pwd_context.hash('admin123')
    cursor.execute("""
        INSERT IGNORE INTO sys_user (username, email, password_hash, real_name, status)
        VALUES (%s, %s, %s, %s, %s)
    """, ('admin', 'admin@example.com', admin_password, '超级管理员', 1))
    
    # 为管理员用户分配admin角色
    cursor.execute("SELECT id FROM sys_user WHERE username = 'admin'")
    admin_user_id = cursor.fetchone()['id']
    cursor.execute("""
        INSERT IGNORE INTO user_roles (user_id, role_id)
        VALUES (%s, %s)
    """, (admin_user_id, admin_role_id))
    
    conn.commit()
    cursor.close()
    print("[INFO] 初始数据插入完成")
    print("[INFO] 默认管理员账号: admin / admin123")


def main():
    try:
        # 连接数据库
        conn = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database'],
            charset=DB_CONFIG['charset']
        )
        
        print("[INFO] 开始初始化认证数据库...")
        
        # 创建表结构
        create_tables(conn)
        
        # 插入初始数据
        insert_initial_data(conn)
        
        conn.close()
        print("[INFO] 认证数据库初始化完成!")
        
    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()