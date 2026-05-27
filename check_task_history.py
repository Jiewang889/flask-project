"""
检查 task_history 表结构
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

def check_task_history():
    """检查 task_history 表结构"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()

        print("=== task_history表结构 ===")
        cursor.execute("DESCRIBE task_history")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  {col[0]}: {col[1]}")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"检查失败: {e}")

if __name__ == '__main__':
    check_task_history()
