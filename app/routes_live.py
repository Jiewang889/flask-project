import os
import json
import pandas as pd
import pymysql
from io import BytesIO
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from app.models import Live
from config import Config

# 本地实现缺失的工具函数
def ensure_directory_exists(directory):
    """确保目录存在，如果不存在则创建"""
    if not os.path.exists(directory):
        os.makedirs(directory)

def safe_filename(filename):
    """生成安全的文件名"""
    return os.path.basename(filename)

def allowed_file(filename, allowed_extensions={'xlsx', 'xls'}):
    """检查文件是否为允许的类型"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

# 创建蓝图
bp_live = Blueprint('live', __name__)

def login_required(f):
    @wraps(f)
    @jwt_required(locations=['cookies', 'headers'])
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function

def get_upload_path():
    """获取上传路径，优先从app配置获取"""
    try:
        from flask import current_app
        return current_app.config['UPLOAD_BASE_PATH']
    except:
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uploads')

# 获取machine_id列表的API端点
@bp_live.route('/api/live_duration/machine_ids', methods=['GET'])
def get_machine_ids():
    """
    获取rpa_live_machine表中的machine_id列表
    """
    try:
        live_model = Live()
        machine_ids = live_model.get_machine_ids()
        return jsonify({
            'success': True,
            'machine_ids': machine_ids,
            'default': '100'
        })
    except Exception as e:
        print(f"获取machine_id列表失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'machine_ids': ['100'],
            'default': '100'
        }), 500

# 直播时长分析页面
@bp_live.route('/live_duration')
@login_required
def live_duration():
    """
    直播时长分析页面
    用于展示直播时长数据的上传、分析和报表生成功能
    """
    user_id = get_jwt_identity()
    
    # 获取machine_id列表
    try:
        live_model = Live()
        machine_ids = live_model.get_machine_ids()
    except Exception as e:
        print(f"获取machine_id列表失败: {e}")
        machine_ids = ['100']  # 默认值
    
    try:
        from app.utils import get_menu_data
        menu_data = get_menu_data(user_id)
    except ImportError:
        menu_data = []
    
    return render_template('live_duration.html', 
                          page_title='直播时长分析',
                          menu_data=menu_data,
                          machine_ids=machine_ids)

# 直播时长数据分析页面
@bp_live.route('/live_analysis')
@login_required
def live_analysis():
    """
    直播时长数据分析页面
    独立的数据分析页面，展示直播时长的统计图表和分析数据
    """
    user_id = get_jwt_identity()
    menu_data = []
    try:
        from app.utils import get_menu_data
        menu_data = get_menu_data(user_id)
    except ImportError:
        pass
    
    return render_template('live_analysis.html', 
                          page_title='直播时长数据分析',
                          menu_data=menu_data)

# 直播时长分析文件上传API
@bp_live.route('/api/live_duration/upload', methods=['POST'])
def upload_live_duration_file():
    """
    上传直播时长数据文件的API端点
    支持Excel和CSV文件格式
    """
    try:
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({"error": "未找到上传文件"}), 400
        
        file = request.files['file']
        
        # 检查文件名
        if file.filename == '':
            return jsonify({"error": "未选择文件"}), 400
        
        # 检查文件类型
        if not allowed_file(file.filename):
            return jsonify({"error": "不支持的文件类型"}), 400
        
        # 确保上传目录存在
        live_duration_dir = os.path.join(get_upload_path(), 'live_duration')
        ensure_directory_exists(live_duration_dir)
        
        # 生成安全的文件名
        filename = safe_filename(file.filename)
        file_path = os.path.join(live_duration_dir, filename)
        
        # 保存文件
        file.save(file_path)
        
        # 返回成功响应
        return jsonify({
            "message": "文件上传成功",
            "filename": filename,
            "path": file_path
        }), 200
        
    except Exception as e:
        print(f"Error uploading live duration file: {e}")
        return jsonify({"error": f"文件上传失败: {str(e)}"}), 500

# 获取去重主播列表
@bp_live.route('/api/live_duration/anchors', methods=['GET'])
def get_distinct_anchors_list():
    """
    获取去重后的主播列表
    """
    try:
        # 创建Live实例
        live_model = Live()
        
        # 调用模型方法获取去重主播列表
        anchors = live_model.get_distinct_anchors()
        
        # 返回成功响应
        return jsonify({
            'status': 'success',
            'data': anchors
        }), 200
        
    except Exception as e:
        print(f"获取主播列表失败: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取主播列表失败: {str(e)}'
        }), 500

# 导出直播时长数据为Excel
@bp_live.route('/export-live-duration-excel', methods=['GET'])
def export_live_duration_excel():
    try:
        # 获取请求参数
        anchor_name = request.args.get('anchorName', '').strip()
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

        # 使用Live模型类获取数据
        live_model = Live()
        
        # 获取数据
        data = live_model.get_data(start_datetime, end_datetime, anchor_name)
        print(f"获取到{len(data)}条直播时长数据")

        # 定义列名
        columns = ["id", "anchor_name", "live_room_url", "on_rank_duration", "off_rank_duration", 
                  "monitor_start_time", "monitor_end_time", "create_time","status_code"]

        # 创建DataFrame
        df = pd.DataFrame(data, columns=columns)

        # 处理时间格式
        time_columns = ['monitor_start_time', 'monitor_end_time', 'create_time']
        for col in time_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])

        # 创建Excel文件
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='直播时长数据')

        output.seek(0)

        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"live_duration_export_{timestamp}.xlsx"

        return send_file(output, as_attachment=True, download_name=filename,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    except Exception as e:
        print(f"导出直播时长Excel错误: {str(e)}")
        return jsonify({'status': 'error', 'message': f'导出失败: {str(e)}'}), 500

# 直播时长数据导入API - 修改为支持Excel文件上传
@bp_live.route('/import-live-duration-excel', methods=['POST'])
def import_live_duration_data():
    """
    直播时长数据导入功能
    参照import_excel方法实现，简化为基本的数据导入功能
    """
    try:
        print("开始处理直播时长数据导入请求")
        print(f"请求文件列表: {list(request.files.keys())}")
        print(f"请求表单数据: {dict(request.form)}")
        
        # 检查文件是否存在
        if 'excelFile' not in request.files:
            print("错误: 请求中没有excelFile文件")
            return jsonify({'status': 'error', 'message': '请上传Excel文件'}), 400

        file = request.files['excelFile']
        if file.filename == '':
            print("错误: 文件名不能为空")
            return jsonify({'status': 'error', 'message': '请选择文件'}), 400

        # 验证文件类型
        allowed_extensions = {'xlsx', 'xls'}
        if '.' not in file.filename or file.filename.rsplit('.', 1)[1].lower() not in allowed_extensions:
            print(f"错误: 文件类型不支持: {file.filename}")
            return jsonify({'status': 'error', 'message': '只允许上传Excel文件（.xlsx, .xls）'}), 400

        # 获取参数
        # 正确处理checkbox值，当值为'false'或不存在时不检查重复
        check_duplicate_value = request.form.get('checkDuplicate', 'true')
        check_duplicate = check_duplicate_value.lower() != 'false'  # 只有当值不是'false'时才检查重复
        # 同时尝试获取'machineId'和'machine_id'，确保兼容性
        machine_id = request.form.get('machineId', request.form.get('machine_id', '100'))  # 默认为100
        print(f"是否检查重复: {check_duplicate}")
        print(f"checkDuplicate表单值: {check_duplicate_value}")
        print(f"选择的machine_id: {machine_id}")

        # 读取Excel文件
        try:
            print("开始读取Excel文件")
            df = pd.read_excel(file)
            print(f"Excel文件读取成功，共{len(df)}行数据")
            print(f"Excel表头: {list(df.columns)}")
        except Exception as e:
            print(f"读取Excel文件失败: {str(e)}")
            return jsonify({'status': 'error', 'message': f'读取Excel文件失败: {str(e)}'}), 400

        # 检查必要的列是否存在（同时支持中文和英文列名）
        live_room_columns = ['live_room_url']
        has_required_column = False
        for col in df.columns:
            if col in live_room_columns:
                has_required_column = True
                break
        
        if not has_required_column:
            print(f"错误: Excel缺少必要的直播间地址列，可用列: {list(df.columns)}")
            return jsonify({'status': 'error', 'message': 'Excel文件缺少必要的直播间地址列'}), 400

        # 处理数据
        success_count = 0
        skipped_count = 0
        error_count = 0
        error_messages = []

        # 定义字段映射
        field_mappings = {
            'anchor_name': ['主播名称', '主播', '主播ID','anchor_name'],
            'live_room_url': ['直播间地址', '直播链接', 'live_room_url', '链接'],
        }

        # 辅助函数：获取字段值
        def get_field_value(row, field_aliases):
            for alias in field_aliases:
                if alias in row:
                    # 检查值是否存在且非空
                    if pd.notna(row[alias]) and row[alias] != '':
                        value = row[alias]
                        # 字符串处理
                        if not isinstance(value, (pd.Timestamp, datetime)):
                            value = str(value).strip()
                        print(f"找到字段 {alias} 值: {value}")
                        return value
            print(f"未找到任何别名对应的值: {field_aliases}")
            return None

        # 创建Live模型实例
        live_model = Live()
        
        # 先检查机器ID限制并计算剩余可插入数量
        max_limit = 20
        remaining_slots = max_limit - live_model.check_machine_limit(machine_id)
        print(f"机器ID {machine_id} 当前有{live_model.check_machine_limit(machine_id)}条status_code为00的记录，还可以插入{remaining_slots}条记录")
        
        # 初始化计数器，用于跟踪已插入的记录数
        inserted_count = 0

        for index, row in df.iterrows():
            # 如果已达到可插入的最大数量，停止插入
            if inserted_count >= remaining_slots:
                print(f"已达到最大可插入数量 {remaining_slots}，停止插入剩余数据")
                skipped_count += 1
                continue
            try:
                # 获取直播间地址（必需字段）
                live_room_url = get_field_value(row, field_mappings['live_room_url'])
                if not live_room_url or (isinstance(live_room_url, str) and not live_room_url.strip()):
                    error_count += 1
                    error_messages.append(f"行 {index + 2}: 直播间地址为空")
                    continue
                anchor_name = get_field_value(row, field_aliases=field_mappings['anchor_name'])

                # 不再在路由层检查重复，而是传递check_duplicate参数到模型层处理

                # 打印原始行数据用于调试
                print(f"原始行数据: {dict(row)}")
                
                # 准备插入数据
                data_dict = {
                    'machine_id': machine_id,  # 确保使用用户选择的machine_id
                    'create_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # 添加创建时间
                }
                print(f"添加machine_id和创建时间到数据字典: machine_id={machine_id}")
                
                # 先单独处理anchor_name字段，确保优先获取
                anchor_name_value = get_field_value(row, field_mappings['anchor_name'])
                if anchor_name_value:
                    data_dict['anchor_name'] = anchor_name_value
                    print(f"成功设置anchor_name: {anchor_name_value}")
                
                # 填充其他字段
                for field, aliases in field_mappings.items():
                    if field != 'anchor_name':  # 已经单独处理过了
                        value = get_field_value(row, aliases)
                        if value is not None:
                            data_dict[field] = value
                
                # 再次确保anchor_name字段存在（三重检查）
                if 'anchor_name' not in data_dict or not data_dict['anchor_name']:
                    # 尝试直接从行中查找包含'主播'关键词的列
                    for col in row.index:
                        if '主播' in str(col) and pd.notna(row[col]) and row[col] != '':
                            data_dict['anchor_name'] = str(row[col]).strip()
                            print(f"从列名包含'主播'的列中找到值: {data_dict['anchor_name']} (列: {col})")
                            break
                
                # 确保live_room_url始终存在
                if 'live_room_url' not in data_dict:
                    live_room_value = get_field_value(row, field_mappings['live_room_url'])
                    if live_room_value:
                        data_dict['live_room_url'] = live_room_value
                
                print(f"最终准备插入数据: {data_dict}")

                # 插入数据
                try:
                    # 调用模型方法插入数据，传递check_duplicate参数
                    result = live_model.insert_data_live(data_dict, check_duplicate=check_duplicate)
                    
                    # 处理返回结果
                    if isinstance(result, dict) and 'error' in result:
                        # 处理错误情况
                        error_type = result['error']
                        error_message = result['message']
                        
                        if error_type == 'limit_exceeded':
                            # 如果是机器ID限制错误，立即返回错误信息
                            return jsonify({
                                'status': 'error',
                                'message': error_message,
                                'summary': {
                                    'success': success_count,
                                    'skipped': skipped_count,
                                    'failed': error_count + 1,
                                    'total': len(df)
                                }
                            })
                        elif error_type == 'duplicate':
                            skipped_count += 1
                            print(f"跳过重复数据: {data_dict.get('anchor_name')} - {data_dict.get('live_room_url')}")
                        else:
                            error_count += 1
                            error_messages.append(f"行 {index + 2}: {error_message}")
                            print(f"插入失败: {error_message}")
                    elif result:
                        success_count += 1
                        inserted_count += 1  # 增加已插入计数
                        print(f"插入成功，返回ID: {result}，累计已插入: {inserted_count}/{remaining_slots}")
                    else:
                        error_count += 1
                        error_messages.append(f"行 {index + 2}: 插入失败")
                        print(f"插入失败: {data_dict}")
                except Exception as e:
                    error_count += 1
                    error_messages.append(f"行 {index + 2}: 处理异常 - {str(e)}")
                    print(f"处理数据时发生异常: {str(e)}")
                    print(f"错误类型: {type(e).__name__}")

            except Exception as e:
                error_count += 1
                error_messages.append(f"行 {index + 2}: {str(e)}")

        # 构建响应消息
        message = f'导入完成！成功: {success_count}, 跳过重复: {skipped_count}, 失败: {error_count}'
        message += f"。机器ID {machine_id} 限制: 最多20条记录，当前已插入: {inserted_count}条，还可插入: {remaining_slots - inserted_count}条"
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
        print(f"导入直播时长数据错误: {str(e)}")
        return jsonify({'status': 'error', 'message': f'导入失败: {str(e)}'}), 500

# 获取直播数据统计分析
@bp_live.route('/api/live_duration/statistics', methods=['GET'])
def get_live_statistics():
    """
    获取直播时长数据的统计分析
    返回主播数量、总记录数等基础统计信息，以及根据筛选条件的在榜时长和不在榜时长趋势
    """
    # 初始化默认返回数据
    response_data = {
        'anchor_count': 0,
        'total_records': 0,
        'today_count': 0,
        'completed_records': 0,  # 已完成数据数量
        'recent_days': [],
        'recent_in_rank_durations': [],  # 在榜时长数据
        'recent_not_in_rank_durations': []  # 不在榜时长数据
    }
    
    try:
        live_model = Live()
        
        # 获取查询参数
        anchor_name = request.args.get('anchors')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # 调用Live类的方法获取数据
        response_data['anchor_count'] = live_model.get_anchor_count()
        response_data['total_records'] = live_model.get_total_records()
        response_data['today_count'] = live_model.get_today_count()
        response_data['completed_records'] = live_model.get_completed_records()
        
        # 获取筛选条件下的数据趋势（在榜时长和不在榜时长）
        recent_days, recent_in_rank_durations, recent_not_in_rank_durations = live_model.get_recent_days_data(anchor_name, start_date, end_date)
        response_data['recent_days'] = recent_days
        response_data['recent_in_rank_durations'] = recent_in_rank_durations
        response_data['recent_not_in_rank_durations'] = recent_not_in_rank_durations
        
    except Exception as e:
        print(f"获取统计数据失败: {str(e)}")
        # 发生严重错误时仍返回默认数据，确保前端正常显示
        return jsonify({
            'status': 'error',
            'message': f'获取统计数据失败: {str(e)}',
            'data': response_data
        }), 200  # 使用200状态码确保前端能处理响应
    print(response_data)
    # 正常情况下返回成功数据
    return jsonify({
        'status': 'success',
        'data': response_data
    })

# 获取主播数据分析
@bp_live.route('/api/live_duration/anchor_stats', methods=['GET'])
def get_anchor_statistics():
    """
    获取各主播的直播数据统计
    """
    # 初始化默认返回数据
    response_data = {
        'anchor_names': [],
        'record_counts': []
    }
    
    try:
        live_model = Live()
        
        # 调用Live类的方法获取主播统计数据
        anchor_names, record_counts = live_model.get_anchor_statistics()
        response_data['anchor_names'] = anchor_names
        response_data['record_counts'] = record_counts
        
        # 总是返回200状态码，确保前端正常显示
        return jsonify({
            'status': 'success',
            'data': response_data
        })
    except Exception as e:
        print(f"获取主播统计数据失败: {str(e)}")
        # 发生严重错误时仍返回默认数据，确保前端正常显示
        return jsonify({
            'status': 'error',
            'message': f'获取主播统计数据失败: {str(e)}',
            'data': response_data
        }), 200  # 使用200状态码确保前端能处理响应

# 获取最近7天时长统计分析
@bp_live.route('/api/live_duration/duration_stats', methods=['GET'])
def get_duration_statistics():
    """
    获取最近7天的时长统计数据
    统计：在榜时长、不在时长、监测开始时间、监测结束时间
    """
    # 初始化默认返回数据
    response_data = {
        'stats': []
    }
    
    try:
        live_model = Live()
        
        # 调用Live类的方法获取时长统计数据
        stats_data = live_model.get_recent_days_duration_stats()
        response_data['stats'] = stats_data
        
        # 总是返回200状态码，确保前端正常显示
        return jsonify({
            'status': 'success',
            'data': response_data
        })
    except Exception as e:
        print(f"获取时长统计数据失败: {str(e)}")
        # 发生严重错误时仍返回默认数据，确保前端正常显示
        return jsonify({
            'status': 'error',
            'message': f'获取时长统计数据失败: {str(e)}',
            'data': response_data
        }), 200  # 使用200状态码确保前端能处理响应

# 导出蓝图供主应用使用
def get_blueprint():
    """
    获取直播时长相关的蓝图
    """
    return bp_live