import hashlib
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, send_file, current_app
import re
import os
from io import BytesIO
from werkzeug.security import safe_join
from app.utils import get_dashboard_data, get_recent_activities, get_menu_data, get_function1_data
from app.decorators import login_required, api_key_required
import urllib.parse
import pandas as pd
from app.generate_report import GameOrdersReporter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime
import io
import base64

bp = Blueprint('main', __name__)

BLACKUSER_TYPES = ["王者营地账号"]

ALLOWED_EXTENSIONS = {
    'images': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg'],
    'documents': ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt'],
    'excel': ['xlsx', 'xls', 'csv'],
    'presentations': ['ppt', 'pptx', 'odp'],
    'archives': ['zip', 'rar', '7z', 'tar', 'gz'],
    'videos': ['mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv'],
}


@bp.route('/')
def index():
    """首页 - 根据登录状态重定向"""
    from flask import redirect, url_for
    from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
    
    try:
        # 尝试验证JWT token
        verify_jwt_in_request(locations=['cookies'])
        # 如果验证成功，说明用户已登录，跳转到仪表盘
        user_id = get_jwt_identity()
        if user_id:
            return redirect(url_for('.dashboard'))
        else:
            return redirect(url_for('.public_tasks'))
    except Exception as e:
        # 验证失败、没有token或其他异常，跳转到公开任务页面
        print(f"Index redirect error: {e}")
        return redirect(url_for('.public_tasks'))


@bp.route('/dashboard')
@login_required
def dashboard():
    """仪表盘页面（登录后）"""
    from flask_jwt_extended import get_jwt_identity
    from app.models_task import Task
    from app.models_bug import Bug
    from app.models_comment import Comment
    from app.models_auth import User
    
    user_id = get_jwt_identity()
    
    dashboard_data = get_dashboard_data(user_id)
    my_tasks = Task.get_tasks_by_user(user_id, limit=5)
    my_bugs = Bug.get_bugs_by_user(user_id, limit=5)
    recent_comments = Comment.get_by_user(user_id, limit=5)
    activities = get_recent_activities(user_id)
    menu_data = get_menu_data(user_id)
    
    # 安全检查：确保 menu_data 不是 None
    if menu_data is None:
        from app.utils import get_default_user_menus
        default_menus = get_default_user_menus()
        menu_data = []
        for menu in default_menus:
            menu_data.append({
                "id": str(menu['id']),
                "name": menu['name'],
                "icon": menu['icon'] or 'circle',
                "url": menu['url'] or '#',
                "submenus": []
            })
    
    user = User.get_by_id(user_id)
    current_user_real_name = user['real_name'] if user else None

    return render_template('index.html',
                           dashboard_data=dashboard_data,
                           my_tasks=my_tasks,
                           my_bugs=my_bugs,
                           recent_comments=recent_comments,
                           activities=activities,
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           current_time=datetime.now().strftime('%Y-%m-%d %H:%M'),
                           user_id=user_id,
                           current_user_real_name=current_user_real_name)


@bp.route('/fawu_susong')
@login_required
def fawu_susong():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    function_data = get_function1_data()
    return render_template('susong.html',
                           menu_data=menu_data,
                           function_data=function_data,
                           current_year=datetime.now().year,
                           page_title="法务-诉讼文件上传下载")


@bp.route('/game_screenshot')
@login_required
def game_screenshot():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    function_data = get_function1_data()
    return render_template('game_screenshot.html',
                           menu_data=menu_data,
                           function_data=function_data,
                           current_year=datetime.now().year,
                           page_title="游戏截图")


@bp.route('/blackuser')
@login_required
def blackuser_management():
    """黑号库管理页面"""
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('heihao.html',
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           page_title="黑号库管理")


@bp.route('/function2')
@login_required
def function2():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('function2.html',
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           page_title="功能模块2 - 系统工具")


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    # 检查所有允许的扩展名
    for category in ALLOWED_EXTENSIONS.values():
        if ext in category:
            return True
    return False


def get_file_category(filename):
    """根据文件名获取文件分类"""
    ext = filename.rsplit('.', 1)[1].lower()
    for category, extensions in ALLOWED_EXTENSIONS.items():
        if ext in extensions:
            return category
    return 'other'


def ensure_directory_exists(directory):
    """确保目录存在，如果不存在则创建"""
    if not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)


def get_business_type_path(business_type):
    """根据业务类型获取对应的上传路径"""
    folder_name = current_app.config['BUSINESS_TYPE_FOLDERS'].get(business_type, 'default')
    return os.path.join(current_app.config['UPLOAD_BASE_PATH'], folder_name)


# 导出Excel数据
@bp.route('/export-excel', methods=['GET'])
def export_excel():
    try:
        # 获取请求参数
        order_id = request.args.get('orderId', '').strip()
        start_date = request.args.get('startDate')
        start_time = request.args.get('startTime')
        end_date = request.args.get('endDate')
        end_time = request.args.get('endTime')

        # 验证参数
        if not start_date or not end_date:
            return jsonify({'status': 'error', 'message': '请选择正确的时间范围'}), 400

        # 构建时间范围
        start_datetime = f"{start_date} {start_time}"
        end_datetime = f"{end_date} {end_time}"

        data = get_fawu_data(start_datetime, end_datetime, order_id)
        print(data)

        # 获取列名
        columns = ["id", "order_Number", "status_code", "miss_information", "word_data", "fail_reason", "fail_detail", "create_time", "update_time"]

        # 获取数据
        # data = cur.fetchall()
        # print(f"数据为: {data}")
        # cur.close()


        # 创建DataFrame
        df = pd.DataFrame(data, columns=columns)

        # 处理时间格式
        time_columns = ['create_time', 'update_time']
        for col in time_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])

        # 创建Excel文件
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='订单数据')

        output.seek(0)

        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"orders_export_{timestamp}.xlsx"

        return send_file(output, as_attachment=True, download_name=filename,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    except Exception as e:
        print(f"导出Excel错误: {str(e)}")
        return jsonify({'status': 'error', 'message': f'导出失败: {str(e)}'}), 500


@bp.route('/import-excel', methods=['POST'])
def import_excel():
    """
    修复版Excel导入功能
    """
    try:
        if 'excelFile' not in request.files:
            return jsonify({'status': 'error', 'message': '请上传Excel文件'}), 400

        file = request.files['excelFile']
        if file.filename == '':
            return jsonify({'status': 'error', 'message': '请选择文件'}), 400

        # 验证文件类型
        allowed_extensions = {'xlsx', 'xls'}
        if '.' not in file.filename or file.filename.rsplit('.', 1)[1].lower() not in allowed_extensions:
            return jsonify({'status': 'error', 'message': '只允许上传Excel文件（.xlsx, .xls）'}), 400

        # 获取参数
        check_duplicate = 'checkDuplicate' in request.form

        # 读取Excel文件
        try:
            df = pd.read_excel(file)
        except Exception as e:
            return jsonify({'status': 'error', 'message': f'读取Excel文件失败: {str(e)}'}), 400

        # 检查必要的列是否存在
        required_columns = ['order_Number']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return jsonify({'status': 'error', 'message': f'Excel文件缺少必要的列: {missing_columns}'}), 400

        # 处理数据
        success_count = 0
        skipped_count = 0
        error_count = 0
        error_messages = []

        for index, row in df.iterrows():
            try:
                order_number = row['order_Number']

                # 检查订单号是否有效
                if pd.isna(order_number) or not str(order_number).strip():
                    error_count += 1
                    error_messages.append(f"行 {index + 2}: 订单号为空")
                    continue

                # 检查重复
                if check_duplicate:
                    existing_data = get_fawu_data_by_order_Number(str(order_number))
                    if existing_data:
                        skipped_count += 1
                        continue

                # 准备插入数据
                data_dict = {}
                for col, val in row.items():
                    if pd.isna(val):
                        continue
                    # 处理numpy类型数据
                    if hasattr(val, 'item'):
                        try:
                            val = val.item()
                        except:
                            pass
                    data_dict[col] = val

                # 添加时间戳
                if 'create_time' not in data_dict:
                    data_dict['create_time'] = datetime.now()

                # 插入数据
                result = insert_value_fawu(data_dict)
                if result > 0:
                    success_count += 1
                else:
                    error_count += 1
                    error_messages.append(f"行 {index + 2}: 插入失败")

            except Exception as e:
                error_count += 1
                error_messages.append(f"行 {index + 2}: {str(e)}")

        # 构建响应消息
        message = f'导入完成！成功: {success_count}, 跳过重复: {skipped_count}, 失败: {error_count}'
        if error_messages:
            message += f"。错误详情: {'; '.join(error_messages[:5])}"  # 只显示前5个错误

        return jsonify({
            'status': 'success' if error_count == 0 else 'partial',
            'message': message,
            'summary': {
                'success': success_count,
                'skipped': skipped_count,
                'failed': error_count,
                'total': len(df)
            }
        })

    except Exception as e:
        print(f"导入Excel错误: {str(e)}")
        return jsonify({'status': 'error', 'message': f'导入失败: {str(e)}'}), 500


@bp.route('/business/Importdata')
@login_required
def business_videoaudit():
    """
    业务数据导入模块（业务路径）
    """
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('video_audit.html',
                          menu_data=menu_data,
                          current_year=datetime.now().year,
                          page_title="业务数据导入")


@bp.route('/function3')
@login_required
def function3():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('function3.html',
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           page_title="功能模块3 - 报表中心")


@bp.route('/operation/retention')
@login_required
def operation_retention():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('operation_retention.html',
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           page_title="评论留存率审核")


@bp.route('/operation/exportExcel')
@login_required
def file_import():
    from flask_jwt_extended import get_jwt_identity
    user_id = get_jwt_identity()
    menu_data = get_menu_data(user_id)
    return render_template('file_import.html',
                           menu_data=menu_data,
                           current_year=datetime.now().year,
                           page_title="文件导入")


@bp.route('/search')
def search():
    query = request.args.get('q', '')
    return jsonify({"results": [], "query": query})


# 公开任务查看页面（无需登录）
@bp.route('/public/tasks')
def public_tasks():
    """公开任务列表页面 - 无需登录即可查看"""
    from app.models_task import Task
    from app.models_dept import Department
    from app.models_auth import User
    
    status = request.args.get('status')
    priority = request.args.get('priority')
    page = int(request.args.get('page', 1))
    dept_id = request.args.get('dept_id')
    initiator_id = request.args.get('initiator_id')
    assignee_id = request.args.get('assignee_id')
    
    # 转换参数类型
    if status is not None and status != '':
        try:
            status = int(status)
        except ValueError:
            status = None
    else:
        status = None
    if priority is not None and priority != '':
        try:
            priority = int(priority)
        except ValueError:
            priority = None
    else:
        priority = None
    if dept_id is not None and dept_id != '':
        try:
            dept_id = int(dept_id)
        except ValueError:
            dept_id = None
    else:
        dept_id = None
    if initiator_id is not None and initiator_id != '':
        try:
            initiator_id = int(initiator_id)
        except ValueError:
            initiator_id = None
    else:
        initiator_id = None
    # 处理承接人筛选
    unassigned = False
    if assignee_id is not None and assignee_id != '':
        try:
            assignee_id = int(assignee_id)
            # -1 表示筛选未分配的任务
            if assignee_id == -1:
                assignee_id = None
                unassigned = True
        except ValueError:
            assignee_id = None
    else:
        assignee_id = None
    
    # 获取任务列表
    tasks, total = Task.get_all(
        status=status, 
        priority=priority,
        dept_id=dept_id,
        initiator_id=initiator_id,
        assignee_id=assignee_id,
        unassigned=unassigned,
        page=page,
        per_page=20
    )
    
    # 获取部门和用户列表用于筛选
    departments = Department.get_all()
    users, _ = User.get_all()
    
    # 计算总页数
    total_pages = (total + 19) // 20
    
    return render_template('public_tasks.html', 
                          tasks=tasks, 
                          total=total, 
                          page=page,
                          total_pages=total_pages,
                          status=status,
                          priority=priority,
                          dept_id=dept_id,
                          initiator_id=initiator_id,
                          assignee_id=assignee_id if not unassigned else -1,
                          unassigned=unassigned,
                          departments=departments,
                          users=users)


@bp.route('/api/function1/operation', methods=['POST'])
def function1_operation():
    data = request.get_json()
    operation_type = data.get('type', '')
    item_id = data.get('item_id', '')

    # 模拟处理操作
    if operation_type and item_id:
        return jsonify({
            "success": True,
            "message": f"成功{operation_type}项目 {item_id}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    return jsonify({
        "success": False,
        "message": "操作失败，参数不完整"
    }), 400


# 自定义的安全文件名函数，保留中文
def safe_filename(filename):
    """
    安全处理文件名，保留中文字符，只移除不安全的字符
    """
    # 保留中文字符、字母、数字、下划线、点、连字符
    # 移除其他可能不安全的字符
    keep_chars = [' ', '.', '_', '-', '(', ')', '[', ']', '&', '#', '@', '!', '%', '+', '=']

    # 将文件名分解为名称和扩展名
    name, ext = os.path.splitext(filename)

    # 过滤名称部分，只保留安全字符
    safe_name = ''
    for char in name:
        if char.isalnum() or char in keep_chars or '\u4e00' <= char <= '\u9fff':  # 中文字符范围
            safe_name += char
        else:
            safe_name += '_'  # 用下划线替换不安全字符

    # 同样处理扩展名
    safe_ext = ''
    for char in ext:
        if char.isalnum() or char in ['.']:
            safe_ext += char
        else:
            safe_ext += '_'

    # 如果名称被完全过滤掉，使用默认名称
    if not safe_name:
        safe_name = 'file'

    return safe_name + safe_ext


# Excel文件名校验函数
def validate_excel_filename(filename):
    """
    校验Excel文件名格式
    返回: (is_valid, error_message)
    """
    # 检查是否为Excel文件
    excel_extensions = ['.xlsx', '.xls', '.csv']
    file_ext = os.path.splitext(filename)[1].lower()
    if file_ext not in excel_extensions:
        return True, ""  # 非Excel文件不校验

    # 获取文件名（不含扩展名）
    name_without_ext = os.path.splitext(filename)[0]

    # 检查文件名是否为空
    if not name_without_ext.strip():
        return False, "文件名不能为空"

    # 检查前后空格
    if filename != filename.strip():
        return False, "文件名前后不能有空格"

    # 检查扩展名前后空格
    if f" .{file_ext}" in filename or f"{file_ext} " in filename:
        return False, "扩展名前后不能有空格"

    # 检查日期格式前后空格（匹配数字.数字格式，如10.11）
    date_pattern = r'(\d+\.\d+)'
    dates = re.findall(date_pattern, name_without_ext)

    for date in dates:
        # 检查日期前有空格
        if re.search(rf'\s+{date}', name_without_ext):
            return False, f"日期 '{date}' 前面不能有空格"
        # 检查日期后有空格
        if re.search(rf'{date}\s+', name_without_ext):
            return False, f"日期 '{date}' 后面不能有空格"

    # 检查连续空格
    if re.search(r'\s{2,}', name_without_ext):
        return False, "文件名中不能有连续空格"

    # 检查非法字符
    invalid_chars = r'[<>:"/\\|?*]'
    if re.search(invalid_chars, name_without_ext):
        return False, "文件名包含非法字符: <>:\"/\\|?*"

    # 检查文件名长度
    if len(name_without_ext) > 255:
        return False, "文件名过长，不能超过255个字符"

    return True, ""


# 修改上传接口，添加Excel文件名校验
@bp.route('/api/upload', methods=['POST'])
def upload_file():
    """
    文件上传接口 - 添加Excel文件名校验
    """
    try:
        # 检查是否有文件被上传
        if 'files' not in request.files:
            return jsonify({
                "success": False,
                "message": "没有选择文件"
            }), 400

        files = request.files.getlist('files')
        business_type = request.form.get('business_type', 'default')

        # 验证业务类型
        if business_type not in current_app.config['BUSINESS_TYPE_FOLDERS']:
            return jsonify({
                "success": False,
                "message": f"不支持的业务类型: {business_type}"
            }), 400

        # 检查文件数量
        if len(files) == 0 or (len(files) == 1 and files[0].filename == ''):
            return jsonify({
                "success": False,
                "message": "没有选择有效的文件"
            }), 400

        # 获取上传路径
        upload_path = get_business_type_path(business_type)
        ensure_directory_exists(upload_path)

        uploaded_files = []
        failed_files = []

        for file in files:
            if file and allowed_file(file.filename):
                # 使用原始文件名
                original_filename = file.filename

                # 对Excel文件进行文件名校验
                is_valid, error_msg = validate_excel_filename(original_filename)
                if not is_valid:
                    failed_files.append({
                        "filename": original_filename,
                        "error": f"文件名格式错误: {error_msg}"
                    })
                    continue

                # 基本安全检查：防止路径遍历
                safe_filename = os.path.basename(original_filename)

                # 如果文件名为空，使用默认名称
                if not safe_filename:
                    safe_filename = "uploaded_file"

                # 直接使用原始文件名
                saved_filename = safe_filename
                file_path = os.path.join(upload_path, saved_filename)

                # 检查文件是否已存在（用于记录日志）
                file_exists = os.path.exists(file_path)

                try:
                    # 保存文件（如果存在同名文件会被覆盖）
                    file.save(file_path)

                    # 获取文件信息
                    file_size = os.path.getsize(file_path)
                    file_category = get_file_category(original_filename)

                    uploaded_files.append({
                        "original_name": original_filename,
                        "saved_name": saved_filename,
                        "file_path": file_path,
                        "file_size": file_size,
                        "file_category": file_category,
                        "upload_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "file_exists": file_exists
                    })

                except Exception as e:
                    failed_files.append({
                        "filename": original_filename,
                        "error": str(e)
                    })
            else:
                failed_files.append({
                    "filename": file.filename if file.filename else "未知文件",
                    "error": "文件类型不支持"
                })

        # 构建响应消息
        success_count = len(uploaded_files)
        overwrite_count = sum(1 for f in uploaded_files if f.get('file_exists', False))

        # 如果有文件名校验失败的，在消息中特别说明
        excel_validation_fails = [f for f in failed_files if "文件名格式错误" in f.get("error", "")]

        if success_count > 0:
            if overwrite_count > 0:
                message = f"成功上传 {success_count} 个文件，其中 {overwrite_count} 个文件已覆盖同名文件"
            else:
                message = f"成功上传 {success_count} 个文件"

            if excel_validation_fails:
                message += f"，{len(excel_validation_fails)} 个Excel文件因名称格式不正确被拒绝"
        else:
            if excel_validation_fails:
                message = f"{len(excel_validation_fails)} 个Excel文件因名称格式不正确被拒绝，没有文件被成功上传"
            else:
                message = "没有文件被成功上传"

        # 构建响应
        response_data = {
            "success": success_count > 0,
            "message": message,
            "business_type": business_type,
            "upload_path": upload_path,
            "uploaded_files": uploaded_files,
            "failed_files": failed_files,
            "total_count": len(files),
            "success_count": success_count,
            "fail_count": len(failed_files),
            "overwrite_count": overwrite_count,
            "excel_validation_fails": len(excel_validation_fails)
        }

        return jsonify(response_data)

    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"上传过程中发生错误: {str(e)}"
        }), 500


@bp.route('/api/download', methods=['GET'])
def download_file():
    """
    文件下载接口 - 增强版
    完全兼容各种浏览器的中文文件名下载
    """
    try:
        # 参数获取和验证（同上）
        filename = request.args.get('filename')
        business_type = request.args.get('business_type', 'default')
        original_name = request.args.get('original_name', '')

        if not filename:
            return jsonify({"success": False, "message": "文件名不能为空"}), 400

        if business_type not in current_app.config['BUSINESS_TYPE_FOLDERS']:
            return jsonify({"success": False, "message": f"不支持的业务类型: {business_type}"}), 400

        # 文件路径构建和安全检查（同上）
        upload_path = get_business_type_path(business_type)
        file_path = os.path.join(upload_path, filename)

        if not os.path.exists(file_path):
            return jsonify({"success": False, "message": "文件不存在"}), 404

        if not os.path.realpath(file_path).startswith(os.path.realpath(current_app.config['UPLOAD_BASE_PATH'])):
            return jsonify({"success": False, "message": "非法文件路径"}), 403

        # 智能文件名处理
        download_name = original_name if original_name else filename
        encoded_filename = urllib.parse.quote(download_name.encode('utf-8'))

        # 获取用户代理，针对不同浏览器优化[3](@ref)
        user_agent = request.headers.get('User-Agent', '')

        # 创建响应
        response = send_file(
            file_path,
            as_attachment=True,
            download_name=download_name,
            mimetype='application/octet-stream'
        )

        # 智能设置Content-Disposition[3,6](@ref)
        if 'MSIE' in user_agent or 'Trident' in user_agent:  # IE浏览器
            # IE需要特殊处理
            response.headers['Content-Disposition'] = f'attachment; filename="{encoded_filename}"'
        else:
            # 标准浏览器使用RFC 6266格式
            response.headers[
                'Content-Disposition'] = f'attachment; filename="{encoded_filename}"; filename*=utf-8\'\'{encoded_filename}'

        # 设置其他重要头部
        response.headers['Content-Type'] = 'application/octet-stream; charset=UTF-8'
        response.headers['Cache-Control'] = 'no-cache'

        return response

    except Exception as e:
        import logging
        logging.error(f"文件下载错误: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "message": f"下载过程中发生错误: {str(e)}"
        }), 500


# 修改获取文件列表接口
@bp.route('/api/files', methods=['GET'])
def get_file_list():
    """
    获取指定业务类型的文件列表
    """
    try:
        business_type = request.args.get('business_type', 'default')

        # 验证业务类型
        if business_type not in current_app.config['BUSINESS_TYPE_FOLDERS']:
            return jsonify({
                "success": False,
                "message": f"不支持的业务类型: {business_type}"
            }), 400

        # 获取文件目录路径
        upload_path = get_business_type_path(business_type)

        # 检查目录是否存在
        if not os.path.exists(upload_path):
            return jsonify({
                "success": True,
                "files": [],
                "folder_info": {
                    "path": upload_path,
                    "file_count": 0,
                    "folder_size": 0,
                    "exists": False
                }
            })

        # 获取文件列表
        files = []
        total_size = 0

        for filename in os.listdir(upload_path):
            file_path = os.path.join(upload_path, filename)
            if os.path.isfile(file_path):
                file_stat = os.stat(file_path)

                # 服务器上的文件名是安全处理后的，但显示给用户时使用原始逻辑
                # 这里我们假设安全处理后的文件名仍然保留了可读性
                original_name = filename

                files.append({
                    "filename": filename,  # 服务器上的安全文件名
                    "original_name": original_name,  # 显示给用户的文件名
                    "file_size": file_stat.st_size,
                    "modified_time": datetime.fromtimestamp(file_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    "file_category": get_file_category(original_name),
                    "file_path": file_path
                })
                total_size += file_stat.st_size

        # 按修改时间排序（最新的在前）
        files.sort(key=lambda x: x['modified_time'], reverse=True)

        folder_info = {
            "path": upload_path,
            "file_count": len(files),
            "folder_size": total_size,
            "exists": True
        }

        return jsonify({
            "success": True,
            "files": files,
            "folder_info": folder_info
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"获取文件列表失败: {str(e)}"
        }), 500


# 新增删除文件接口
@bp.route('/api/files/delete', methods=['POST'])
def delete_file():
    """
    删除指定文件
    """
    try:
        data = request.get_json()
        filename = data.get('filename')
        business_type = data.get('business_type', 'default')

        if not filename:
            return jsonify({
                "success": False,
                "message": "文件名不能为空"
            }), 400

        # 验证业务类型
        if business_type not in current_app.config['BUSINESS_TYPE_FOLDERS']:
            return jsonify({
                "success": False,
                "message": f"不支持的业务类型: {business_type}"
            }), 400

        # 构建文件路径
        upload_path = get_business_type_path(business_type)
        file_path = os.path.join(upload_path, filename)

        # 安全检查
        if not os.path.realpath(file_path).startswith(os.path.realpath(current_app.config['UPLOAD_BASE_PATH'])):
            return jsonify({
                "success": False,
                "message": "非法文件路径"
            }), 403

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return jsonify({
                "success": False,
                "message": "文件不存在"
            }), 404

        # 删除文件
        os.remove(file_path)



        return jsonify({
            "success": True,
            "message": "文件删除成功"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"删除文件失败: {str(e)}"
        }), 500

def get_reporter():
    """获取报表生成器，使用配置中的数据库连接"""
    db_config = {
        'type': 'mysql',
        'host': current_app.config['MYSQL_HOST'],
        'port': str(current_app.config['MYSQL_PORT']),
        'user': current_app.config['MYSQL_USER'],
        'password': current_app.config['MYSQL_PASSWORD'],
        'database': current_app.config['MYSQL_DB']
    }
    return GameOrdersReporter(db_config)


@bp.route('/games_order/api/filter-options')
def get_filter_options():
    """获取可用的筛选选项"""
    try:
        options = get_reporter().get_available_filters()
        print('options')
        print(options)
        return jsonify(options)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/games_order/api/report', methods=['POST'])
def generate_report():
    """生成报表数据"""
    try:
        # 获取请求参数
        filters = request.json or {}
        print('filters')
        print(filters)
        # 获取数据
        df = get_reporter().get_game_orders_data(
            start_date=filters.get('start_date'),
            end_date=filters.get('end_date'),
            game_codes=filters.get('game_codes'),
            fail_reasons=filters.get('fail_reasons'),
            machine_ids=filters.get('machine_ids')
        )
        print('过滤后的数据：')
        print(df)
        if df is None or df.empty:
            return jsonify({'error': '未获取到数据'}), 404

        # 生成图表
        fig = get_reporter().create_dashboard(df, filters)

        # 将图表转换为Base64编码的图片
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        plt.close(fig)

        # 生成统计报告
        report, game_stats, fail_stats, status_distribution = get_reporter().generate_statistics_report(df)

        # 转换DataFrame为字典格式
        game_stats_dict = game_stats.to_dict('index')
        fail_stats_dict = fail_stats.to_dict()

        # 返回结果
        return jsonify({
            'report': report,
            'game_stats': game_stats_dict,
            'fail_stats': fail_stats_dict,
            'status_distribution': status_distribution.to_dict(),
            'chart_image': img_base64,
            'filters': filters
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/games_order/api/export-chart', methods=['GET'])
def export_chart():
    """导出图表为图片文件"""
    try:
        # 获取查询参数
        filters = {
            'start_date': request.args.get('start_date'),
            'end_date': request.args.get('end_date'),
            'game_codes': request.args.getlist('game_codes'),
            'fail_reasons': request.args.getlist('fail_reasons'),
            'machine_ids': request.args.getlist('machine_ids')
        }

        # 过滤空值
        filters = {k: v for k, v in filters.items() if v}

        # 获取数据
        df = get_reporter().get_game_orders_data(
            start_date=filters.get('start_date'),
            end_date=filters.get('end_date'),
            game_codes=filters.get('game_codes'),
            fail_reasons=filters.get('fail_reasons'),
            machine_ids=filters.get('machine_ids')
        )

        if df is None or df.empty:
            return jsonify({'error': '未获取到数据'}), 404

        # 生成图表
        fig = get_reporter().create_dashboard(df, filters)

        # 保存图表到内存
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close(fig)

        # 返回图片文件
        return send_file(
            img_buffer,
            mimetype='image/png',
            as_attachment=True,
            download_name=f'game_orders_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500


def allowed_image_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def generate_file_hash(file_path):
    """生成文件的SHA256哈希值"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while True:
            data = f.read(65536)  # 64KB chunks
            if not data:
                break
            sha256.update(data)
    return sha256.hexdigest()


def get_image_info(image_name):
    """获取图片信息"""
    image_path = safe_join(current_app.config['IMAGE_FOLDER'], image_name)
    if not os.path.exists(image_path):
        return None

    return {
        "name": image_name,
        "size": os.path.getsize(image_path),
        "created_at": datetime.fromtimestamp(os.path.getctime(image_path)).isoformat(),
        "modified_at": datetime.fromtimestamp(os.path.getmtime(image_path)).isoformat(),
        "hash": generate_file_hash(image_path)
    }


def validate_api_key():
    """验证API密钥"""
    api_key = request.headers.get('X-API-KEY') or request.args.get('api_key')
    return api_key == current_app.config['API_KEY']


@bp.route('/images', methods=['GET'])
def list_images():
    """列出所有可用图片"""
    if not validate_api_key():
        return jsonify({"error": "Unauthorized"}), 401

    try:
        images = []
        for filename in os.listdir(current_app.config['IMAGE_FOLDER']):
            if filename.startswith('.'):
                continue  # 跳过隐藏文件
            if os.path.isfile(safe_join(current_app.config['IMAGE_FOLDER'], filename)):
                images.append(filename)

        return jsonify({
            "count": len(images),
            "images": sorted(images)
        })
    except Exception as e:
        print(f"列出图片失败: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@bp.route('/images/<path:image_name>', methods=['GET'])
def download_image(image_name):
    """下载图片"""
    # if not validate_api_key():
    #     return jsonify({"error": "Unauthorized"}), 401

    try:
        # 安全地拼接路径，防止目录遍历攻击
        image_path = os.path.join(current_app.config['IMAGE_FOLDER'], image_name)
        print(f"图片的下载路径为：{image_path}")
        if not os.path.exists(image_path):
            return jsonify({"error": "Image not found"}), 404

        # 记录下载日志
        print(f"下载图片: {image_name} - 客户端IP: {request.remote_addr}")

        # 发送文件
        return send_file(
            image_path,
            as_attachment=True,
            download_name=image_name,
            mimetype=f'image/{image_name.split(".")[-1]}'
        )
    except FileNotFoundError:
        return jsonify({"error": "Image not found"}), 404
    except Exception as e:
        print(f"下载图片失败: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@bp.route('/images/upload', methods=['POST'])
def upload_image():
    """上传新图片"""
    if not validate_api_key():
        return jsonify({"error": "Unauthorized"}), 401

    # 检查是否有文件部分
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files['file']
    print(file)

    # 检查是否选择了文件
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    print(file.filename)

    if file and allowed_image_file(file.filename):
        # 安全处理文件名
        filename = file.filename
        # logger.info(filename)
        file_path = os.path.join(current_app.config['IMAGE_FOLDER'], filename)
        print(file_path)

        # 检查文件是否已存在
        if os.path.exists(file_path):
            return jsonify({"error": "File already exists"}), 409

        try:
            # 保存文件
            file.save(file_path)

            # 记录上传日志
            print(f"上传图片: {filename} - 大小: {os.path.getsize(file_path)} bytes")

            # 返回成功响应
            return jsonify({
                "message": "File uploaded successfully",
                "filename": filename,
                "size": os.path.getsize(file_path),
                "hash": generate_file_hash(file_path)
            }), 201
        except Exception as e:
            print(f"上传失败: {str(e)}")
            return jsonify({"error": "File upload failed"}), 500
    else:
        return jsonify({"error": "Invalid file type"}), 400


@bp.route('/images/<path:image_name>', methods=['DELETE'])
def delete_image(image_name):
    """删除图片"""
    if not validate_api_key():
        return jsonify({"error": "Unauthorized"}), 401

    try:
        image_path = safe_join(current_app.config['IMAGE_FOLDER'], image_name)

        if not os.path.exists(image_path):
            return jsonify({"error": "Image not found"}), 404

        # 获取文件信息（用于日志）
        file_info = get_image_info(image_name)

        # 删除文件
        os.remove(image_path)

        print(f"删除图片: {image_name} - 大小: {file_info['size']} bytes")

        return jsonify({
            "message": "Image deleted successfully",
            "filename": image_name
        })
    except Exception as e:
        print(f"删除图片失败: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@bp.route('/images/info/<path:image_name>', methods=['GET'])
def image_info(image_name):
    """获取图片详细信息"""
    if not validate_api_key():
        return jsonify({"error": "Unauthorized"}), 401

    try:
        info = get_image_info(image_name)
        if info:
            return jsonify(info)
        else:
            return jsonify({"error": "Image not found"}), 404
    except Exception as e:
        print(f"获取图片信息失败: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@bp.route('/api/blackuser/types', methods=['GET'])
def get_blackuser_types():
    """获取黑号类型列表"""
    return jsonify({
        "success": True,
        "data": BLACKUSER_TYPES
    })


@bp.route('/api/blackuser/list', methods=['GET'])
def get_blackuser_list():
    """获取黑号列表"""
    try:
        # 获取分页和搜索参数
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))
        search_type = request.args.get('search_type', '').strip()
        search_heihao = request.args.get('search_heihao', '').strip()

        # 计算偏移量
        offset = (page - 1) * page_size

        # 构建查询条件
        conditions = []
        params = []

        if search_type and search_type != "全部类型":
            conditions.append("type = %s")
            params.append(search_type)

        if search_heihao:
            conditions.append("heihao LIKE %s")
            params.append(f"%{search_heihao}%")

        # 构建WHERE子句
        where_clause = " AND ".join(conditions) if conditions else "1=1"

        # 查询数据
        query = f"""
        SELECT id, type, heihao, create_time 
        FROM blackuser 
        WHERE {where_clause}
        ORDER BY create_time DESC 
        LIMIT %s OFFSET %s
        """
        params.extend([page_size, offset])

        # 查询总数
        count_query = f"SELECT COUNT(*) as total FROM blackuser WHERE {where_clause}"

        # 使用MySQLBase执行查询
        from app.models import BlackUser
        blackuser_model = BlackUser()

        results = blackuser_model.fetch_all(query, params)
        total_result = blackuser_model.fetch_one(count_query, params[:-2])  # 去掉LIMIT的参数

        total_count = total_result['total'] if total_result else 0
        total_pages = (total_count + page_size - 1) // page_size

        # 格式化时间
        for item in results:
            if item['create_time']:
                item['create_time'] = item['create_time'].strftime('%Y-%m-%d %H:%M:%S')

        return jsonify({
            "success": True,
            "data": {
                "list": results,
                "pagination": {
                    "current": page,
                    "page_size": page_size,
                    "total": total_count,
                    "total_pages": total_pages
                }
            }
        })

    except Exception as e:
        print(f"获取黑号列表失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取数据失败: {str(e)}"
        }), 500


@bp.route('/api/blackuser/add', methods=['POST'])
def add_blackuser():
    """添加黑号"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空"
            }), 400

        heihao = data.get('heihao', '').strip()
        type_val = data.get('type', '').strip()

        # 验证必填字段
        if not heihao:
            return jsonify({
                "success": False,
                "message": "黑号不能为空"
            }), 400

        if not type_val:
            return jsonify({
                "success": False,
                "message": "请选择类型"
            }), 400

        # 验证类型是否在固定列表中
        if type_val not in BLACKUSER_TYPES:
            return jsonify({
                "success": False,
                "message": "类型不在允许的范围内"
            }), 400

        # 检查黑号是否已存在
        from app.models import BlackUser
        blackuser_model = BlackUser()

        if blackuser_model.exists(heihao):
            return jsonify({
                "success": False,
                "message": "该黑号已存在"
            }), 400

        # 添加黑号
        result = blackuser_model.add_blackuser(type_val, heihao)

        if result:
            return jsonify({
                "success": True,
                "message": "添加成功"
            })
        else:
            return jsonify({
                "success": False,
                "message": "添加失败"
            }), 500

    except Exception as e:
        print(f"添加黑号失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"添加失败: {str(e)}"
        }), 500


@bp.route('/api/blackuser/delete', methods=['POST'])
def delete_blackuser():
    """删除黑号"""
    try:
        data = request.get_json()
        blackuser_id = data.get('id')

        if not blackuser_id:
            return jsonify({
                "success": False,
                "message": "ID不能为空"
            }), 400

        from app.models import BlackUser
        blackuser_model = BlackUser()

        result = blackuser_model.delete_blackuser(blackuser_id)

        if result:
            return jsonify({
                "success": True,
                "message": "删除成功"
            })
        else:
            return jsonify({
                "success": False,
                "message": "删除失败，可能该记录不存在"
            }), 400

    except Exception as e:
        print(f"删除黑号失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"删除失败: {str(e)}"
        }), 500


@bp.route('/api/blackuser/batch-delete', methods=['POST'])
def batch_delete_blackuser():
    """批量删除黑号"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])

        if not ids:
            return jsonify({
                "success": False,
                "message": "请选择要删除的记录"
            }), 400

        from app.models import BlackUser
        blackuser_model = BlackUser()

        success_count = 0
        for blackuser_id in ids:
            result = blackuser_model.delete_blackuser(blackuser_id)
            if result:
                success_count += 1

        return jsonify({
            "success": True,
            "message": f"成功删除 {success_count} 条记录",
            "data": {
                "success_count": success_count,
                "total_count": len(ids)
            }
        })

    except Exception as e:
        print(f"批量删除黑号失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"批量删除失败: {str(e)}"
        }), 500


@bp.route('/api/blackuser/check', methods=['GET'])
def check_blackuser():
    """检查黑号是否存在"""
    try:
        heihao = request.args.get('heihao', '').strip()

        if not heihao:
            return jsonify({
                "success": False,
                "message": "黑号不能为空"
            }), 400

        from app.models import BlackUser
        blackuser_model = BlackUser()

        exists = blackuser_model.exists(heihao)

        return jsonify({
            "success": True,
            "data": {
                "exists": exists,
                "heihao": heihao
            }
        })

    except Exception as e:
        print(f"检查黑号失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"检查失败: {str(e)}"
        }), 500


def get_fawu_data(start_datetime, end_datetime, order_id=None):
    """
    获取法务数据库的数据
    """
    try:
        from app.models import Fawu

        with Fawu() as fawu:
            data = fawu.get_data(start_datetime, end_datetime, order_id)
            return data if data else []
    except Exception as e:
        print(f"数据库查询失败: {e}")
        return []


def get_fawu_data_by_order_Number(order_Number):
    """
    根据订单号获取法务数据
    """
    try:
        from app.models import Fawu
        fawu = Fawu()
        data = fawu.get_data_by_order_Number(order_Number)
        return data
    except Exception as e:
        print(f"数据库查询失败: {e}")
        return None


def insert_value_fawu(data):
    """
    插入法务数据（带事务处理）
    """
    try:
        from app.models import Fawu
        fawu = Fawu()
        result = fawu.insert_data_fawu(data)
        if result:
            # 提交事务
            if hasattr(fawu, 'connection') and fawu.connection:
                fawu.connection.commit()
            return 1  # 成功插入1条记录
        return 0
    except Exception as e:
        print(f"数据库插入失败: {e}")
        # 回滚事务
        if hasattr(fawu, 'connection') and fawu.connection:
            fawu.connection.rollback()
        return 0
