#!/usr/bin/env python
"""检查菜单数据"""

from app import create_app
from app.models_auth import get_dict_cursor

app = create_app()
with app.app_context():
    cursor = get_dict_cursor()
    cursor.execute('SELECT * FROM sys_menu WHERE parent_id > 0')
    result = cursor.fetchall()
    print('子菜单数量:', len(result))
    for item in result:
        print(f"{item['name']}: {item['url']}")