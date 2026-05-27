// operation_retention.js

// 全局变量存储读取的数据
let allData = [];
let currentFileName = '';
let fileStats = {}; // 存储每个文件的统计数据

// DOM加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM已加载，开始初始化评论留存率审核功能');

    // 检查关键DOM元素是否存在
    const criticalElements = [
        'folder-input',
        'analyze-btn',
        'data-summary',
        'summary-table-body',
        'charts-container'
    ];

    criticalElements.forEach(id => {
        const element = document.getElementById(id);
        console.log(`元素 ${id}:`, element ? '存在' : '不存在');
    });

    // 初始化事件监听器
    initEventListeners();
});

// 初始化事件监听器
//function initEventListeners() {
//    // 监听文件夹选择
//    const folderInput = document.getElementById('folder-input');
//    if (folderInput) {
//        folderInput.addEventListener('change', handleFolderSelection);
//    } else {
//        console.error('找不到文件夹输入元素');
//    }
//
//    // 开始分析按钮
//    const analyzeBtn = document.getElementById('analyze-btn');
//    if (analyzeBtn) {
//        analyzeBtn.addEventListener('click', startAnalysis);
//    } else {
//        console.error('找不到分析按钮元素');
//    }
//
//    // 添加键盘快捷键
//    document.addEventListener('keydown', function(e) {
//        // Ctrl + K 聚焦搜索框
//        if (e.ctrlKey && e.key === 'k') {
//            e.preventDefault();
//            const searchInput = document.getElementById('search-input');
//            if (searchInput) {
//                searchInput.focus();
//            }
//        }
//    });
//}

// 全局变量存储导出数据
let exportData = null;

// 初始化事件监听器 - 添加新按钮的监听
function initEventListeners() {
    // 监听文件夹选择
    const folderInput = document.getElementById('folder-input');
    if (folderInput) {
        folderInput.addEventListener('change', handleFolderSelection);
    } else {
        console.error('找不到文件夹输入元素');
    }

    // 开始分析按钮
    const analyzeBtn = document.getElementById('analyze-btn');
    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', startAnalysis);
    } else {
        console.error('找不到分析按钮元素');
    }

    // 导出报表按钮
    const exportBtn = document.getElementById('export-btn');
    if (exportBtn) {
        exportBtn.addEventListener('click', handleExport);
    } else {
        console.error('找不到导出按钮元素');
    }

    // 刷新页面按钮
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', handleRefresh);
    } else {
        console.error('找不到刷新按钮元素');
    }

    // 添加键盘快捷键
    document.addEventListener('keydown', function(e) {
        // Ctrl + K 聚焦搜索框
        if (e.ctrlKey && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.getElementById('search-input');
            if (searchInput) {
                searchInput.focus();
            }
        }

        // Ctrl + E 导出报表
        if (e.ctrlKey && e.key === 'e') {
            e.preventDefault();
            if (!exportBtn.disabled) {
                handleExport();
            }
        }

        // Ctrl + R 刷新页面
        if (e.ctrlKey && e.key === 'r') {
            e.preventDefault();
            handleRefresh();
        }
    });
}

// 处理刷新功能
function handleRefresh() {
    if (confirm('确定要刷新页面吗？所有未保存的数据将会丢失。')) {
        // 清理图表资源
        cleanupCharts();

        // 重置所有数据
        allData = [];
        exportData = null;
        fileStats = {};
        currentFileName = '';

        // 重置UI状态
        const folderInput = document.getElementById('folder-input');
        if (folderInput) folderInput.value = '';

        const fileList = document.getElementById('file-list');
        if (fileList) fileList.innerHTML = '';

        const chartsContainer = document.getElementById('charts-container');
        if (chartsContainer) chartsContainer.innerHTML = '';

        const dataSummary = document.getElementById('data-summary');
        if (dataSummary) dataSummary.style.display = 'none';

        const statsOverview = document.getElementById('stats-overview');
        if (statsOverview) statsOverview.style.display = 'none';

        // 重置复选框
        const checkboxes = document.querySelectorAll('input[name="chart-type"]');
        checkboxes.forEach(checkbox => {
            checkbox.checked = true;
        });

        // 禁用导出按钮
        const exportBtn = document.getElementById('export-btn');
        if (exportBtn) exportBtn.disabled = true;

        // 显示成功消息
        showSuccess('页面已刷新，可以重新选择文件夹进行分析');

        console.log('页面已刷新，所有数据已重置');
    }
}

// 处理导出功能
function handleExport() {
    if (!exportData) {
        showError('没有可导出的数据，请先进行分析');
        return;
    }

    // 显示导出选项
    showExportOptions();
}

function showExportOptions() {
    const exportDialog = document.createElement('div');
    exportDialog.className = 'export-dialog';
    exportDialog.innerHTML = `
        <div class="export-dialog-content">
            <h3>导出数据报表</h3>
            <p class="export-description">选择要导出的内容类型：</p>
            <div class="export-options">
                <label>
                    <input type="checkbox" name="export-type" value="summary" checked>
                    <span class="option-title">数据摘要表格</span>
                    <span class="option-description">包含各文件、各平台的详细统计表格</span>
                </label>
                <label>
                    <input type="checkbox" name="export-type" value="charts">
                    <span class="option-title">图表数据</span>
                    <span class="option-description">包含生成图表所用的汇总数据</span>
                </label>
                <label>
                    <input type="checkbox" name="export-type" value="rawdata">
                    <span class="option-title">原始数据</span>
                    <span class="option-description">包含从Excel文件读取的原始评论数据</span>
                </label>
                <label>
                    <input type="checkbox" name="export-type" value="statistics">
                    <span class="option-title">统计报告</span>
                    <span class="option-description">包含整体统计指标和分析结果</span>
                </label>
            </div>
            <div class="export-format">
                <label>导出格式：</label>
                <select id="export-format">
                    <option value="excel">Excel (.xlsx) - 推荐格式</option>
                    <option value="csv">CSV (.csv) - 纯文本格式</option>
                </select>
            </div>
            <div class="export-preview">
                <h4>导出预览：</h4>
                <ul id="export-preview-list">
                    <li>数据摘要表格 (${Object.keys(fileStats).length} 个文件)</li>
                    <li>图表数据 (${exportData ? exportData.productsList.length : 0} 个平台)</li>
                    <li>统计报告 (整体分析结果)</li>
                </ul>
            </div>
            <div class="export-actions">
                <button id="confirm-export" class="btn btn-success">确认导出</button>
                <button id="cancel-export" class="btn btn-secondary">取消</button>
            </div>
            <div id="export-loading" class="export-loading">
                <div class="loading-spinner"></div>
                <p>正在生成报表，请稍候...</p>
            </div>
        </div>
    `;

    // 添加样式
    exportDialog.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 1000;
    `;

    exportDialog.querySelector('.export-dialog-content').style.cssText = `
        background: white;
        padding: 30px;
        border-radius: 10px;
        max-width: 500px;
        width: 90%;
        max-height: 80vh;
        overflow-y: auto;
    `;

    document.body.appendChild(exportDialog);

    // 添加事件监听
    exportDialog.querySelector('#confirm-export').addEventListener('click', function() {
        const selectedOptions = Array.from(exportDialog.querySelectorAll('input[name="export-type"]:checked'))
            .map(input => input.value);
        const format = exportDialog.querySelector('#export-format').value;

        if (selectedOptions.length === 0) {
            showError('请至少选择一种导出内容');
            return;
        }

        // 显示加载状态
        exportDialog.querySelector('#export-loading').classList.add('active');

        // 开始导出
        generateExport(selectedOptions, format, exportDialog);
    });

    exportDialog.querySelector('#cancel-export').addEventListener('click', function() {
        document.body.removeChild(exportDialog);
    });

    // 点击背景关闭
    exportDialog.addEventListener('click', function(e) {
        if (e.target === exportDialog) {
            document.body.removeChild(exportDialog);
        }
    });
}

// 生成导出文件
function generateExport(selectedOptions, format, dialog) {
    try {
        // 准备导出数据
        const exportContent = {
            summary: selectedOptions.includes('summary') ? generateSummaryData() : null,
            charts: selectedOptions.includes('charts') ? generateChartsData() : null,
            rawdata: selectedOptions.includes('rawdata') ? allData : null,
            statistics: selectedOptions.includes('statistics') ? generateStatistics() : null
        };

        let blob;
        let filename;

        switch (format) {
            case 'excel':
                const excelData = generateExcel(exportContent);
                blob = new Blob([excelData], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
                filename = `评论留存率分析_${new Date().toISOString().split('T')[0]}.xlsx`;
                break;

            case 'csv':
                const csvData = generateCSV(exportContent);
                blob = new Blob([csvData], { type: 'text/csv;charset=utf-8;' });
                filename = `评论留存率分析_${new Date().toISOString().split('T')[0]}.csv`;
                break;

            case 'pdf':
                // PDF导出需要额外的库，这里先提示
                showError('PDF导出功能正在开发中，请选择其他格式');
                dialog.querySelector('#export-loading').classList.remove('active');
                return;

            default:
                throw new Error('不支持的导出格式');
        }

        // 创建下载链接
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        // 关闭对话框
        document.body.removeChild(dialog);

        // 显示成功消息
        showSuccess(`报表已成功导出为 ${filename}`);

    } catch (error) {
        console.error('导出失败:', error);
        showError(`导出失败: ${error.message}`);
        dialog.querySelector('#export-loading').classList.remove('active');
    }
}

// 生成图表数据（用于Excel导出）
function generateChartDataForExcel() {
    if (!exportData) return [];

    const chartData = [];

    // 添加各平台数据
    exportData.productsList.forEach(product => {
        const productData = exportData.products[product];
        chartData.push({
            '平台名称': product,
            '评论总数': productData.totalComments,
            '留存数量': productData.existComments,
            '留存率(%)': productData.retentionRate.toFixed(2),
            '涉及文件数': productData.fileCount,
            '数据来源': Array.from(productData.files).join('; ')
        });
    });

    // 添加总计行
    chartData.push({
        '平台名称': '总计',
        '评论总数': exportData.totalComments,
        '留存数量': exportData.totalExist,
        '留存率(%)': exportData.totalRetention.toFixed(2),
        '涉及文件数': exportData.totalFiles,
        '数据来源': '所有文件'
    });

    return chartData;
}

// 生成平台详细数据
function generatePlatformData() {
    const platformData = [];

    Object.keys(fileStats).forEach(fileName => {
        const stats = fileStats[fileName];
        const platforms = ['抖音', 'b站', '快手', '小红书'];

        platforms.forEach(platform => {
            const platformStats = stats[platform] || { total: 0, exist: 0 };
            if (platformStats.total > 0) {
                platformData.push({
                    '文件名称': fileName,
                    '平台': platform,
                    '评论总数': platformStats.total,
                    '留存数量': platformStats.exist,
                    '留存率(%)': ((platformStats.exist / platformStats.total) * 100).toFixed(2),
                    '分析时间': new Date().toLocaleString()
                });
            }
        });
    });

    return platformData;
}

// 生成摘要数据
function generateSummaryData() {
    const summary = [];

    // 添加文件统计摘要
    Object.keys(fileStats).forEach(fileName => {
        const stats = fileStats[fileName];
        let totalComments = 0;
        let totalExist = 0;

        Object.keys(stats).forEach(platform => {
            totalComments += stats[platform].total;
            totalExist += stats[platform].exist;
        });

        const totalRetention = totalComments > 0 ? (totalExist / totalComments * 100).toFixed(2) : '0.00';

        summary.push({
            type: '文件统计',
            文件名称: fileName,
            快手评论数: stats['快手']?.total || 0,
            快手留存数: stats['快手']?.exist || 0,
            快手留存率: stats['快手'] ? ((stats['快手'].exist / stats['快手'].total) * 100).toFixed(2) + '%' : '0%',
            // 其他平台类似...
            总评论数: totalComments,
            总留存数: totalExist,
            总留存率: totalRetention + '%'
        });
    });

    return summary;
}

// 生成图表数据（Base64图片）
function generateChartsData() {
    const charts = [];
    const chartElements = document.querySelectorAll('.chart-item');

    chartElements.forEach((chartElement, index) => {
        try {
            const chart = echarts.getInstanceByDom(chartElement);
            if (chart) {
                const imageData = chart.getDataURL({
                    type: 'png',
                    pixelRatio: 2,
                    backgroundColor: '#fff'
                });
                charts.push({
                    name: `图表${index + 1}`,
                    data: imageData
                });
            }
        } catch (error) {
            console.error(`获取图表${index + 1}图片失败:`, error);
        }
    });

    return charts;
}

// 生成统计报告
function generateStatistics() {
    const totalFiles = Object.keys(fileStats).length;
    let totalComments = 0;
    let totalExist = 0;

    Object.keys(fileStats).forEach(fileName => {
        Object.keys(fileStats[fileName]).forEach(platform => {
            totalComments += fileStats[fileName][platform].total;
            totalExist += fileStats[fileName][platform].exist;
        });
    });

    const avgRetention = totalComments > 0 ? (totalExist / totalComments * 100).toFixed(2) : '0.00';

    return {
        分析时间: new Date().toLocaleString(),
        分析文件数: totalFiles,
        总评论数: totalComments,
        总留存数: totalExist,
        平均留存率: avgRetention + '%',
        分析平台: Object.keys(fileStats).reduce((platforms, fileName) => {
            Object.keys(fileStats[fileName]).forEach(platform => {
                if (!platforms.includes(platform)) platforms.push(platform);
            });
            return platforms;
        }, [])
    };
}

// 修改 generateExcel 函数，使其与页面报表格式一致
function generateExcel(exportContent) {
    const workbook = XLSX.utils.book_new();

    // 1. 数据摘要表格（与页面表格完全一致）
    if (exportContent.summary && exportContent.summary.length > 0) {
        // 创建与页面表格结构一致的摘要数据
        const summaryData = generateExcelSummaryData();
        const summarySheet = XLSX.utils.aoa_to_sheet(summaryData);

        // 设置列宽
        const colWidths = [
            {wch: 20}, // 文件名称
            {wch: 10}, {wch: 10}, {wch: 10}, // 快手
            {wch: 10}, {wch: 10}, {wch: 10}, // 抖音
            {wch: 10}, {wch: 10}, {wch: 10}, // 小红书
            {wch: 10}, {wch: 10}, {wch: 10}, // B站
            {wch: 10}, {wch: 10}, {wch: 10}  // 总计
        ];
        summarySheet['!cols'] = colWidths;

        XLSX.utils.book_append_sheet(workbook, summarySheet, '数据摘要');
    }

    // 2. 图表数据汇总（按平台统计）
    if (exportContent.chartData) {
        const chartDataSheet = XLSX.utils.json_to_sheet(exportContent.chartData);
        XLSX.utils.book_append_sheet(workbook, chartDataSheet, '图表数据');
    }

    // 3. 平台详细数据
    if (exportContent.platformData) {
        const platformSheet = XLSX.utils.json_to_sheet(exportContent.platformData);
        XLSX.utils.book_append_sheet(workbook, platformSheet, '平台详情');
    }

    // 4. 统计报告
    if (exportContent.statistics) {
        const statsArray = Object.keys(exportContent.statistics).map(key => ({
            '统计指标': key,
            '数值': exportContent.statistics[key]
        }));
        const statsSheet = XLSX.utils.json_to_sheet(statsArray);
        XLSX.utils.book_append_sheet(workbook, statsSheet, '统计报告');
    }

    // 生成Excel文件
    return XLSX.write(workbook, { bookType: 'xlsx', type: 'array' });
}

// 生成与页面表格一致的Excel摘要数据
function generateExcelSummaryData() {
    const data = [];

    // 表头（与页面表格完全一致）
    data.push(['文件名称',
        '抖音', '', '',
        'B站', '', '',
        '快手', '', '',
        '小红书', '', '',
        '总计', '', '']);

    data.push(['',
        '评论总数', '留存数', '留存率',
        '评论总数', '留存数', '留存率',
        '评论总数', '留存数', '留存率',
        '评论总数', '留存数', '留存率',
        '总评论数', '总留存数', '总留存率']);

    // 填充数据（使用fileStats中的数据）
    Object.keys(fileStats).forEach(fileName => {
        const stats = fileStats[fileName];
        const row = [fileName];

        // 定义平台顺序
        const platforms = ['抖音', 'b站', '快手', '小红书'];

        // 各平台数据
        platforms.forEach(platform => {
            const platformStats = stats[platform] || { total: 0, exist: 0 };
            const retentionRate = platformStats.total > 0 ?
                ((platformStats.exist / platformStats.total) * 100).toFixed(2) + '%' : '0%';

            row.push(platformStats.total, platformStats.exist, retentionRate);
        });

        // 总计数据
        let totalComments = 0;
        let totalExist = 0;

        platforms.forEach(platform => {
            const platformStats = stats[platform] || { total: 0, exist: 0 };
            totalComments += platformStats.total;
            totalExist += platformStats.exist;
        });

        const totalRetentionRate = totalComments > 0 ?
            ((totalExist / totalComments) * 100).toFixed(2) + '%' : '0%';

        row.push(totalComments, totalExist, totalRetentionRate);
        data.push(row);
    });

    return data;
}

// 生成CSV文件
function generateCSV(exportContent) {
    let csvContent = '';

    // 添加摘要数据
    if (exportContent.summary && exportContent.summary.length > 0) {
        csvContent += '数据摘要\n';
        const headers = Object.keys(exportContent.summary[0]);
        csvContent += headers.join(',') + '\n';

        exportContent.summary.forEach(row => {
            const values = headers.map(header => row[header]);
            csvContent += values.join(',') + '\n';
        });

        csvContent += '\n';
    }

    // 添加统计报告
    if (exportContent.statistics) {
        csvContent += '统计报告\n指标,数值\n';
        Object.keys(exportContent.statistics).forEach(key => {
            csvContent += `${key},${exportContent.statistics[key]}\n`;
        });
    }

    return csvContent;
}

// 在分析完成后启用导出按钮
function startAnalysis() {
    if (allData.length === 0) {
        showError('请先选择包含Excel文件的文件夹');
        return;
    }

    // 清理之前的图表
    cleanupCharts();

    // 获取选中的图表类型
    const selectedCharts = Array.from(document.querySelectorAll('input[name="chart-type"]:checked'))
        .map(input => input.value);

    if (selectedCharts.length === 0) {
        showError('请至少选择一种报表格式');
        return;
    }

    // 处理数据
    const processedData = processAllData(allData);

    // 保存导出数据
    exportData = processedData;

    // 启用导出按钮
    const exportBtn = document.getElementById('export-btn');
    if (exportBtn) exportBtn.disabled = false;

    // 更新统计概览
    updateStatsOverview(processedData);

    // 渲染图表
    renderCharts(processedData, selectedCharts);

    // 显示导出提示
    showSuccess('分析完成！您可以使用Ctrl+E快捷键或点击"导出报表"按钮保存分析结果');
}


// 处理文件夹选择
function handleFolderSelection(e) {
    const files = e.target.files;
    const fileListDiv = document.getElementById('file-list');

    if (!fileListDiv) {
        console.error('找不到文件列表显示区域');
        return;
    }

    fileListDiv.innerHTML = '';

    // 过滤出Excel文件
    const excelFiles = Array.from(files).filter(file => {
        return file.name.match(/\.(xlsx|xls)$/i);
    });

    if (excelFiles.length === 0) {
        fileListDiv.innerHTML = '<p class="error-message">未找到Excel文件，请选择包含Excel文件的文件夹</p>';
        return;
    }

    fileListDiv.innerHTML = `<p>已选择 ${excelFiles.length} 个Excel文件：</p>`;
    const list = document.createElement('ul');
    excelFiles.forEach(file => {
        const li = document.createElement('li');
        li.textContent = file.name;
        list.appendChild(li);
    });
    fileListDiv.appendChild(list);

    // 读取所有Excel文件
    readExcelFiles(excelFiles);
}

// 读取Excel文件
function readExcelFiles(files) {
    showLoading('正在读取Excel文件...');
    allData = [];
    fileStats = {}; // 重置文件统计
    const promises = [];

    files.forEach(file => {
        const promise = new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = function(e) {
                try {
                    console.log(`开始读取文件: ${file.name}, 大小: ${file.size} bytes`);

                    if (e.target.result.byteLength === 0) {
                        throw new Error('文件内容为空');
                    }

                    const data = new Uint8Array(e.target.result);
                    console.log(`文件数据长度: ${data.length}`);

                    // 检查是否是有效的Excel文件
                    if (data.length < 100) {
                        throw new Error('文件过小，可能不是有效的Excel文件');
                    }

                    const workbook = XLSX.read(data, {type: 'array'});
                    console.log(`工作簿包含工作表: ${workbook.SheetNames.join(', ')}`);

                    if (!workbook.SheetNames || workbook.SheetNames.length === 0) {
                        throw new Error('Excel文件中没有找到工作表');
                    }

                    // 处理工作簿数据
                    const processedData = processWorkbook(workbook, file.name);
                    console.log(`文件 ${file.name} 处理完成，得到 ${processedData.length} 条数据`);

                    allData = allData.concat(processedData);
                    resolve();
                } catch (error) {
                    console.error(`读取文件 ${file.name} 失败:`, error);
                    reject(new Error(`文件 ${file.name} 读取失败: ${error.message}`));
                }
            };

            reader.onerror = function(error) {
                console.error(`读取文件 ${file.name} 失败:`, error);
                reject(new Error(`文件 ${file.name} 读取错误: ${error.message}`));
            };

            reader.readAsArrayBuffer(file);
        });

        promises.push(promise);
    });

    // 所有文件读取完成后
    Promise.all(promises)
        .then(() => {
            hideLoading();
            console.log(`所有文件读取完成，总数据量: ${allData.length} 条`);
            showSuccess(`数据为：${allData}`);
            showSuccess(`成功读取 ${files.length} 个文件，共 ${allData.length} 条数据`);

            // 设置当前文件名（取第一个文件的名称）
            if (files.length > 0) {
                currentFileName = files[0].name.replace(/\.[^/.]+$/, ""); // 移除文件扩展名
            }

            // 确保DOM元素存在后再更新
            setTimeout(() => {
                updateDataSummary();
            }, 100);
        })
        .catch(error => {
            hideLoading();
            console.error('读取文件过程中出错:', error);
            showError(`读取文件失败: ${error.message}。请检查文件格式是否正确，确保是有效的Excel文件。`);
        });
}

//// 开始分析
//function startAnalysis() {
//    if (allData.length === 0) {
//        showError('请先选择包含Excel文件的文件夹');
//        return;
//    }
//
//    // 清理之前的图表
//    cleanupCharts();
//
//    // 获取选中的图表类型
//    const selectedCharts = Array.from(document.querySelectorAll('input[name="chart-type"]:checked'))
//        .map(input => input.value);
//
//    if (selectedCharts.length === 0) {
//        showError('请至少选择一种报表格式');
//        return;
//    }
//
//    // 处理数据
//    const processedData = processAllData(allData);
//
//    // 渲染图表
//    renderCharts(processedData, selectedCharts);
//}

// 处理所有数据 - 修改为合并所有文件数据并按平台统计
function processAllData(data) {
    // 按产品（平台）分组并合并数据
    const products = {};

    data.forEach(item => {
        const productName = item.product;
        if (!products[productName]) {
            products[productName] = {
                product: productName,
                totalComments: 0,
                existComments: 0,
                retentionRate: 0,
                files: new Set(), // 记录数据来源文件
                dataPoints: [] // 保存每个数据点用于趋势分析
            };
        }

        // 累加统计
        products[productName].totalComments += item.totalComments;
        products[productName].existComments += item.existComments;
        products[productName].files.add(item.sourceFile);
        products[productName].dataPoints.push(item);
    });

    // 计算每个产品的平均留存率
    Object.keys(products).forEach(product => {
        const productData = products[product];
        productData.retentionRate = productData.totalComments > 0 ?
            (productData.existComments / productData.totalComments) * 100 : 0;
        productData.fileCount = productData.files.size;
    });

    // 计算整体留存率
    const totalComments = Object.values(products).reduce((sum, product) => sum + product.totalComments, 0);
    const totalExist = Object.values(products).reduce((sum, product) => sum + product.existComments, 0);
    const totalRetention = totalComments > 0 ? (totalExist / totalComments) * 100 : 0;

    // 获取文件夹名称（从第一个文件的名称提取）
    let folderName = '所有文件';
    if (data.length > 0 && data[0].sourceFile) {
        // 尝试从文件路径中提取文件夹名称
        const firstFile = data[0].sourceFile;
        const pathParts = firstFile.split('/');
        if (pathParts.length > 1) {
            folderName = pathParts[pathParts.length - 2]; // 取倒数第二部分作为文件夹名
        } else {
            folderName = firstFile.replace(/\.[^/.]+$/, ""); // 移除扩展名
        }
    }

    return {
        products,
        totalRetention,
        productsList: Object.keys(products),
        folderName: folderName,
        totalFiles: new Set(data.map(item => item.sourceFile)).size,
        totalComments: totalComments,
        totalExist: totalExist
    };
}

// 更新数据摘要表格
function updateDataSummary() {
    const summaryContainer = document.getElementById('data-summary');
    const tableBody = document.getElementById('summary-table-body');

    // 添加元素存在性检查
    if (!summaryContainer || !tableBody) {
        console.error('找不到必要的DOM元素:', {
            summaryContainer: !!summaryContainer,
            tableBody: !!tableBody
        });
        return;
    }

    if (Object.keys(fileStats).length === 0) {
        summaryContainer.style.display = 'none';
        return;
    }

    summaryContainer.style.display = 'block';
    tableBody.innerHTML = '';

    // 遍历每个文件的统计数据
    Object.keys(fileStats).forEach(fileName => {
        const stats = fileStats[fileName];
        const row = document.createElement('tr');

        // 计算文件总计
        let totalComments = 0;
        let totalExist = 0;

        // 定义平台顺序
        const platforms = ['抖音', 'b站', '快手', '小红书'];

        // 文件名称列
        const fileNameCell = document.createElement('td');
        fileNameCell.textContent = fileName;
        fileNameCell.style.fontWeight = 'bold';
        row.appendChild(fileNameCell);

        // 各平台数据列
        platforms.forEach(platform => {
            const platformStats = stats[platform] || { total: 0, exist: 0 };
            const retentionRate = platformStats.total > 0 ?
                ((platformStats.exist / platformStats.total) * 100).toFixed(2) + '%' : '0%';

            // 评论总数单元格
            const totalCell = document.createElement('td');
            totalCell.textContent = platformStats.total;
            row.appendChild(totalCell);

            // 留存数单元格（新增）
            const existCell = document.createElement('td');
            existCell.textContent = platformStats.exist;
            existCell.style.fontWeight = 'bold';
            existCell.style.color = '#2c3e50';
            row.appendChild(existCell);

            // 留存率单元格
            const retentionCell = document.createElement('td');
            retentionCell.textContent = retentionRate;

            // 根据留存率设置颜色
            const rate = parseFloat(retentionRate);
            if (rate >= 80) {
                retentionCell.className = 'high-retention';
            } else if (rate >= 60) {
                retentionCell.className = 'medium-retention';
            } else {
                retentionCell.className = 'low-retention';
            }

            row.appendChild(retentionCell);

            // 累加总计
            totalComments += platformStats.total;
            totalExist += platformStats.exist;
        });

        // 总计列
        // 总评论数
        const totalCommentsCell = document.createElement('td');
        totalCommentsCell.textContent = totalComments;
        totalCommentsCell.style.fontWeight = 'bold';
        row.appendChild(totalCommentsCell);

        // 总留存数（新增）
        const totalExistCell = document.createElement('td');
        totalExistCell.textContent = totalExist;
        totalExistCell.style.fontWeight = 'bold';
        totalExistCell.style.color = '#2c3e50';
        row.appendChild(totalExistCell);

        // 总留存率
        const totalRetentionCell = document.createElement('td');
        const totalRetentionRate = totalComments > 0 ?
            ((totalExist / totalComments) * 100).toFixed(2) + '%' : '0%';
        totalRetentionCell.textContent = totalRetentionRate;
        totalRetentionCell.style.fontWeight = 'bold';

        // 根据总留存率设置颜色
        const totalRate = parseFloat(totalRetentionRate);
        if (totalRate >= 80) {
            totalRetentionCell.className = 'high-retention';
        } else if (totalRate >= 60) {
            totalRetentionCell.className = 'medium-retention';
        } else {
            totalRetentionCell.className = 'low-retention';
        }

        row.appendChild(totalRetentionCell);

        tableBody.appendChild(row);
    });

    console.log('数据摘要表格更新完成，包含留存数统计');
}

// 在processWorkbook函数中确保统计数据的正确计算
function processWorkbook(workbook, fileName) {
    const result = [];
    const fileNameWithoutExt = fileName.replace(/\.[^/.]+$/, ""); // 移除文件扩展名

    console.log(`开始处理文件: ${fileNameWithoutExt}`);

    // 初始化文件统计
    fileStats[fileNameWithoutExt] = {
        抖音: { total: 0, exist: 0 },
        b站: { total: 0, exist: 0 },
        快手: { total: 0, exist: 0 },
        小红书: { total: 0, exist: 0 }
    };

    // 遍历所有工作表
    workbook.SheetNames.forEach(sheetName => {
        console.log(`处理工作表: ${sheetName}`);

        try {
            const worksheet = workbook.Sheets[sheetName];

            // 检查工作表是否存在且有效
            if (!worksheet || !worksheet['!ref']) {
                console.warn(`工作表 ${sheetName} 为空或无效，跳过`);
                return;
            }

            const jsonData = XLSX.utils.sheet_to_json(worksheet);
            console.log(`工作表 ${sheetName} 包含 ${jsonData.length} 行数据`);

            if (jsonData.length === 0) {
                console.warn(`工作表 ${sheetName} 没有数据，跳过`);
                return;
            }

            // 检查列名是否正确
            const firstRow = jsonData[0];
            if (!firstRow) {
                console.warn(`工作表 ${sheetName} 的第一行为空，跳过`);
                return;
            }

            //const expectedColumns = ['账号名字', '评论的视频链接', '是否存在', '评论内容'];
            const expectedColumns = ['账号名字', '评论的视频链接', '是否存在', ''];
            const actualColumns = Object.keys(firstRow);

            console.log(`期望列名: ${expectedColumns.join(', ')}`);
            console.log(`实际列名: ${actualColumns.join(', ')}`);

            // 检查列名是否匹配（允许列名有小的差异）
            const hasRequiredColumns = expectedColumns.every(col =>
                actualColumns.some(actualCol => actualCol.includes(col.replace(' ', '')))
            );

            if (!hasRequiredColumns) {
                console.warn(`工作表 ${sheetName} 的列名不匹配，跳过`);
                return;
            }

            // 统计每个产品的留存数据
            const productStats = {};

            jsonData.forEach((row, index) => {
                try {
                    // 获取正确的列名（处理可能的空格差异）
                    const nameColumn = actualColumns.find(col => col.includes('账号名字') || col.includes('账号名称'));
                    const linkColumn = actualColumns.find(col => col.includes('评论的视频链接'));
                    const existColumn = actualColumns.find(col => col.includes('是否存在'));
                    const contentColumn = actualColumns.find(col => col.includes('评论内容'));

                    const productName = sheetName; // 使用sheet名称作为产品名称

                    // 更精确的判断是否存在
                    let isExist = false;
                    const existValue = row[existColumn];
                    if (existValue === '是' || existValue === 'yes' || existValue === 'true' || existValue === true) {
                        isExist = true;
                    }

                    if (!productStats[productName]) {
                        productStats[productName] = {
                            total: 0,
                            exist: 0,
                            comments: []
                        };
                    }

                    productStats[productName].total++;
                    if (isExist) {
                        productStats[productName].exist++;
                    }

                    // 更新文件统计
                    if (fileStats[fileNameWithoutExt][productName]) {
                        fileStats[fileNameWithoutExt][productName].total++;
                        if (isExist) {
                            fileStats[fileNameWithoutExt][productName].exist++;
                        }
                    }

                    // 保存评论详情
                    productStats[productName].comments.push({
                        user_name: row[nameColumn] || '',
                        link: row[linkColumn] || '',
                        isExist: isExist,
                        content: row[contentColumn] || '',
                        rowIndex: index + 2
                    });
                } catch (rowError) {
                    console.warn(`处理第 ${index + 2} 行数据时出错:`, rowError);
                }
            });

            // 计算每个产品的留存率并生成数据记录
            Object.keys(productStats).forEach(productName => {
                const stats = productStats[productName];
                const retentionRate = stats.total > 0 ? (stats.exist / stats.total) * 100 : 0;

                console.log(`产品 ${productName}: 总数=${stats.total}, 留存数=${stats.exist}, 留存率=${retentionRate.toFixed(2)}%`);

                result.push({
                    product: productName,
                    retentionRate: retentionRate,
                    totalComments: stats.total,
                    existComments: stats.exist, // 留存数
                    comments: stats.comments,
                    sourceFile: fileName,
                    sourceSheet: sheetName,
                    analysisDate: new Date().toISOString().split('T')[0]
                });
            });
        } catch (sheetError) {
            console.error(`处理工作表 ${sheetName} 时出错:`, sheetError);
        }
    });

    console.log(`文件 ${fileNameWithoutExt} 处理完成，生成 ${result.length} 条记录`);
    return result;
}

// 渲染图表 - 增大尺寸和优化显示
function renderCharts(data, chartTypes) {
    const chartsContainer = document.getElementById('charts-container');
    if (!chartsContainer) {
        console.error('找不到图表容器');
        return;
    }

    // 清空容器
    chartsContainer.innerHTML = '';

    // 根据图表数量决定布局
    const chartCount = chartTypes.length;
    let gridColumns = '1fr';

    if (chartCount === 2) {
        gridColumns = 'repeat(2, 1fr)';
    } else if (chartCount >= 3) {
        gridColumns = 'repeat(auto-fit, minmax(800px, 1fr))';
    }

    chartsContainer.style.gridTemplateColumns = gridColumns;

    // 为每种图表类型创建容器
    chartTypes.forEach((chartType, index) => {
        const chartWrapper = document.createElement('div');
        chartWrapper.className = 'chart-wrapper';
        chartWrapper.id = `chart-wrapper-${index}`;

        // 根据图表类型设置不同的高度
        let chartHeight = 550; // 基础高度增加

        // 不同类型的图表可能需要不同的高度
        const heightMap = {
            'histogram': 550,
            'line': 600,      // 曲线图需要更多高度
            'pie': 600,        // 饼图需要更多空间
            'bar': 550,
            'bar-horizontal': 600, // 水平条形图需要更多高度
            'scatter': 550
        };

        chartHeight = heightMap[chartType] || chartHeight;

        chartWrapper.innerHTML = `
            <h3 class="chart-title">${getChartTitle(chartType, data.folderName)}</h3>
            <div id="chart-${index}" class="chart-item" style="height: ${chartHeight}px;"></div>
        `;
        chartsContainer.appendChild(chartWrapper);

        // 使用setTimeout确保DOM已更新
        setTimeout(() => {
            const chartElement = document.getElementById(`chart-${index}`);
            if (!chartElement) {
                console.error(`找不到图表元素 chart-${index}`);
                return;
            }

            const chart = echarts.init(chartElement);

            // 根据图表类型设置不同的option
            let option;
            switch(chartType) {
                case 'histogram':
                    option = getHistogramOption(data);
                    break;
                case 'line':
                    option = getLineChartOption(data);
                    break;
                case 'pie':
                    option = getPieChartOption(data);
                    break;
                case 'bar':
                    option = getBarChartOption(data);
                    break;
                case 'bar-horizontal':
                    option = getHorizontalBarOption(data);
                    break;
                case 'scatter':
                    option = getScatterChartOption(data);
                    break;
            }

            if (option) {
                // 统一增大字体大小
                option = increaseFontSizes(option);
                chart.setOption(option);

                // 添加调整大小监听器
                const resizeHandler = () => {
                    chart.resize();
                };

                // 使用防抖优化性能
                let resizeTimer;
                window.addEventListener('resize', () => {
                    clearTimeout(resizeTimer);
                    resizeTimer = setTimeout(resizeHandler, 200);
                });

                // 保存图表实例以便后续操作
                chartWrapper._chartInstance = chart;
            }
        }, 100 * index);
    });

    // 添加一个回调，在所有图表初始化后统一调整大小
    setTimeout(() => {
        window.dispatchEvent(new Event('resize'));
    }, 500);
}

// 增大图表中所有字体大小的辅助函数
function increaseFontSizes(option) {
    // 递归遍历option对象，增大字体大小
    function increaseFontSizesRecursive(obj) {
        for (let key in obj) {
            if (obj.hasOwnProperty(key)) {
                if (key === 'fontSize' && typeof obj[key] === 'number') {
                    // 增加字体大小
                    obj[key] = Math.round(obj[key] * 1.3);
                } else if (key === 'textStyle' && obj[key] && typeof obj[key].fontSize === 'number') {
                    obj[key].fontSize = Math.round(obj[key].fontSize * 1.3);
                } else if (typeof obj[key] === 'object' && obj[key] !== null) {
                    increaseFontSizesRecursive(obj[key]);
                }
            }
        }
    }

    // 创建深拷贝避免修改原始option
    const newOption = JSON.parse(JSON.stringify(option));
    increaseFontSizesRecursive(newOption);

    return newOption;
}

// 直方图配置 - 显示所有平台留存率分布
function getHistogramOption(data) {
    // 获取所有平台的留存率
    const retentionRates = data.productsList.map(product =>
        data.products[product].retentionRate
    );

    // 分组统计
    const bins = Array.from({length: 10}, (_, i) => i * 10);
    const counts = Array(10).fill(0);

    retentionRates.forEach(rate => {
        const binIndex = Math.min(Math.floor(rate / 10), 9);
        counts[binIndex]++;
    });

    return {
        title: {
            text: '平台留存率分布直方图',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件, ${data.totalComments}条评论)`,
            left: 'center',
            textStyle: {
                fontSize: 20 // 增大标题字体
            },
            subtextStyle: {
                fontSize: 14 // 增大副标题字体
            }
        },
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                const binIndex = params[0].dataIndex;
                const range = `${(binIndex * 10).toFixed(0)}%-${((binIndex + 1) * 10).toFixed(0)}%`;
                const count = params[0].value;
                return `留存率范围: ${range}<br/>平台数量: ${count}`;
            }
        },
        xAxis: {
            type: 'category',
            data: bins.map((bin, i) => `${(i * 10).toFixed(0)}%-${((i + 1) * 10).toFixed(0)}%`),
            name: '留存率范围',
            nameTextStyle: {
                fontSize: 14
            },
            axisLabel: {
                fontSize: 12
            }
        },
        yAxis: {
            type: 'value',
            name: '平台数量',
            nameTextStyle: {
                fontSize: 14
            },
            axisLabel: {
                fontSize: 12
            }
        },
        grid: {
            left: '5%',
            right: '5%',
            bottom: '10%',
            top: '15%', // 增加顶部空间
            containLabel: true
        },
        series: [{
            name: '平台数量',
            type: 'bar',
            data: counts,
            itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    {offset: 0, color: '#83bff6'},
                    {offset: 1, color: '#188df0'}
                ])
            },
            label: {
                show: true,
                position: 'top',
                fontSize: 12 // 增大标签字体
            }
        }]
    };
}

// 饼图配置 - 显示各平台留存率占比
function getPieChartOption(data) {
    const pieData = data.productsList.map(product => {
        const productData = data.products[product];
        return {
            name: product,
            value: productData.retentionRate.toFixed(2),
            totalComments: productData.totalComments,
            existComments: productData.existComments
        };
    });

    // 按留存率排序
    pieData.sort((a, b) => b.value - a.value);

    return {
        title: {
            text: '各平台留存率占比',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件)`,
            left: 'center',
            textStyle: {
                fontSize: 20
            },
            subtextStyle: {
                fontSize: 14
            }
        },
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                return `${params.name}<br/>留存率: ${params.value}%<br/>评论总数: ${params.data.totalComments}<br/>留存数: ${params.data.existComments}`;
            }
        },
        legend: {
            orient: 'vertical',
            left: 'left',
            top: '10%',
            textStyle: {
                fontSize: 12 // 增大图例字体
            }
        },
        series: [
            {
                name: '留存率',
                type: 'pie',
                radius: ['40%', '70%'],
                center: ['50%', '60%'],
                data: pieData,
                emphasis: {
                    itemStyle: {
                        shadowBlur: 10,
                        shadowOffsetX: 0,
                        shadowColor: 'rgba(0, 0, 0, 0.5)'
                    }
                },
                label: {
                    formatter: '{b}: {c}%',
                    fontSize: 12 // 增大标签字体
                }
            }
        ]
    };
}

// 柱状图配置 - 显示各平台留存率对比
function getBarChartOption(data) {
    const barData = data.productsList.map(product => {
        const productData = data.products[product];
        return {
            name: product,
            value: productData.retentionRate.toFixed(2),
            totalComments: productData.totalComments,
            existComments: productData.existComments
        };
    });

    // 按留存率排序
    barData.sort((a, b) => b.value - a.value);

    return {
        title: {
            text: '各平台留存率对比',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件)`,
            left: 'center',
            textStyle: {
                fontSize: 20
            },
            subtextStyle: {
                fontSize: 14
            }
        },
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                const data = params[0].data;
                return `${data.name}<br/>留存率: ${data.value}%<br/>评论总数: ${data.totalComments}<br/>留存数: ${data.existComments}`;
            }
        },
        grid: {
            left: '5%',
            right: '5%',
            bottom: '15%', // 增加底部空间用于标签
            top: '15%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: barData.map(item => item.name),
            axisLabel: {
                rotate: 45,
                fontSize: 12 // 增大X轴标签字体
            }
        },
        yAxis: {
            type: 'value',
            name: '留存率(%)',
            nameTextStyle: {
                fontSize: 14
            },
            min: 0,
            max: 100,
            axisLabel: {
                fontSize: 12
            }
        },
        series: [
            {
                name: '留存率',
                type: 'bar',
                data: barData,
                itemStyle: {
                        color: function(params) {
                        const value = params.data.value;
                        if (value >= 80) return '#27ae60';
                        if (value >= 60) return '#f39c12';
                        return '#e74c3c';
                    }
                },
                label: {
                    show: true,
                    position: 'top',
                    formatter: '{c}%',
                    fontSize: 12 // 增大标签字体
                }
            }
        ]
    };
}

// 水平条形图配置 - 显示各平台留存率排名
function getHorizontalBarOption(data) {
    const barData = data.productsList.map(product => {
        const productData = data.products[product];
        return {
            name: product,
            value: productData.retentionRate.toFixed(2),
            totalComments: productData.totalComments,
            existComments: productData.existComments
        };
    });

    // 按留存率排序
    barData.sort((a, b) => b.value - a.value);

    return {
        title: {
            text: '各平台留存率排名',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件)`,
            left: 'center',
            textStyle: {
                fontSize: 20
            },
            subtextStyle: {
                fontSize: 14
            }
        },
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'shadow'
            },
            formatter: function(params) {
                const data = params[0].data;
                return `${data.name}<br/>留存率: ${data.value}%<br/>评论总数: ${data.totalComments}<br/>留存数: ${data.existComments}`;
            }
        },
        grid: {
            left: '5%',
            right: '5%',
            bottom: '5%',
            top: '15%',
            containLabel: true
        },
        xAxis: {
            type: 'value',
            name: '留存率(%)',
            nameTextStyle: {
                fontSize: 14
            },
            min: 0,
            max: 100,
            axisLabel: {
                fontSize: 12
            }
        },
        yAxis: {
            type: 'category',
            data: barData.map(item => item.name),
            axisLabel: {
                interval: 0,
                fontSize: 12 // 增大Y轴标签字体
            }
        },
        series: [
            {
                name: '留存率',
                type: 'bar',
                data: barData,
                itemStyle: {
                    color: function(params) {
                        const value = params.data.value;
                        if (value >= 80) return '#27ae60';
                        if (value >= 60) return '#f39c12';
                        return '#e74c3c';
                    }
                },
                label: {
                    show: true,
                    position: 'right',
                    formatter: '{c}%',
                    fontSize: 12
                }
            }
        ]
    };
}

// 散点图配置 - 显示评论数量与留存率关系
function getScatterChartOption(data) {
    const scatterData = data.productsList.map(product => {
        const productData = data.products[product];
        return {
            name: product,
            value: [productData.totalComments, productData.retentionRate.toFixed(2)],
            totalComments: productData.totalComments,
            existComments: productData.existComments
        };
    });

    return {
        title: {
            text: '评论数量与留存率关系',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件)`,
            left: 'center'
        },
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                return `${params.name}<br/>评论数量: ${params.data.totalComments}<br/>留存率: ${params.data.value[1]}%<br/>留存数: ${params.data.existComments}`;
            }
        },
        xAxis: {
            type: 'value',
            name: '评论数量',
            scale: true
        },
        yAxis: {
            type: 'value',
            name: '留存率(%)',
            min: 0,
            max: 100
        },
        series: [
            {
                name: '平台',
                type: 'scatter',
                data: scatterData,
                symbolSize: function(data) {
                    // 根据评论数量调整点的大小
                    return Math.min(Math.sqrt(data[0]) / 2, 30);
                },
                itemStyle: {
                    color: function(params) {
                        // 根据留存率设置不同颜色
                        const value = params.data.value[1];
                        if (value >= 80) return '#27ae60';
                        if (value >= 60) return '#f39c12';
                        return '#e74c3c';
                    }
                },
                label: {
                    show: true,
                    formatter: '{b}',
                    position: 'top'
                },
                emphasis: {
                    focus: 'series'
                }
            }
        ]
    };
}

// 曲线图配置 - 显示各平台在不同文件中的留存率趋势
function getLineChartOption(data) {
    // 获取所有文件的名称
    const allFiles = Array.from(new Set(data.productsList.flatMap(product =>
        Array.from(data.products[product].files)
    ))).sort();

    const seriesData = data.productsList.map(product => {
        const productData = data.products[product];
        const dataPoints = {};

        // 初始化所有文件的数据点为null
        allFiles.forEach(file => {
            dataPoints[file] = null;
        });

        // 填充实际数据点
        productData.dataPoints.forEach(point => {
            dataPoints[point.sourceFile] = point.retentionRate.toFixed(2);
        });

        return {
            name: product,
            type: 'line',
            data: allFiles.map(file => dataPoints[file]),
            smooth: true,
            symbol: 'circle',
            symbolSize: 8
        };
    });

    return {
        title: {
            text: '各平台留存率趋势',
            subtext: `数据来源: ${data.folderName} (${data.totalFiles}个文件)`,
            left: 'center'
        },
        tooltip: {
            trigger: 'axis'
        },
        legend: {
            data: data.productsList,
            top: '10%'
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: allFiles.map(file => {
                // 简化文件名显示
                return file.length > 20 ? file.substring(0, 17) + '...' : file;
            }),
            axisLabel: {
                rotate: 45
            }
        },
        yAxis: {
            type: 'value',
            name: '留存率(%)',
            min: 0,
            max: 100
        },
        series: seriesData
    };
}

// 更新图表标题函数，添加文件数量信息
function getChartTitle(chartType, folderName) {
    const chartTitles = {
        'histogram': `平台留存率分布直方图`,
        'line': `各平台留存率趋势曲线图`,
        'pie': `各平台留存率占比饼图`,
        'bar': `各平台留存率对比柱状图`,
        'bar-horizontal': `各平台留存率对比条形图`,
        'scatter': `评论数量与留存率关系散点图`
    };

    return `${chartTitles[chartType]}`;
}

// 显示加载状态
function showLoading(message) {
    let overlay = document.getElementById('loading-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'loading-overlay';
        overlay.className = 'loading-overlay';

        const spinner = document.createElement('div');
        spinner.className = 'loading-spinner';

        const text = document.createElement('p');
        text.id = 'loading-text';
        text.textContent = message || '加载中...';
        text.style.marginTop = '15px';

        overlay.appendChild(spinner);
        overlay.appendChild(text);
        document.body.appendChild(overlay);
    }

    if (message) {
        document.getElementById('loading-text').textContent = message;
    }

    overlay.style.display = 'flex';
}

// 隐藏加载状态
function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

// 清理图表资源
function cleanupCharts() {
    const chartsContainer = document.getElementById('charts-container');
    if (!chartsContainer) return;

    // 清理所有图表实例
    const chartWrappers = chartsContainer.querySelectorAll('.chart-wrapper');
    chartWrappers.forEach(wrapper => {
        if (wrapper._chartInstance) {
            wrapper._chartInstance.dispose();
            delete wrapper._chartInstance;
        }
    });

    // 移除所有 resize 监听器
    window.removeEventListener('resize', window._chartResizeHandler);
    delete window._chartResizeHandler;
}

// 显示成功消息
function showSuccess(message) {
    const successDiv = document.getElementById('success-message');
    if (successDiv) {
        successDiv.textContent = message;
        successDiv.style.display = 'block';

        // 5秒后自动隐藏
        setTimeout(() => {
            successDiv.style.display = 'none';
        }, 5000);
    }
}

// 显示错误消息
function showError(message) {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';

        // 5秒后自动隐藏
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 5000);
    }
}

// 更新统计概览面板
function updateStatsOverview(data) {
    const statsPanel = document.getElementById('stats-overview');
    if (!statsPanel) return;

    if (Object.keys(data.products).length === 0) {
        statsPanel.style.display = 'none';
        return;
    }

    statsPanel.style.display = 'block';

    // 更新统计信息
    document.getElementById('stat-files').textContent = data.totalFiles;
    document.getElementById('stat-total-comments').textContent = data.totalComments;
    document.getElementById('stat-exist-comments').textContent = data.totalExist;
    document.getElementById('stat-avg-retention').textContent = data.totalRetention.toFixed(2) + '%';
    document.getElementById('stat-platforms').textContent = data.productsList.length;

    // 根据平均留存率设置卡片样式
    const avgRetentionCard = document.querySelector('#stat-avg-retention').closest('.stat-card');
    avgRetentionCard.className = 'stat-card'; // 重置样式

    if (data.totalRetention >= 80) {
        avgRetentionCard.classList.add('high');
    } else if (data.totalRetention >= 60) {
        avgRetentionCard.classList.add('medium');
    } else {
        avgRetentionCard.classList.add('low');
    }
}
