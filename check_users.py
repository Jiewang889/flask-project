import pymysql

conn = pymysql.connect(
    host='121.43.136.162',
    port=3310,
    user='rpa_user',
    password='Yzk3NT@#%asd14598',
    database='ysy-rpa-database'
)
cursor = conn.cursor(pymysql.cursors.DictCursor)

cursor.execute('SELECT id, username, real_name, approval_status FROM sys_user')
users = cursor.fetchall()

print('所有用户状态:')
print('-' * 50)
for u in users:
    status = {0: '待审批', 1: '已通过', 2: '已拒绝'}.get(u['approval_status'], '未知')
    print('ID: %2d | 用户名: %10s | 姓名: %8s | 审批状态: %s' % (
        u['id'], u['username'], u.get('real_name', ''), status
    ))

conn.close()
