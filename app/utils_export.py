"""
数据导出工具模块
支持Excel、CSV、JSON等格式导出
"""

import csv
import json
from io import StringIO, BytesIO
from datetime import datetime


class DataExporter:
    """数据导出工具类"""
    
    @staticmethod
    def export_to_csv(data, headers=None, filename=None):
        """
        导出数据为CSV格式
        
        Args:
            data: 数据列表，每个元素是字典
            headers: 列头列表，如果为None则从第一个数据项获取键
            filename: 导出文件名（不含扩展名）
            
        Returns:
            (bytes, filename): (CSV文件内容, 完整文件名)
        """
        if not data:
            data = []
            
        # 如果没有指定headers，从第一个数据项获取
        if headers is None and data:
            headers = list(data[0].keys())
        elif headers is None:
            headers = []
            
        # 创建CSV文件
        output = StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        writer.writerow(headers)
        
        # 写入数据
        for row in data:
            row_data = []
            for header in headers:
                value = row.get(header, '')
                # 处理datetime类型
                if isinstance(value, datetime):
                    value = value.strftime('%Y-%m-%d %H:%M:%S')
                elif value is None:
                    value = ''
                row_data.append(value)
            writer.writerow(row_data)
        
        # 生成文件名
        if filename is None:
            filename = 'export'
        full_filename = f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return output.getvalue().encode('utf-8-sig'), full_filename
    
    @staticmethod
    def export_to_json(data, filename=None):
        """
        导出数据为JSON格式
        
        Args:
            data: 数据列表或字典
            filename: 导出文件名（不含扩展名）
            
        Returns:
            (bytes, filename): (JSON文件内容, 完整文件名)
        """
        # 处理datetime类型
        def json_serial(obj):
            if isinstance(obj, datetime):
                return obj.strftime('%Y-%m-%d %H:%M:%S')
            raise TypeError(f"Type {type(obj)} not serializable")
        
        json_str = json.dumps(data, ensure_ascii=False, default=json_serial, indent=2)
        
        # 生成文件名
        if filename is None:
            filename = 'export'
        full_filename = f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        return json_str.encode('utf-8'), full_filename
    
    @staticmethod
    def export_to_excel(data, headers=None, sheet_name='Sheet1', filename=None):
        """
        导出数据为Excel格式
        
        Args:
            data: 数据列表，每个元素是字典
            headers: 列头列表，如果为None则从第一个数据项获取键
            sheet_name: Excel工作表名称
            filename: 导出文件名（不含扩展名）
            
        Returns:
            (bytes, filename): (Excel文件内容, 完整文件名)
        """
        try:
            import xlsxwriter
            
            if not data:
                data = []
                
            # 如果没有指定headers，从第一个数据项获取
            if headers is None and data:
                headers = list(data[0].keys())
            elif headers is None:
                headers = []
                
            # 创建Excel文件
            output = BytesIO()
            workbook = xlsxwriter.Workbook(output)
            worksheet = workbook.add_worksheet(sheet_name)
            
            # 设置表头样式
            header_format = workbook.add_format({
                'bold': True,
                'font_color': 'white',
                'bg_color': '#4a5568',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter'
            })
            
            # 设置数据样式
            data_format = workbook.add_format({
                'border': 1,
                'align': 'left',
                'valign': 'vcenter'
            })
            
            # 写入表头
            for col, header in enumerate(headers):
                worksheet.write(0, col, header, header_format)
            
            # 写入数据
            for row_idx, row in enumerate(data, start=1):
                for col, header in enumerate(headers):
                    value = row.get(header, '')
                    # 处理datetime类型
                    if isinstance(value, datetime):
                        value = value.strftime('%Y-%m-%d %H:%M:%S')
                    elif value is None:
                        value = ''
                    worksheet.write(row_idx, col, value, data_format)
            
            # 自动调整列宽
            for col in range(len(headers)):
                worksheet.set_column(col, col, 15)
            
            workbook.close()
            
            # 生成文件名
            if filename is None:
                filename = 'export'
            full_filename = f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            return output.getvalue(), full_filename
            
        except ImportError:
            # 如果没有安装xlsxwriter，返回CSV格式
            return DataExporter.export_to_csv(data, headers, filename)


# 便捷函数
def export_csv(data, headers=None, filename=None):
    """便捷函数：导出CSV"""
    return DataExporter.export_to_csv(data, headers, filename)


def export_json(data, filename=None):
    """便捷函数：导出JSON"""
    return DataExporter.export_to_json(data, filename)


def export_excel(data, headers=None, sheet_name='Sheet1', filename=None):
    """便捷函数：导出Excel"""
    return DataExporter.export_to_excel(data, headers, sheet_name, filename)