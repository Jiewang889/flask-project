import pymysql

conn = pymysql.connect(
    host='121.43.136.162',
    port=3310,
    user='rpa_user',
    password='Yzk3NT@#%asd14598',
    database='ysy-rpa-database'
)
cursor = conn.cursor(pymysql.cursors.DictCursor)

# 将 admin 用户设置为已通过审批
cursor.execute('UPDATE sys_user SET approval_status = 1 WHERE username = "admin"')
print(f'更新 admin 用户状态: {cursor.rowcount} 条记录')

conn.commit()
conn.close()

print('修复完成！')
