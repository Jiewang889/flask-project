// 图表实例变量
let trendChart, durationChart;

// 当前筛选条件
let currentFilters = {
    anchors: [],
    startDate: '',
    endDate: ''
};

// 页面加载时初始化
window.addEventListener('DOMContentLoaded', function() {
    console.log('直播时长数据分析页面加载完成');
    
    // 初始化筛选控件
    initFilterControls();
    
    // 初始化分析数据
    initAnalysisData();
});

// 初始化筛选控件
function initFilterControls() {
    console.log('初始化筛选控件');
    
    // 加载主播列表
    loadAnchorList();
    
    // 设置默认日期范围（近3天）
    setDateRange(3);
    
    // 绑定时间范围按钮事件
    document.getElementById('btnLast3Days')?.addEventListener('click', () => setDateRange(3));
    document.getElementById('btnLast7Days')?.addEventListener('click', () => setDateRange(7));
    
    // 绑定筛选按钮事件
    document.getElementById('btnApplyFilter')?.addEventListener('click', applyFilters);
    document.getElementById('btnResetFilter')?.addEventListener('click', resetFilters);
    
    // 绑定图表类型切换事件
    const chartTypeSelectors = ['trendChartType', 'anchorChartType', 'durationChartType'];
    chartTypeSelectors.forEach(selectorId => {
        const selector = document.getElementById(selectorId);
        if (selector) {
            selector.addEventListener('change', function() {
                // 重新加载数据以更新图表
                refreshAnalysisData();
            });
        }
    });
    
    // 绑定主播选择框的change事件
    const anchorSelect = document.getElementById('anchorSelect');
    if (anchorSelect) {
        anchorSelect.addEventListener('change', function() {
            // 获取选中的主播并更新currentFilters
            const selectedAnchors = Array.from(this.selectedOptions, option => option.value);
            currentFilters.anchors = selectedAnchors;
        });
    }
}

// 设置日期范围
function setDateRange(days) {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days + 1);
    
    const startDateElem = document.getElementById('startDate');
    const endDateElem = document.getElementById('endDate');
    if (startDateElem) startDateElem.valueAsDate = startDate;
    if (endDateElem) endDateElem.valueAsDate = endDate;
}

// 加载主播列表
function loadAnchorList() {
    console.log('加载主播列表');
    
    fetch('/api/live_duration/anchors')
        .then(response => {
            if (!response.ok) {
                throw new Error('网络响应异常');
            }
            return response.json();
        })
        .then(data => {
            console.log('主播列表加载完成:', data);
            
            const anchorSelect = document.getElementById('anchorSelect');
            if (anchorSelect && data.status === 'success' && data.data) {
                // 清空下拉框
                anchorSelect.innerHTML = '';
                
                // 添加主播选项
                data.data.forEach((anchorName, index) => {
                    const option = document.createElement('option');
                    option.value = anchorName;
                    option.textContent = anchorName;
                    // 默认选中第一个主播
                    if (index === 0) {
                        option.selected = true;
                    }
                    anchorSelect.appendChild(option);
                });
                
                // 如果有主播数据，自动应用筛选（选中第一个主播）
                if (data.data.length > 0) {
                    // 触发change事件以更新currentFilters
                    if (anchorSelect.onchange) {
                        anchorSelect.onchange();
                    }
                    // 应用筛选条件以加载图表数据
                    applyFilters();
                }
            }
        })
        .catch(error => {
            console.error('加载主播列表失败:', error);
            
            const anchorSelect = document.getElementById('anchorSelect');
            if (anchorSelect) {
                anchorSelect.innerHTML = '<option value="">加载失败，请刷新页面</option>';
            }
        });
}

// 应用筛选条件
function applyFilters() {
    console.log('应用筛选条件');
    
    // 获取选中的主播
    const anchorSelect = document.getElementById('anchorSelect');
    const selectedAnchors = Array.from(anchorSelect.selectedOptions, option => option.value);
    
    // 获取日期范围
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;
    
    // 更新当前筛选条件
    currentFilters = {
        anchors: selectedAnchors,
        startDate: startDate,
        endDate: endDate
    };
    
    // 构建筛选参数对象
    const filterParams = {
        anchors: selectedAnchors,
        start_date: startDate,
        end_date: endDate
    };
    
    // 刷新数据
    refreshAnalysisData(filterParams);
}

// 重置筛选条件
function resetFilters() {
    console.log('重置筛选条件');
    
    // 重置主播选择
    const anchorSelect = document.getElementById('anchorSelect');
    if (anchorSelect) {
        Array.from(anchorSelect.options).forEach(option => {
            option.selected = false;
        });
    }
    
    // 重置日期范围（近7天）
    setDateRange(7);
    
    // 清空当前筛选条件
    currentFilters = {
        anchors: [],
        startDate: '',
        endDate: ''
    };
    
    // 刷新数据
    refreshAnalysisData();
}

// 初始化数据分析
function initAnalysisData() {
    console.log('初始化分析数据');
    
    // 初始化图表
    try {
        if (!trendChart) {
            const trendChartDom = document.getElementById('trendChart');
            if (trendChartDom) {
                trendChart = echarts.init(trendChartDom);
                console.log('趋势图初始化成功');
            }
        }
        
        if (!durationChart) {
            const durationChartDom = document.getElementById('durationChart');
            if (durationChartDom) {
                durationChart = echarts.init(durationChartDom);
                console.log('时长统计图初始化成功');
            }
        }
    } catch (error) {
        console.error('图表初始化失败:', error);
    }
    
    // 数据将在主播列表加载完成后通过applyFilters()自动加载
    console.log('图表初始化完成，等待筛选条件设置后加载数据');
}

// 刷新分析数据
function refreshAnalysisData(filters = {}) {
    console.log('刷新分析数据，当前筛选条件:', filters || currentFilters);
    
    // 显示加载状态
    showLoading(true);
    
    // 根据筛选条件加载数据
    loadStatistics(filters);
}

// 显示/隐藏加载状态
function showLoading(show) {
    const loadingElements = document.querySelectorAll('.loading');
    loadingElements.forEach(element => {
        element.style.display = show ? 'flex' : 'none';
    });
}

// 加载统计数据
function loadStatistics(filters = {}) {
    console.log('加载统计数据', filters);
    
    // 构建查询参数
    const params = new URLSearchParams();
    
    // 添加主播筛选条件
    if (filters.anchors && filters.anchors.length > 0) {
        params.append('anchors', filters.anchors.join(','));
    } else if (currentFilters.anchors && currentFilters.anchors.length > 0) {
        params.append('anchors', currentFilters.anchors.join(','));
    }
    
    // 添加日期范围筛选条件
    if (filters.start_date) {
        params.append('start_date', filters.start_date);
    } else if (currentFilters.startDate) {
        params.append('start_date', currentFilters.startDate);
    }
    
    if (filters.end_date) {
        params.append('end_date', filters.end_date);
    } else if (currentFilters.endDate) {
        params.append('end_date', currentFilters.endDate);
    }
    
    // 加载基础统计
    fetch(`/api/live_duration/statistics?${params.toString()}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('网络响应异常');
            }
            return response.json();
        })
        .then(data => {
            console.log('统计数据加载完成:', data);
            
            if (data.status === 'success') {
                // 更新统计卡片
                updateStatCards(data.data);
                
                // 更新趋势图（同时显示在榜时长和不在榜时长）
                updateTrendChart(
                    data.data.recent_days,
                    data.data.recent_in_rank_durations || data.data.recent_durations || data.data.recent_counts,
                    data.data.recent_not_in_rank_durations
                );
            } else {
                console.warn('统计数据获取状态:', data.status);
                console.warn('错误信息:', data.message);
                
                // 使用默认数据
                updateStatCards({
                    anchor_count: 0,
                    total_records: 0,
                    today_count: 0
                });
            }
        })
        .catch(error => {
            console.error('加载统计数据失败:', error);
            
            // 显示默认数据
            updateStatCards({
                anchor_count: 0,
                total_records: 0,
                today_count: 0
            });
            
            // 显示空趋势图
            updateTrendChart([], [], []);
        })
        .finally(() => {
            // 直接加载时长统计数据，跳过主播统计
            loadDurationStatistics(filters);
        });
}

// 获取筛选参数
function getFilterParams() {
    const params = new URLSearchParams();
    
    // 添加主播筛选条件
    if (currentFilters.anchors && currentFilters.anchors.length > 0) {
        params.append('anchors', currentFilters.anchors.join(','));
    }
    
    // 添加日期范围筛选条件
    if (currentFilters.startDate) {
        params.append('start_date', currentFilters.startDate);
    }
    if (currentFilters.endDate) {
        params.append('end_date', currentFilters.endDate);
    }
    
    return params;
}

// 加载主播统计数据


// 加载时长统计数据
function loadDurationStatistics(filters = {}) {
    console.log('加载时长统计数据', filters);
    
    // 构建查询参数
    const params = getFilterParams();
    
    // 添加传入的筛选条件（如果有）
    if (filters.anchors) {
        params.set('anchors', filters.anchors.join(','));
    }
    if (filters.start_date) {
        params.set('start_date', filters.start_date);
    }
    if (filters.end_date) {
        params.set('end_date', filters.end_date);
    }
    
    fetch(`/api/live_duration/duration_stats?${params.toString()}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('网络响应异常');
            }
            return response.json();
        })
        .then(data => {
            console.log('时长统计数据加载完成:', data);
            
            if (data.status === 'success') {
                // 更新时长统计图
                updateDurationChart(data.data.stats);
            } else {
                console.warn('时长统计数据获取状态:', data.status);
                console.warn('错误信息:', data.message);
                
                // 显示空图表
                updateDurationChart([]);
            }
        })
        .catch(error => {
            console.error('加载时长统计数据失败:', error);
            
            // 显示空图表
            updateDurationChart([]);
        })
        .finally(() => {
            // 隐藏加载状态
            showLoading(false);
        });
}

// 更新统计卡片
function updateStatCards(data) {
    const anchorCount = document.getElementById('anchorCount');
    const totalRecords = document.getElementById('totalRecords');
    const todayCount = document.getElementById('todayCount');
    const completedRecords = document.getElementById('completedRecords');
    
    if (anchorCount) {
        anchorCount.textContent = data.anchor_count || 0;
    }
    
    if (totalRecords) {
        totalRecords.textContent = data.total_records || 0;
    }
    
    if (todayCount) {
        todayCount.textContent = data.today_count || 0;
    }
    
    if (completedRecords) {
        completedRecords.textContent = data.completed_records || 0;
    }
}

// 更新趋势图
function updateTrendChart(days, inRankDurations, notInRankDurations = []) {
    if (!trendChart) return;
    
    // 获取图表类型选择
    const chartType = document.getElementById('trendChartType')?.value || 'line';
    
    // 准备图表数据
    const inRankData = inRankDurations && inRankDurations.length > 0 ? inRankDurations : [0];
    const hasNotInRankData = notInRankDurations && notInRankDurations.length > 0;
    const notInRankData = hasNotInRankData ? notInRankDurations : [];
    
    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(0, 0, 0, 0.7)',
            borderColor: 'transparent',
            textStyle: {
                color: '#fff'
            },
            axisPointer: {
                type: chartType === 'line' ? 'cross' : 'shadow',
                crossStyle: {
                    color: '#999'
                }
            },
            formatter: function(params) {
                let result = `${params[0].name}<br/>`;
                params.forEach(param => {
                    result += `${param.marker} ${param.seriesName}: ${param.value} 分钟<br/>`;
                });
                return result;
            }
        },
        legend: {
            data: ['在榜时长', '不在榜时长'],
            top: 'bottom'
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '25%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: days.length > 0 ? days : ['暂无数据'],
            axisLabel: {
                rotate: 45,
                fontSize: 12
            },
            axisLine: {
                lineStyle: {
                    color: '#ddd'
                }
            },
            axisTick: {
                alignWithLabel: true
            }
        },
        yAxis: {
            type: 'value',
            minInterval: 1,
            name: '时长(分钟)',
            axisLabel: {
                formatter: '{value} 分钟'
            },
            axisLine: {
                lineStyle: {
                    color: '#ddd'
                }
            },
            splitLine: {
                lineStyle: {
                    color: '#f0f0f0',
                    type: 'dashed'
                }
            }
        },
        series: [
            {
                name: '在榜时长',
                data: inRankData,
                type: chartType,
                smooth: chartType === 'line',
                symbol: chartType === 'line' ? 'circle' : undefined,
                symbolSize: chartType === 'line' ? 8 : undefined,
                lineStyle: chartType === 'line' ? {
                    color: '#75be16',
                    width: 3
                } : undefined,
                itemStyle: {
                    color: '#75be16',
                    borderColor: chartType === 'line' ? '#fff' : undefined,
                    borderWidth: chartType === 'line' ? 2 : undefined
                },
                areaStyle: chartType === 'line' ? {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        {
                            offset: 0,
                            color: 'rgba(117, 190, 22, 0.3)'
                        },
                        {
                            offset: 1,
                            color: 'rgba(117, 190, 22, 0.05)'
                        }
                    ])
                } : undefined,
                barWidth: chartType === 'bar' ? '30%' : undefined,
                barGap: chartType === 'bar' ? '20%' : undefined
            }
        ]
    };
    
    // 如果有不在榜时长数据，则添加到图表中
    if (hasNotInRankData) {
        option.series.push({
            name: '不在榜时长',
            data: notInRankData,
            type: chartType,
            smooth: chartType === 'line',
            symbol: chartType === 'line' ? 'circle' : undefined,
            symbolSize: chartType === 'line' ? 8 : undefined,
            lineStyle: chartType === 'line' ? {
                color: '#ff6b6b',
                width: 3
            } : undefined,
            itemStyle: {
                color: '#ff6b6b',
                borderColor: chartType === 'line' ? '#fff' : undefined,
                borderWidth: chartType === 'line' ? 2 : undefined
            },
            areaStyle: chartType === 'line' ? {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    {
                        offset: 0,
                        color: 'rgba(255, 107, 107, 0.3)'
                    },
                    {
                        offset: 1,
                        color: 'rgba(255, 107, 107, 0.05)'
                    }
                ])
            } : undefined,
            barWidth: chartType === 'bar' ? '30%' : undefined
        });
    }
    
    trendChart.setOption(option);
}

// 窗口大小改变时重新调整图表大小
// 更新时长统计图 - 修改为饼图显示在榜和不在榜时长比例
function updateDurationChart(statsData) {
    if (!durationChart) return;
    
    // 颜色配置
    const colors = {
        in_rank: '#75be16', // 绿色表示在榜时长
        not_in_rank: '#ff6b6b' // 红色表示不在榜时长
    };
    
    // 计算总在榜时长和总不在榜时长
    let totalInRank = 0;
    let totalNotInRank = 0;
    let allRecords = [];
    
    if (statsData && statsData.length > 0) {
        statsData.forEach(item => {
            totalInRank += item.in_rank_duration || 0;
            totalNotInRank += item.not_in_rank_duration || 0;
            // 收集所有记录信息，用于显示开始和结束时间
            allRecords.push(item);
        });
    }
    
    // 准备饼图数据
    const pieData = [
        {
            name: '在榜时长',
            value: totalInRank,
            itemStyle: { color: colors.in_rank }
        },
        {
            name: '不在榜时长',
            value: totalNotInRank,
            itemStyle: { color: colors.not_in_rank }
        }
    ];
    
    // 计算百分比
    const totalDuration = totalInRank + totalNotInRank;
    const inRankPercent = totalDuration > 0 ? (totalInRank / totalDuration * 100).toFixed(2) : 0;
    const notInRankPercent = totalDuration > 0 ? (totalNotInRank / totalDuration * 100).toFixed(2) : 0;
    
    // 生成详细记录信息
    let recordsHtml = '';
    if (allRecords.length > 0) {
        recordsHtml = '<div style="max-height: 200px; overflow-y: auto; margin-top: 10px;">';
        recordsHtml += '<p style="font-weight: bold; margin-bottom: 5px;">详细记录:</p>';
        
        allRecords.forEach((record, index) => {
            const startTime = record.start_time || '未知';
            const endTime = record.end_time || '未知';
            const date = record.date || '未知日期';
            
            recordsHtml += `<p style="margin: 2px 0; font-size: 12px;">记录 ${index + 1}: ${date} | 开始: ${startTime} | 结束: ${endTime}</p>`;
        });
        
        recordsHtml += '</div>';
    }
    
    const option = {
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                // 基础饼图提示信息
                let result = `${params.name}: ${params.value} 分钟 (${params.percent}%)<br/>`;
                result += `总计时长: ${totalDuration} 分钟<br/>`;
                
                // 添加详细记录信息
                result += recordsHtml;
                
                return result;
            }
        },
        legend: {
            orient: 'vertical',
            left: 'left',
            top: 'center',
            formatter: function(name) {
                if (name === '在榜时长') {
                    return `${name} (${inRankPercent}%)`;
                } else if (name === '不在榜时长') {
                    return `${name} (${notInRankPercent}%)`;
                }
                return name;
            }
        },
        series: [
            {
                name: '时长统计',
                type: 'pie',
                radius: ['40%', '70%'],
                center: ['60%', '50%'],
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: false,
                    position: 'center'
                },
                emphasis: {
                    label: {
                        show: true,
                        fontSize: '18',
                        fontWeight: 'bold'
                    },
                    itemStyle: {
                        shadowBlur: 10,
                        shadowOffsetX: 0,
                        shadowColor: 'rgba(0, 0, 0, 0.5)'
                    }
                },
                labelLine: {
                    show: false
                },
                data: pieData
            }
        ]
    };
    
    durationChart.setOption(option);

}

window.addEventListener('resize', function() {
    if (trendChart) trendChart.resize();
    if (durationChart) durationChart.resize();
});

// 错误处理函数
function handleError(error, message = '操作失败') {
    console.error(message, error);
    
    // 可以添加错误提示逻辑
    // 例如：alert(message);
}