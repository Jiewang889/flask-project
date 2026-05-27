"""
初始化账号审批功能的数据库表结构
"""
import pymysql

# 数据库配置
DB_CONFIG = {
    'host': '121.43.136.162',
    'port': 3310,
    'user': 'rpa_user',
    'password': 'Yzk3NT@#%asd14598',
    'database': 'ysy-rpa-database',
    'charset': 'utf8mb4'
}


def add_approval_column(conn):
    """在sys_user表中添加审批状态字段"""
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    # 检查字段是否已存在
    cursor.execute("SHOW COLUMNS FROM sys_user LIKE 'approval_status'")
    if cursor.fetchone():
        print("[INFO] approval_status字段已存在，跳过添加")
    else:
        cursor.execute("""
            ALTER TABLE sys_user 
            ADD COLUMN approval_status TINYINT DEFAULT 0 COMMENT '审批状态: 0-待审批, 1-已通过, 2-已拒绝'
        """)
        print("[INFO] 成功添加approval_status字段")
    
    # 添加审批相关字段
    cursor.execute("SHOW COLUMNS FROM sys_user LIKE 'approved_by'")
    if not cursor.fetchone():
        cursor.execute("""
            ALTER TABLE sys_user 
            ADD COLUMN approved_by INT DEFAULT NULL COMMENT '审批人ID',
            ADD COLUMN approved_at DATETIME NULL COMMENT '审批时间',
            ADD COLUMN reject_reason VARCHAR(500) DEFAULT '' COMMENT '拒绝原因'
        """)
        print("[INFO] 成功添加审批相关字段")
    else:
        print("[INFO] 审批相关字段已存在，跳过添加")
    
    conn.commit()
    cursor.close()


def add_approval_permission(conn):
    """添加账号审批权限"""
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    cursor.execute("SELECT COUNT(*) as cnt FROM permissions WHERE code = 'user_approval'")
    if cursor.fetchone()['cnt'] == 0:
        cursor.execute("""
            INSERT INTO permissions (name, code, description, module)
            VALUES (%s, %s, %s, %s)
        """, ('账号审批', 'user_approval', '审批新注册用户账号', '系统管理'))
        print("[INFO] 成功添加账号审批权限")
        
        # 为管理员角色分配审批权限
        cursor.execute("SELECT id FROM roles WHERE name = 'admin'")
        admin_role_id = cursor.fetchone()['id']
        
        cursor.execute("SELECT id FROM permissions WHERE code = 'user_approval'")
        perm_id = cursor.fetchone()['id']
        
        cursor.execute("""
            INSERT IGNORE INTO role_permissions (role_id, permission_id)
            VALUES (%s, %s)
        """, (admin_role_id, perm_id))
        print("[INFO] 成功为管理员分配账号审批权限")
    else:
        print("[INFO] 账号审批权限已存在")
    
    conn.commit()
    cursor.close()


def main():
    try:
        conn = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database'],
            charset=DB_CONFIG['charset']
        )
        
        print("[INFO] 开始初始化账号审批功能...")
        
        # 添加审批状态字段
        add_approval_column(conn)
        
        # 添加审批权限
        add_approval_permission(conn)
        
        conn.close()
        print("[INFO] 账号审批功能初始化完成!")
        
    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()