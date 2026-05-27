"""
全局搜索服务模块
支持跨模块搜索任务、Bug、改进建议
"""
from app.models_auth import get_dict_cursor


class SearchService:
    """搜索服务"""
    
    @staticmethod
    def search(keyword, limit=20):
        """全局搜索"""
        results = {
            'tasks': [],
            'bugs': [],
            'improvements': [],
            'total': 0
        }
        
        if not keyword or not keyword.strip():
            return results
        
        keyword = f"%{keyword.strip()}%"
        
        # 搜索任务
        results['tasks'] = SearchService._search_tasks(keyword, limit//3)
        
        # 搜索Bug
        results['bugs'] = SearchService._search_bugs(keyword, limit//3)
        
        # 搜索改进建议
        results['improvements'] = SearchService._search_improvements(keyword, limit//3)
        
        results['total'] = len(results['tasks']) + len(results['bugs']) + len(results['improvements'])
        
        return results
    
    @staticmethod
    def _search_tasks(keyword, limit=10):
        """搜索任务"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT t.id, t.description, t.status, t.priority, 
                   t.created_at, u.real_name as initiator_name,
                   d.name as dept_name
            FROM tasks t
            LEFT JOIN sys_user u ON t.initiator_id = u.id
            LEFT JOIN sys_dept d ON t.dept_id = d.id
            WHERE t.description LIKE %s
            ORDER BY t.created_at DESC
            LIMIT %s
        """, (keyword, limit))
        results = cursor.fetchall()
        cursor.close()
        
        for r in results:
            r['type'] = 'task'
            r['type_label'] = '任务'
            r['url'] = f'/tasks/{r["id"]}'
        
        return results
    
    @staticmethod
    def _search_bugs(keyword, limit=10):
        """搜索Bug"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT b.id, b.title, b.description, b.status, b.severity,
                   b.created_at, u.real_name as reporter_name,
                   t.description as task_desc
            FROM bugs b
            LEFT JOIN sys_user u ON b.reporter_id = u.id
            LEFT JOIN tasks t ON b.task_id = t.id
            WHERE b.title LIKE %s OR b.description LIKE %s
            ORDER BY b.created_at DESC
            LIMIT %s
        """, (keyword, keyword, limit))
        results = cursor.fetchall()
        cursor.close()
        
        for r in results:
            r['type'] = 'bug'
            r['type_label'] = 'Bug'
            r['url'] = f'/bugs/{r["id"]}'
        
        return results
    
    @staticmethod
    def _search_improvements(keyword, limit=10):
        """搜索改进建议"""
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT i.id, i.title, i.description, i.status,
                   i.created_at, u.real_name as proposer_name,
                   t.description as task_desc
            FROM improvements i
            LEFT JOIN sys_user u ON i.proposer_id = u.id
            LEFT JOIN tasks t ON i.task_id = t.id
            WHERE i.title LIKE %s OR i.description LIKE %s
            ORDER BY i.created_at DESC
            LIMIT %s
        """, (keyword, keyword, limit))
        results = cursor.fetchall()
        cursor.close()
        
        for r in results:
            r['type'] = 'improvement'
            r['type_label'] = '改进建议'
            r['url'] = f'/improvements/{r["id"]}'
        
        return results
    
    @staticmethod
    def search_suggestions(keyword, limit=5):
        """获取搜索建议"""
        if not keyword or not keyword.strip():
            return []
        
        keyword = f"%{keyword.strip()}%"
        suggestions = []
        
        # 搜索任务标题
        cursor = get_dict_cursor()
        cursor.execute("""
            SELECT DISTINCT CONCAT('任务: ', SUBSTRING(description, 1, 50)) as suggestion
            FROM tasks
            WHERE description LIKE %s
            LIMIT %s
        """, (keyword, limit))
        suggestions.extend([r['suggestion'] for r in cursor.fetchall()])
        
        # 搜索Bug标题
        cursor.execute("""
            SELECT DISTINCT CONCAT('Bug: ', SUBSTRING(title, 1, 50)) as suggestion
            FROM bugs
            WHERE title LIKE %s
            LIMIT %s
        """, (keyword, limit))
        suggestions.extend([r['suggestion'] for r in cursor.fetchall()])
        
        # 搜索改进建议标题
        cursor.execute("""
            SELECT DISTINCT CONCAT('改进: ', SUBSTRING(title, 1, 50)) as suggestion
            FROM improvements
            WHERE title LIKE %s
            LIMIT %s
        """, (keyword, limit))
        suggestions.extend([r['suggestion'] for r in cursor.fetchall()])
        
        cursor.close()
        
        return suggestions[:limit]