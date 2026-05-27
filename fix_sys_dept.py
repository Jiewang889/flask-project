"""
修复 sys_dept 表缺少的 description 字段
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

def fix_sys_dept():
    """添加 description 字段到 sys_dept 表"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 查看 sys_dept 表结构
        print("=== sys_dept 表结构 ===")
        cursor.execute("DESCRIBE sys_dept")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  {col[0]}: {col[1]}")

        # 检查 description 字段是否存在
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.columns
            WHERE table_schema = %s
            AND table_name = 'sys_dept'
            AND column_name = 'description'
        """, (DB_CONFIG['database'],))
        result = cursor.fetchone()

        if result and result[0] > 0:
            print("\ndescription 字段已存在，无需修复")
        else:
            # 添加 description 字段
            cursor.execute("""
                ALTER TABLE sys_dept ADD COLUMN description VARCHAR(500) DEFAULT NULL COMMENT '部门描述'
            """)
            conn.commit()
            print("\n成功添加 description 字段到 sys_dept 表")

        cursor.close()
        conn.close()
        print("\n数据库修复完成！")
    except Exception as e:
        print(f"修复失败: {e}")

if __name__ == '__main__':
    fix_sys_dept()
