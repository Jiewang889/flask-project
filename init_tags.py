"""
初始化Bug标签表
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app

app = create_app()

with app.app_context():
    from app.models_bug_tag import BugTag
    from app.models_comment import Comment
    
    print("Initializing bug_tags table...")
    BugTag.ensure_table_exists()
    
    print("Initializing bug_tag_relations table...")
    BugTag.ensure_bug_tag_rel_table_exists()
    
    print("Initializing default tags...")
    BugTag.init_default_tags()
    
    print("Initializing comments table...")
    Comment.ensure_table_exists()
    
    print("All tables initialized successfully!")