#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将Markdown操作手册转换为DOC格式
"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn

def create_manual():
    # 创建文档
    doc = Document()
    
    # 设置文档属性
    doc.core_properties.title = "任务管理系统操作手册"
    doc.core_properties.author = "系统开发团队"
    doc.core_properties.subject = "系统操作指南"
    doc.core_properties.category = "操作手册"
    doc.core_properties.comments = "版本：v1.0"
    
    # 设置默认字体
    style = doc.styles['Normal']
    font = style.font
    font.name = '微软雅黑'
    font.size = Pt(11)
    font.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    # 设置页面边距
    sections = doc.sections
    for section in sections:
        section.left_margin = Cm(2.54)
        section.right_margin = Cm(2.54)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
    
    # ============== 封面 ==============
    # 标题
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run("任务管理系统")
    title_run.font.name = '微软雅黑'
    title_run.font.size = Pt(24)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0, 51, 102)
    title_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run("操作手册")
    subtitle_run.font.name = '微软雅黑'
    subtitle_run.font.size = Pt(20)
    subtitle_run.font.bold = True
    subtitle_run.font.color.rgb = RGBColor(51, 51, 51)
    subtitle_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 版本信息
    version = doc.add_paragraph()
    version.alignment = WD_ALIGN_PARAGRAPH.CENTER
    version_run = version.add_run("版本：v1.0")
    version_run.font.name = '微软雅黑'
    version_run.font.size = Pt(12)
    version_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    date = doc.add_paragraph()
    date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_run = date.add_run("更新日期：2026年5月")
    date_run.font.name = '微软雅黑'
    date_run.font.size = Pt(12)
    date_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    author = doc.add_paragraph()
    author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author_run = author.add_run("作者：系统开发团队")
    author_run.font.name = '微软雅黑'
    author_run.font.size = Pt(12)
    author_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    # ============== 目录 ==============
    doc.add_section(WD_SECTION.NEW_PAGE)
    
    toc_heading = doc.add_paragraph()
    toc_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    toc_run = toc_heading.add_run("目录")
    toc_run.font.name = '微软雅黑'
    toc_run.font.size = Pt(16)
    toc_run.font.bold = True
    toc_run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    doc.add_paragraph()
    
    # 目录项
    toc_items = [
        ("一、系统概述", 3),
        ("二、快速开始", 4),
        ("三、公开任务查看", 5),
        ("四、用户认证", 7),
        ("五、任务管理（登录后）", 8),
        ("六、Bug管理", 10),
        ("七、改进建议", 11),
        ("八、技术说明", 12),
        ("九、常见问题", 13),
        ("十、联系方式", 14)
    ]
    
    for item, page in toc_items:
        toc_paragraph = doc.add_paragraph()
        toc_paragraph.add_run(item)
        toc_paragraph.add_run(" " * (40 - len(item)))
        toc_paragraph.add_run(str(page))
    
    # ============== 正文 ==============
    doc.add_section(WD_SECTION.NEW_PAGE)
    
    # 第一章：系统概述
    heading1(doc, "一、系统概述")
    paragraph(doc, "本系统是一个任务管理平台，旨在帮助团队高效管理和跟踪任务需求。系统提供公开任务查看功能和完整的任务管理功能。")
    
    subheading(doc, "1.1 主要功能模块")
    table_data = [
        ["模块", "功能描述", "访问权限"],
        ["公开任务", "无需登录查看所有任务", "公开"],
        ["用户认证", "登录、注册、密码管理", "受限"],
        ["任务管理", "创建、编辑、承接任务", "登录用户"],
        ["Bug管理", "报告和处理Bug", "登录用户"],
        ["改进建议", "提交和管理改进建议", "登录用户"]
    ]
    add_table(doc, table_data)
    
    # 第二章：快速开始
    heading1(doc, "二、快速开始")
    
    subheading(doc, "2.1 访问系统")
    paragraph(doc, "公开访问（无需登录）：")
    paragraph(doc, "- 地址：http://127.0.0.1:5002")
    paragraph(doc, "- 功能：查看所有任务，支持筛选")
    paragraph(doc)
    paragraph(doc, "登录访问：")
    paragraph(doc, "- 地址：http://127.0.0.1:5002/auth/login")
    paragraph(doc, "- 功能：完整的任务管理功能")
    
    subheading(doc, "2.2 系统架构")
    paragraph(doc, "├── 前端页面")
    paragraph(doc, "│   ├── 公开任务列表 (/public/tasks)")
    paragraph(doc, "│   ├── 登录页面 (/auth/login)")
    paragraph(doc, "│   ├── 注册页面 (/apply)")
    paragraph(doc, "│   └── 仪表盘 (/dashboard)")
    paragraph(doc, "├── 后端接口")
    paragraph(doc, "│   ├── 用户认证 API (/auth/*)")
    paragraph(doc, "│   ├── 任务管理 API")
    paragraph(doc, "│   └── Bug管理 API")
    paragraph(doc, "└── 数据库")
    paragraph(doc, "    ├── 任务表 (tasks)")
    paragraph(doc, "    ├── 用户表 (sys_user)")
    paragraph(doc, "    └── 部门表 (sys_dept)")
    
    # 第三章：公开任务查看
    heading1(doc, "三、公开任务查看")
    
    subheading(doc, "3.1 访问方式")
    paragraph(doc, "直接访问首页即可查看公开任务列表：")
    paragraph(doc, "http://127.0.0.1:5002")
    
    subheading(doc, "3.2 页面布局")
    paragraph(doc, "顶部区域：")
    paragraph(doc, "- 系统标题和简介")
    paragraph(doc, "- 登录按钮（跳转至登录页）")
    paragraph(doc)
    paragraph(doc, "统计卡片：")
    paragraph(doc, "- 任务总数")
    paragraph(doc, "- 待承接任务数")
    paragraph(doc, "- 进行中任务数")
    paragraph(doc, "- 已完成任务数")
    paragraph(doc)
    paragraph(doc, "筛选区域：")
    paragraph(doc, "支持多条件组合筛选：")
    paragraph(doc, "- 状态：待承接、已承接、进行中、优化中、已完成、已取消")
    paragraph(doc, "- 优先级：紧急、高、中、低")
    paragraph(doc, "- 部门：所有部门列表")
    paragraph(doc, "- 发起人：所有用户列表")
    paragraph(doc, "- 承接人：所有用户列表 + 未分配")
    
    subheading(doc, "3.3 筛选操作步骤")
    paragraph(doc, "1. 选择筛选条件")
    paragraph(doc, "   - 点击下拉框选择需要的筛选条件")
    paragraph(doc, "   - 支持多选条件组合")
    paragraph(doc)
    paragraph(doc, "2. 执行筛选")
    paragraph(doc, "   - 点击「筛选」按钮应用筛选条件")
    paragraph(doc, "   - 页面自动刷新显示匹配结果")
    paragraph(doc)
    paragraph(doc, "3. 重置筛选")
    paragraph(doc, "   - 点击「重置」按钮清除所有筛选条件")
    paragraph(doc, "   - 返回全部任务列表")
    
    subheading(doc, "3.4 任务状态说明")
    table_data = [
        ["状态", "图标颜色", "说明"],
        ["待承接", "黄色", "等待有人承接的任务"],
        ["已承接", "蓝色", "已被承接但尚未开始"],
        ["进行中", "紫色", "正在处理中"],
        ["优化中", "粉色", "需要优化改进"],
        ["已完成", "绿色", "已完成的任务"],
        ["已取消", "灰色", "已取消的任务"]
    ]
    add_table(doc, table_data)
    
    subheading(doc, "3.5 优先级说明")
    table_data = [
        ["优先级", "图标颜色", "说明"],
        ["紧急", "红色", "需要立即处理"],
        ["高", "橙色", "高优先级"],
        ["中", "蓝色", "中等优先级"],
        ["低", "绿色", "低优先级"]
    ]
    add_table(doc, table_data)
    
    # 第四章：用户认证
    heading1(doc, "四、用户认证")
    
    subheading(doc, "4.1 登录系统")
    paragraph(doc, "访问地址：http://127.0.0.1:5002/auth/login")
    paragraph(doc)
    paragraph(doc, "登录步骤：")
    paragraph(doc, "1. 输入用户名")
    paragraph(doc, "2. 输入密码")
    paragraph(doc, "3. 点击「登录」按钮")
    paragraph(doc)
    paragraph(doc, "默认管理员账号：")
    paragraph(doc, "- 用户名：admin")
    paragraph(doc, "- 密码：请联系系统管理员")
    
    subheading(doc, "4.2 注册账号")
    paragraph(doc, "访问地址：http://127.0.0.1:5002/apply")
    paragraph(doc)
    paragraph(doc, "注册步骤：")
    paragraph(doc, "1. 填写用户名")
    paragraph(doc, "2. 设置密码（至少6位）")
    paragraph(doc, "3. 填写真实姓名")
    paragraph(doc, "4. 填写手机号")
    paragraph(doc, "5. 填写邮箱")
    paragraph(doc, "6. 选择所属部门")
    paragraph(doc, "7. 点击「提交申请」")
    paragraph(doc)
    paragraph(doc, "注意：注册后需要等待管理员审核通过才能登录")
    
    subheading(doc, "4.3 修改密码")
    paragraph(doc, "登录后可通过系统菜单访问修改密码功能。")
    
    # 第五章：任务管理（登录后）
    heading1(doc, "五、任务管理（登录后）")
    
    subheading(doc, "5.1 仪表盘")
    paragraph(doc, "访问地址：http://127.0.0.1:5002/dashboard")
    paragraph(doc)
    paragraph(doc, "仪表盘展示：")
    paragraph(doc, "- 任务统计概览")
    paragraph(doc, "- 个人任务列表")
    paragraph(doc, "- 关联Bug列表")
    paragraph(doc, "- 最近活动记录")
    
    subheading(doc, "5.2 创建任务")
    paragraph(doc, "1. 进入任务管理页面")
    paragraph(doc, "2. 点击「新建任务」按钮")
    paragraph(doc, "3. 填写任务表单：")
    paragraph(doc, "   - 任务描述")
    paragraph(doc, "   - 优先级")
    paragraph(doc, "   - 部门")
    paragraph(doc, "   - 承接人（可选）")
    paragraph(doc, "   - 预计完成时间")
    paragraph(doc, "4. 点击「提交」保存")
    
    subheading(doc, "5.3 承接任务")
    paragraph(doc, "1. 在任务列表中找到待承接任务")
    paragraph(doc, "2. 点击「承接任务」按钮")
    paragraph(doc, "3. 确认承接操作")
    
    subheading(doc, "5.4 完成任务")
    paragraph(doc, "1. 在任务列表中找到进行中的任务")
    paragraph(doc, "2. 点击「完成任务」按钮")
    paragraph(doc, "3. 填写完成说明（可选）")
    paragraph(doc, "4. 确认完成操作")
    
    # 第六章：Bug管理
    heading1(doc, "六、Bug管理")
    
    subheading(doc, "6.1 报告Bug")
    paragraph(doc, "1. 进入Bug管理页面")
    paragraph(doc, "2. 点击「报告Bug」按钮")
    paragraph(doc, "3. 填写Bug信息：")
    paragraph(doc, "   - 关联任务（可选）")
    paragraph(doc, "   - Bug描述")
    paragraph(doc, "   - 严重程度")
    paragraph(doc, "   - 复现步骤")
    paragraph(doc, "4. 点击「提交」保存")
    
    subheading(doc, "6.2 处理Bug")
    paragraph(doc, "1. 在Bug列表中选择待处理Bug")
    paragraph(doc, "2. 点击「处理」按钮")
    paragraph(doc, "3. 分配处理人")
    paragraph(doc, "4. 更新Bug状态")
    
    # 第七章：改进建议
    heading1(doc, "七、改进建议")
    
    subheading(doc, "7.1 提交建议")
    paragraph(doc, "1. 进入改进建议页面")
    paragraph(doc, "2. 点击「提交建议」按钮")
    paragraph(doc, "3. 填写建议内容：")
    paragraph(doc, "   - 关联任务（可选）")
    paragraph(doc, "   - 建议描述")
    paragraph(doc, "   - 分类")
    paragraph(doc, "4. 点击「提交」保存")
    
    # 第八章：技术说明
    heading1(doc, "八、技术说明")
    
    subheading(doc, "8.1 系统要求")
    paragraph(doc, "- Python 3.8+")
    paragraph(doc, "- MySQL 5.7+")
    paragraph(doc, "- Flask 2.3.2")
    
    subheading(doc, "8.2 依赖安装")
    paragraph(doc, "pip install -r requirements.txt")
    
    subheading(doc, "8.3 启动服务")
    paragraph(doc, "python run.py")
    
    subheading(doc, "8.4 项目结构")
    paragraph(doc, "new_flask-project/")
    paragraph(doc, "├── app/                     # 应用目录")
    paragraph(doc, "│   ├── __init__.py         # 应用初始化")
    paragraph(doc, "│   ├── routes.py           # 路由定义")
    paragraph(doc, "│   ├── routes_auth.py      # 认证路由")
    paragraph(doc, "│   ├── routes_task.py      # 任务路由")
    paragraph(doc, "│   ├── models_task.py      # 任务模型")
    paragraph(doc, "│   ├── models_auth.py      # 用户模型")
    paragraph(doc, "│   └── templates/          # HTML模板")
    paragraph(doc, "├── uploads/                # 上传文件目录")
    paragraph(doc, "├── .env                    # 环境配置")
    paragraph(doc, "├── requirements.txt        # 依赖列表")
    paragraph(doc, "└── run.py                  # 启动脚本")
    
    # 第九章：常见问题
    heading1(doc, "九、常见问题")
    
    subheading(doc, "9.1 无法访问系统")
    paragraph(doc, "问题：访问 http://127.0.0.1:5002 显示无法访问")
    paragraph(doc)
    paragraph(doc, "解决方案：")
    paragraph(doc, "1. 确认服务已启动：python run.py")
    paragraph(doc, "2. 检查端口是否被占用：端口5002")
    paragraph(doc, "3. 确认数据库连接正常")
    
    subheading(doc, "9.2 登录失败")
    paragraph(doc, "问题：用户名或密码错误")
    paragraph(doc)
    paragraph(doc, "解决方案：")
    paragraph(doc, "1. 检查用户名和密码是否正确")
    paragraph(doc, "2. 确认账号已被管理员激活")
    paragraph(doc, "3. 联系管理员重置密码")
    
    subheading(doc, "9.3 任务筛选无结果")
    paragraph(doc, "问题：筛选后显示暂无任务数据")
    paragraph(doc)
    paragraph(doc, "解决方案：")
    paragraph(doc, "1. 检查筛选条件是否过于严格")
    paragraph(doc, "2. 尝试重置筛选条件")
    paragraph(doc, "3. 确认数据库中存在任务数据")
    
    # 第十章：联系方式
    heading1(doc, "十、联系方式")
    paragraph(doc, "如有问题或建议，请联系系统管理员：")
    paragraph(doc, "- 邮箱：admin@example.com")
    paragraph(doc, "- 电话：请联系管理员获取")
    
    # 保存文档
    doc.save("操作手册_任务管理系统.docx")
    print("操作手册已成功生成：操作手册_任务管理系统.docx")

def heading1(doc, text):
    """添加一级标题"""
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph.paragraph_format.space_after = Pt(12)
    run = paragraph.add_run(text)
    run.font.name = '微软雅黑'
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 51, 102)
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

def subheading(doc, text):
    """添加二级标题"""
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(text)
    run.font.name = '微软雅黑'
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = RGBColor(51, 51, 51)
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

def paragraph(doc, text=""):
    """添加正文段落"""
    paragraph = doc.add_paragraph(text)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    paragraph.paragraph_format.line_spacing = Pt(18)
    paragraph.paragraph_format.space_after = Pt(6)
    for run in paragraph.runs:
        run.font.name = '微软雅黑'
        run.font.size = Pt(11)
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

def add_table(doc, data):
    """添加表格"""
    table = doc.add_table(rows=len(data), cols=len(data[0]))
    table.style = 'Table Grid'
    
    for i, row in enumerate(data):
        for j, cell in enumerate(row):
            table.cell(i, j).text = cell
            # 设置表头样式
            if i == 0:
                for run in table.cell(i, j).paragraphs[0].runs:
                    run.font.bold = True
                    run.font.name = '微软雅黑'
                    run.font.size = Pt(11)
                    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            else:
                for run in table.cell(i, j).paragraphs[0].runs:
                    run.font.name = '微软雅黑'
                    run.font.size = Pt(11)
                    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    doc.add_paragraph()

if __name__ == '__main__':
    create_manual()