"""
检查最新的任务操作历史记录
"""
import os
os.environ['FLASK_ENV'] = 'testing'

from app import create_app
from app.models_task import Task
import json

app = create_app()

with app.app_context():
    # 获取任务22的最新历史记录
    print("=== 任务22的操作历史记录 ===")
    history = Task.get_history(22)
    
    if history:
        # 按时间排序（最新的在前面）
        history_sorted = sorted(history, key=lambda x: x.get('created_at', ''), reverse=True)
        
        for h in history_sorted[:5]:  # 只显示最近5条
            print(f"\n时间: {h.get('created_at')}")
            print(f"操作: {h.get('action')}")
            print(f"字段: {h.get('field_name')}")
            
            if h.get('field_name') == '批量修改' and h.get('new_value'):
                try:
                    changes = json.loads(h.get('new_value'))
                    print("变更详情:")
                    for change in changes:
                        field_name = change.get('field_name')
                        old_val = change.get('old_value')
                        new_val = change.get('new_value')
                        print(f"  {field_name}: {old_val} -> {new_val}")
                except:
                    print(f"新值: {h.get('new_value')}")
            else:
                print(f"旧值: {h.get('old_value')}")
                print(f"新值: {h.get('new_value')}")
    else:
        print("没有找到历史记录")
