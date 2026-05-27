import pymysql

conn = pymysql.connect(
    host='121.43.136.162',
    port=3310,
    user='rpa_user',
    password='Yzk3NT@#%asd14598',
    database='ysy-rpa-database'
)
cursor = conn.cursor(pymysql.cursors.DictCursor)

cursor.execute('''
    SELECT u.*, d.name as dept_name 
    FROM sys_user u
    LEFT JOIN sys_dept d ON u.dept_id = d.id
    WHERE u.approval_status = 0
    ORDER BY u.created_at DESC
''')
users = cursor.fetchall()
print(f'待审批用户数量: {len(users)}')
for user in users:
    print(f"  - {user['username']} ({user.get('real_name', 'N/A')}) - {user['created_at']}")

conn.close()
