"""
部门和用户申请表初始化脚本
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


def create_tables(conn):
    """创建部门和用户申请表"""
    cursor = conn.cursor()
    
    # 创建部门表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE COMMENT '部门名称',
            description VARCHAR(200) DEFAULT '' COMMENT '部门描述',
            status TINYINT DEFAULT 1 COMMENT '状态: 0-禁用, 1-启用',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_dept_name (name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='部门表';
    """)
    
    # 创建用户申请表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_applications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            real_name VARCHAR(50) NOT NULL COMMENT '真实姓名',
            phone VARCHAR(20) NOT NULL COMMENT '手机号',
            email VARCHAR(100) NOT NULL COMMENT '邮箱',
            dept_id INT NOT NULL COMMENT '部门ID',
            username VARCHAR(50) DEFAULT '' COMMENT '期望用户名',
            status TINYINT DEFAULT 0 COMMENT '状态: 0-待审核, 1-已批准, 2-已拒绝',
            reject_reason VARCHAR(500) DEFAULT '' COMMENT '拒绝原因',
            approved_by INT DEFAULT NULL COMMENT '审批人ID',
            approved_at DATETIME NULL COMMENT '审批时间',
            rejected_by INT DEFAULT NULL COMMENT '拒绝人ID',
            rejected_at DATETIME NULL COMMENT '拒绝时间',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_app_status (status),
            INDEX idx_app_dept (dept_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户申请表';
    """)
    
    # 为sys_user表添加dept_id字段（如果不存在）
    cursor.execute("SELECT COUNT(*) as cnt FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'sys_user' AND COLUMN_NAME = 'dept_id'")
    if cursor.fetchone()[0] == 0:
        cursor.execute("ALTER TABLE sys_user ADD COLUMN dept_id INT DEFAULT NULL COMMENT '部门ID'")
        cursor.execute("ALTER TABLE sys_user ADD INDEX idx_user_dept (dept_id)")
    
    conn.commit()
    cursor.close()
    print("[INFO] 表结构创建完成")


def insert_initial_departments(conn):
    """插入初始部门数据"""
    cursor = conn.cursor()
    
    departments = [
        ('技术部', '负责系统开发和维护'),
        ('产品部', '负责产品设计和需求分析'),
        ('运营部', '负责日常运营和活动策划'),
        ('财务部', '负责财务核算和报表'),
        ('人力资源部', '负责人员招聘和培训'),
        ('市场部', '负责市场推广和品牌建设'),
        ('客服部', '负责客户服务和问题处理'),
        ('行政部', '负责行政事务和后勤保障')
    ]
    
    for name, desc in departments:
        cursor.execute("INSERT IGNORE INTO departments (name, description) VALUES (%s, %s)", (name, desc))
    
    conn.commit()
    cursor.close()
    print("[INFO] 初始部门数据插入完成")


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
        
        print("[INFO] 开始初始化部门和申请表...")
        
        create_tables(conn)
        insert_initial_departments(conn)
        
        conn.close()
        print("[INFO] 初始化完成!")
        
    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()