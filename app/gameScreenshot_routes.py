from flask import Blueprint, jsonify, request, send_file
from app.generate_report import GameOrdersReporter
import matplotlib

matplotlib.use('Agg')  # 在Web环境中必须使用非交互式后端

import matplotlib.pyplot as plt
from datetime import datetime
import io
import base64

game_bp = Blueprint('main', __name__)
# 执行查询

# 初始化报表生成器
db_config = {
    'type': 'mysql',
    'host': '121.43.136.162',
    'port': '3310',
    'user': 'rpa_user',
    'password': 'Yzk3NT@#%asd14598',
    'database': 'ysy-rpa-database-test'
}

reporter = GameOrdersReporter(db_config)


@game_bp.route('/games_order/api/filter-options')
def get_filter_options():
    """获取可用的筛选选项"""
    try:
        options = reporter.get_available_filters()
        return jsonify(options)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@game_bp.route('/games_order/api/report', methods=['POST'])
def generate_report():
    """生成报表数据"""
    try:
        # 获取请求参数
        filters = request.json or {}
        # 获取数据
        df = reporter.get_game_orders_data(
            start_date=filters.get('start_date'),
            end_date=filters.get('end_date'),
            game_codes=filters.get('game_codes'),
            fail_reasons=filters.get('fail_reasons'),
            machine_ids=filters.get('machine_ids')
        )
        if df is None or df.empty:
            return jsonify({'error': '未获取到数据'}), 404

        # 生成图表
        fig = reporter.create_dashboard(df, filters)

        # 将图表转换为Base64编码的图片
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        plt.close(fig)

        # 生成统计报告
        report, game_stats, fail_stats, status_distribution = reporter.generate_statistics_report(df)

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


@game_bp.route('/games_order/api/export-chart', methods=['GET'])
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
        df = reporter.get_game_orders_data(
            start_date=filters.get('start_date'),
            end_date=filters.get('end_date'),
            game_codes=filters.get('game_codes'),
            fail_reasons=filters.get('fail_reasons'),
            machine_ids=filters.get('machine_ids')
        )

        if df is None or df.empty:
            return jsonify({'error': '未获取到数据'}), 404

        # 生成图表
        fig = reporter.create_dashboard(df, filters)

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