"""
全局搜索路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps

from app.models_search import SearchService
from app.utils import get_menu_data

search_bp = Blueprint('search', __name__)


def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@search_bp.route('/search', methods=['GET'])
@login_required
def search_page():
    """搜索页面"""
    keyword = request.args.get('q', '')
    results = {}
    total = 0
    
    if keyword:
        results = SearchService.search(keyword)
        total = results['total']
    
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    
    return render_template('search/search_results.html',
                          keyword=keyword,
                          results=results,
                          total=total,
                          menu_data=menu_data)


@search_bp.route('/api/search', methods=['GET'])
@login_required
def api_search():
    """搜索API"""
    keyword = request.args.get('q', '')
    limit = int(request.args.get('limit', 20))
    
    results = SearchService.search(keyword, limit)
    
    return jsonify({
        'code': 0,
        'data': results
    })


@search_bp.route('/api/search/suggestions', methods=['GET'])
@login_required
def search_suggestions():
    """搜索建议API"""
    keyword = request.args.get('q', '')
    limit = int(request.args.get('limit', 5))
    
    suggestions = SearchService.search_suggestions(keyword, limit)
    
    return jsonify({
        'code': 0,
        'data': suggestions
    })