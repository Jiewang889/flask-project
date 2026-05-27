import os
import json
import pandas as pd
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, render_template, send_file
from app.models import RecyclingPriceRecord

# 创建蓝图 - 确保url_prefix正确
bp_recycling = Blueprint('recycling', __name__, url_prefix='/recycling')

def get_get_db_config():
    """获取数据库配置，优先从app配置获取"""
    try:
        from flask import current_app
        return {
            'host': current_app.config['MYSQL_HOST'],
            'port': current_app.config['MYSQL_PORT'],
            'user': current_app.config['MYSQL_USER'],
            'password': current_app.config['MYSQL_PASSWORD'],
            'database': current_app.config['MYSQL_DB']
        }
    except:
        return {
            'host': '127.0.0.1',
            'port': 3310,
            'user': 'rpa_user',
            'password': 'Yzk3NT@#%asd14598',
            'database': 'ysy-rpa-database'
        }


# 回收价格记录页面
@bp_recycling.route('/recycling/price_record')
def recycling_price_record():
    """回收价格记录展示页面"""
    return render_template('recycling_price_record.html',
                           page_title='回收价格记录')


# 获取回收价格记录数据API - 修正路由路径
@bp_recycling.route('/api/price_record/data', methods=['GET'])
def get_recycling_price_data():
    """获取回收价格记录数据的API端点"""
    try:
        # 获取查询参数
        start_date = request.args.get('start_date', '')
        end_date = request.args.get('end_date', '')
        get_data_status = request.args.get('get_data_status', '')
        update_data_status = request.args.get('update_data_status', '')
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))

        print(f"接收到的参数: start_date={start_date}, end_date={end_date}, "
              f"get_data_status={get_data_status}, update_data_status={update_data_status}, "
              f"page={page}, size={size}")

        # 处理时间格式
        if start_date and len(start_date) == 10:
            start_date = f"{start_date} 00:00:00"
        if end_date and len(end_date) == 10:
            end_date = f"{end_date} 23:59:59"

        # 创建模型实例
        recycling_model = RecyclingPriceRecord(get_db_config())

        # 获取数据
        data = recycling_model.get_recycling_price_data(
            start_date=start_date,
            end_date=end_date,
            get_data_status=get_data_status,
            update_data_status=update_data_status
        )

        if data is None:
            data = []

        # 获取统计数据
        statistics = recycling_model.get_statistics()

        # 实现分页
        total_count = len(data)
        start_index = (page - 1) * size
        end_index = start_index + size
        paginated_data = data[start_index:end_index]

        print(f"数据查询成功，总数: {total_count}, 分页后: {len(paginated_data)}")

        return jsonify({
            'status': 'success',
            'data': paginated_data,
            'statistics': statistics,
            'pagination': {
                'page': page,
                'size': size,
                'total': total_count,
                'pages': (total_count + size - 1) // size if total_count > 0 else 0
            }
        })

    except Exception as e:
        print(f"获取回收价格记录数据失败: {str(e)}")
        import traceback
        traceback.print_exc()

        return jsonify({
            'status': 'error',
            'message': f'获取数据失败: {str(e)}',
            'data': [],
            'statistics': {
                'total_count': 0,
                'today_count': 0,
                'get_success_count': 0,
                'update_success_count': 0
            },
            'pagination': {
                'page': 1,
                'size': 10,
                'total': 0,
                'pages': 0
            }
        }), 500


# 详情API
@bp_recycling.route('/api/price_record/detail/<int:record_id>', methods=['GET'])
def get_record_detail(record_id):
    """获取单条记录的详细数据"""
    try:
        recycling_model = RecyclingPriceRecord(get_db_config())

        # 这里需要根据实际数据库结构实现
        detail_data = {
            'id': record_id,
            'detail': '详细信息待实现'
        }

        return jsonify({
            'status': 'success',
            'data': detail_data
        })

    except Exception as e:
        print(f"获取记录详情失败: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取详情失败: {str(e)}'
        }), 500


# 导出API
@bp_recycling.route('/api/price_record/export', methods=['GET'])
def export_recycling_price_data():
    """导出回收价格记录为Excel文件"""
    try:
        # 获取查询参数
        start_date = request.args.get('start_date', '')
        end_date = request.args.get('end_date', '')
        get_data_status = request.args.get('get_data_status', '')
        update_data_status = request.args.get('update_data_status', '')

        # 处理时间格式
        if start_date and len(start_date) == 10:
            start_date = f"{start_date} 00:00:00"
        if end_date and len(end_date) == 10:
            end_date = f"{end_date} 23:59:59"

        # 创建模型实例
        recycling_model = RecyclingPriceRecord(get_db_config())

        # 获取数据
        data = recycling_model.get_recycling_price_data(
            start_date=start_date,
            end_date=end_date,
            get_data_status=get_data_status,
            update_data_status=update_data_status
        )

        if not data:
            return jsonify({'status': 'error', 'message': '没有数据可导出'}), 400

        # 创建DataFrame
        df_data = []
        for record in data:
            df_record = {
                'ID': record.get('id', ''),
                '获取数据状态': '成功' if record.get('get_data_fromzhunxing_status') == 1 else '失败',
                '获取数据时间': record.get('get_data_fromzhunxing_time', ''),
                '更新数据状态': _get_update_status_text(record.get('update_data_status')),
                '更新数据时间': record.get('update_data_time', ''),
                '获取失败原因': record.get('get_data_fromzhunxing_fail_reason', ''),
                '更新失败原因': record.get('update_data_fail_reason', '')
            }
            df_data.append(df_record)

        df = pd.DataFrame(df_data)

        # 创建Excel文件
        from io import BytesIO
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='回收价格记录')

        output.seek(0)

        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"recycling_price_export_{timestamp}.xlsx"

        return send_file(output, as_attachment=True, download_name=filename,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    except Exception as e:
        print(f"导出回收价格记录失败: {str(e)}")
        return jsonify({'status': 'error', 'message': f'导出失败: {str(e)}'}), 500


def _get_update_status_text(status):
    """根据状态码获取状态文本"""
    status_map = {
        0: '更新失败',
        1: '更新成功',
        2: '不做修改'
    }
    return status_map.get(status, '未知状态')
