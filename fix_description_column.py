"""
修复任务表缺少的description字段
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

def fix_description_column():
    """添加description字段到tasks表"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 检查description字段是否存在
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.columns
            WHERE table_schema = %s
            AND table_name = 'tasks'
            AND column_name = 'description'
        """, (DB_CONFIG['database'],))
        result = cursor.fetchone()

        if result and result[0] > 0:
            print("description字段已存在，无需修复")
        else:
            # 添加description字段
            cursor.execute("""
                ALTER TABLE tasks ADD COLUMN description TEXT NOT NULL COMMENT '任务描述' AFTER dept_id
            """)
            conn.commit()
            print("成功添加description字段")

        cursor.close()
        conn.close()
        print("数据库修复完成！")
    except Exception as e:
        print(f"修复失败: {e}")

if __name__ == '__main__':
    fix_description_column()
