from flask import Flask, request, jsonify, render_template, send_file, current_app
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from datetime import datetime, timedelta
import numpy as np
import io
import base64
import warnings
from app.models import GameOrders
import pymysql

warnings.filterwarnings('ignore')


class GameOrdersReporter:
    def __init__(self, db_config=None):
        """
        初始化报表生成器
        """
        self.db_config = db_config
        self.setup_style()
        self._game_orders_model = None

    @property
    def game_orders_model(self):
        """延迟初始化 GameOrders 模型"""
        if self._game_orders_model is None:
            try:
                self._game_orders_model = GameOrders(self.db_config)
            except Exception as e:
                print(f"初始化数据库模型失败: {e}")
                # 创建没有数据库连接的模型，将使用模拟数据
                self._game_orders_model = GameOrders(None)  # 传入None使用模拟数据
        return self._game_orders_model

    def get_game_orders_data(self, start_date=None, end_date=None, game_codes=None,
                             fail_reasons=None, machine_ids=None):
        """
        从数据库获取游戏订单数据，支持筛选条件
        """
        try:
            df = self.game_orders_model.get_game_orders_data(
                start_date=start_date,
                end_date=end_date,
                game_codes=game_codes,
                fail_reasons=fail_reasons,
                machine_ids=machine_ids
            )

            # 如果数据库没有数据，使用模拟数据
            if df is None or df.empty:
                print("数据库无数据，使用模拟数据")
                df = self.game_orders_model.generate_sample_data(start_date, end_date)

            return df

        except Exception as e:
            print(f"获取游戏订单数据失败: {e}")
            # 返回模拟数据用于测试
            return self.game_orders_model.generate_sample_data(start_date, end_date)

    def setup_style(self):
        """设置图表样式"""
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")

    def create_dashboard(self, df, filters=None):
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 使用黑体
        plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

        """创建数据可视化仪表板"""
        fig = plt.figure(figsize=(20, 15))

        # 1. 各游戏订单数量分布
        plt.subplot(3, 3, 1)
        game_counts = df['game_code'].value_counts()
        plt.pie(game_counts.values, labels=game_counts.index, autopct='%1.1f%%')
        plt.title('各游戏订单数量分布')

        # 2. 订单状态分布
        plt.subplot(3, 3, 2)
        status_mapping = {'1': '处理中', '1008': '处理中', '9000': '处理中', '9002': '截图成功', '9003': '查询失败',
                          '9004': '截图失败'}
        df['status_name'] = df['status_code'].map(status_mapping)
        status_counts = df['status_name'].value_counts()
        colors = ['green', 'red', 'orange', 'gray']
        plt.bar(status_counts.index, status_counts.values, color=colors)
        plt.title('订单状态分布')
        plt.ylabel('数量')
        plt.xticks(rotation=45)

        # 3. 失败原因分布
        plt.subplot(3, 3, 3)
        fail_df = df[df['fail_reason'] != '']
        if not fail_df.empty:
            fail_reason_counts = fail_df['fail_reason'].value_counts()
            # 只显示前10个失败原因
            top_fail_reasons = fail_reason_counts.head(10)
            if len(top_fail_reasons) > 0:
                sns.barplot(y=top_fail_reasons.index, x=top_fail_reasons.values)
                plt.title('失败原因分布 (Top 10)')
                plt.xlabel('数量')
            else:
                plt.text(0.5, 0.5, '无失败数据', ha='center', va='center')
                plt.title('失败原因分布')
        else:
            plt.text(0.5, 0.5, '无失败数据', ha='center', va='center')
            plt.title('失败原因分布')

        # 4. 机器ID订单分布（前10）
        plt.subplot(3, 3, 4)
        machine_counts = df['machine_id'].value_counts().head(10)
        if len(machine_counts) > 0:
            sns.barplot(y=machine_counts.values, x=machine_counts.index)
            plt.title('执行机器订单分布（Top 10）')
            plt.xlabel('订单数量')
        else:
            plt.text(0.5, 0.5, '无机器的数据', ha='center', va='center')
            plt.title('执行机器订单分布')

        # 5. 时间趋势 - 每日订单量
        plt.subplot(3, 3, 5)
        daily_trend = df.groupby(df['create_time'].dt.date).size()
        if len(daily_trend) > 0:
            daily_trend.plot(kind='line', marker='o')
            plt.title('每日订单数量趋势')
            plt.xlabel('日期')
            plt.ylabel('订单数量')
            plt.xticks(rotation=45)
        else:
            plt.text(0.5, 0.5, '无时间序列数据', ha='center', va='center')
            plt.title('每日订单数量趋势')

        # 6. 各游戏成功率
        plt.subplot(3, 3, 6)
        success_rate = df.groupby('game_code')['status_code'].apply(
            lambda x: (x == '9002').sum() / len(x) * 100 if len(x) > 0 else 0
        ).sort_values()
        if len(success_rate) > 0:
            success_rate.plot(kind='barh')
            plt.title('各游戏成功率')
            plt.xlabel('成功率 (%)')
            plt.ylabel('游戏类型')
        else:
            plt.text(0.5, 0.5, '无游戏数据', ha='center', va='center')
            plt.title('各游戏成功率')

        # 7. 各机器成功率（前10）
        plt.subplot(3, 3, 7)
        machine_success = df.groupby('machine_id')['status_code'].apply(
            lambda x: (x == '9002').sum() / len(x) * 100 if len(x) > 0 else 0
        ).sort_values(ascending=False).head(10)
        if len(machine_success) > 0:
            machine_success.plot(kind='bar')
            plt.title('各机器成功率（Top 10）')
            plt.ylabel('成功率 (%)')
            plt.xticks(rotation=45)
        else:
            plt.text(0.5, 0.5, '无机器的数据', ha='center', va='center')
            plt.title('各机器成功率')

        # 添加筛选条件说明
        filter_text = "筛选条件: "
        if filters:
            filter_parts = []
            if filters.get('start_date'):
                filter_parts.append(f"开始日期: {filters['start_date']}")
            if filters.get('end_date'):
                filter_parts.append(f"结束日期: {filters['end_date']}")
            if filters.get('game_codes'):
                filter_parts.append(f"游戏: {', '.join(filters['game_codes'])}")
            if filters.get('fail_reasons'):
                filter_parts.append(f"失败原因: {', '.join(filters['fail_reasons'])}")

            filter_text += " | ".join(filter_parts) if filter_parts else "无"
        else:
            filter_text += "无"

        plt.figtext(0.5, 0.01, filter_text, ha="center", fontsize=10,
                    bbox={"facecolor": "orange", "alpha": 0.2, "pad": 5})

        plt.tight_layout(rect=[0, 0.03, 1, 0.97])
        return fig

    def generate_statistics_report(self, df):
        """生成统计报告"""
        total_orders = len(df)
        success_orders = len(df[df['status_code'] == '9002'])
        fail_orders = len(df[df['status_code'] != '9002'])

        # 计算时间范围
        if len(df) > 0:
            time_range = f"{df['create_time'].min().strftime('%Y-%m-%d %H:%M')} 至 {df['create_time'].max().strftime('%Y-%m-%d %H:%M')}"
            days_diff = max(1, (df['create_time'].max() - df['create_time'].min()).days)
            daily_avg = total_orders / days_diff
        else:
            time_range = "无数据"
            daily_avg = 0

        report = {
            '总订单数量': total_orders,
            '成功订单数量': success_orders,
            '失败订单数量': fail_orders,
            '成功率': f"{success_orders / total_orders * 100:.2f}%" if total_orders > 0 else "0%",
            '统计时间范围': time_range,
            '游戏数量': df['game_code'].nunique(),
            '机器数量': df['machine_id'].nunique(),
            '涉及用户数量': df['user_id'].nunique(),
            '日均订单量': f"{daily_avg:.1f}"
        }

        # 游戏详细统计
        if len(df) > 0:
            game_stats = df.groupby('game_code').agg({
                'id': 'nunique',
                'machine_id': 'nunique',
                'status_code': lambda x: (x == '9002').sum() / len(x) * 100 if len(x) > 0 else 0
            }).round(2)
            game_stats.columns = ['订单数量', '机器数量', '成功率(%)']
        else:
            game_stats = pd.DataFrame(columns=['订单数量', '机器数量', '成功率(%)'])

        # 失败原因统计
        if len(df) > 0:
            fail_stats = df[df['fail_reason'] != '']['fail_reason'].value_counts().head(10)
        else:
            fail_stats = pd.Series(dtype=object)

        # 状态分布
        status_mapping = {'1': '处理中', '1008': '处理中', '9000': '处理中', '9002': '成功', '9003': '查询失败',
                          '9004': '截图失败'}
        if len(df) > 0:
            status_distribution = df['status_code'].value_counts().sort_index()
            status_distribution.index = [status_mapping.get(str(i), f'未知{i}') for i in status_distribution.index]
        else:
            status_distribution = pd.Series(dtype=object)

        return report, game_stats, fail_stats, status_distribution

    def get_available_filters(self):
        """获取可用的筛选选项"""
        try:
            return self.game_orders_model.get_available_filters()
        except Exception as e:
            print(f"获取筛选选项失败: {e}")
            # 关闭模型连接并重新创建
            if self._game_orders_model:
                self._game_orders_model.close()
                self._game_orders_model = None

            # 返回空选项
            return {
                'game_codes': [],
                'fail_reasons': [],
                'machine_ids': [],
            }