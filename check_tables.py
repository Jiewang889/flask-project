"""
检查数据库中所有tasks相关的表和字段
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

def check_tables():
    """检查所有表"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 查看所有表
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print("=== 数据库中的所有表 ===")
        for table in tables:
            print(f"  - {table[0]}")

        # 查看tasks表结构
        print("\n=== tasks表结构 ===")
        cursor.execute("DESCRIBE tasks")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  {col[0]}: {col[1]}")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"检查失败: {e}")

if __name__ == '__main__':
    check_tables()
