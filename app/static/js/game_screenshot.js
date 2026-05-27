// 存储当前选中的筛选条件
let selectedFilters = {
    gameCodes: [],
    failReasons: [],
    machineIds: []
};

// 页面加载时获取筛选选项
document.addEventListener('DOMContentLoaded', function() {
    loadFilterOptions();
    // 设置默认日期（最近30天）
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(endDate.getDate() - 30);

    document.getElementById('endDate').value = endDate.toISOString().split('T')[0];
    document.getElementById('startDate').value = startDate.toISOString().split('T')[0];

    // 默认加载数据
    loadData();
});

// 加载筛选选项
function loadFilterOptions() {
    fetch('/games_order/api/filter-options')
        .then(response => response.json())
        .then(data => {
            // 填充游戏类型选项
            const gameSelect = document.getElementById('gameCodes');
            data.game_codes.forEach(game => {
                const option = document.createElement('option');
                if (game == '13'){
                    game = '王者荣耀';
                }else if (game == '172'){
                    game = '三角洲行动';
                }else if (game == '69'){
                    game = '暗区突围';
                }
                option.value = game;
                option.textContent = game;
                gameSelect.appendChild(option);
            });

            // 填充失败原因选项
            const failSelect = document.getElementById('failReasons');
            data.fail_reasons.forEach(reason => {
                const option = document.createElement('option');
                option.value = reason;
                option.textContent = reason;
                failSelect.appendChild(option);
            });

            // 填充机器ID选项
            const machineSelect = document.getElementById('machineIds');
            data.machine_ids.forEach(machine => {
                const option = document.createElement('option');
                option.value = machine;
                option.textContent = machine;
                machineSelect.appendChild(option);
            });

            // 添加下拉框变化事件
            gameSelect.addEventListener('change', function() {
                if (this.value && !selectedFilters.gameCodes.includes(this.value)) {
                    selectedFilters.gameCodes.push(this.value);
                    updateFilterTags('gameCodes', this.value);
                    this.value = '';
                }
            });

            failSelect.addEventListener('change', function() {
                if (this.value && !selectedFilters.failReasons.includes(this.value)) {
                    selectedFilters.failReasons.push(this.value);
                    updateFilterTags('failReasons', this.value);
                    this.value = '';
                }
            });

            machineSelect.addEventListener('change', function() {
                if (this.value && !selectedFilters.machineIds.includes(this.value)) {
                    selectedFilters.machineIds.push(this.value);
                    updateFilterTags('machineIds', this.value);
                    this.value = '';
                }
            });
        });
}

// 更新筛选标签显示
function updateFilterTags(filterType, value) {
    const tagsContainer = document.getElementById(`${filterType}Tags`);
    const tag = document.createElement('span');
    tag.className = 'filter-tag';
    tag.innerHTML = `${value} <span class="remove" onclick="removeFilter('${filterType}', '${value}')">×</span>`;
    tagsContainer.appendChild(tag);
}

// 移除筛选条件
function removeFilter(filterType, value) {
    selectedFilters[filterType] = selectedFilters[filterType].filter(item => item !== value);
    document.getElementById(`${filterType}Tags`).innerHTML = '';
    selectedFilters[filterType].forEach(item => {
        updateFilterTags(filterType, item);
    });
}

// 加载数据
function loadData() {
    document.getElementById('loading').style.display = 'block';
    document.getElementById('dashboard').innerHTML = '';

    // 获取筛选条件
    const filters = {
        start_date: document.getElementById('startDate').value,
        end_date: document.getElementById('endDate').value,
        game_codes: selectedFilters.gameCodes,
        fail_reasons: selectedFilters.failReasons,
        machine_ids: selectedFilters.machineIds
    };

    // 发送请求
    fetch('/games_order/api/report', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(filters)
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('loading').style.display = 'none';
        displayDashboard(data);
    })
    .catch(error => {
        document.getElementById('loading').style.display = 'none';
        console.error('Error:', error);
        alert('加载数据失败，请稍后重试');
    });
}

// 重置筛选条件
function resetFilters() {
    document.getElementById('startDate').value = '';
    document.getElementById('endDate').value = '';

    // 重置选择的筛选条件
    selectedFilters = {
        gameCodes: [],
        failReasons: [],
        machineIds: []
    };

    // 清空标签显示
    document.getElementById('gameCodesTags').innerHTML = '';
    document.getElementById('failReasonsTags').innerHTML = '';
    document.getElementById('machineIdsTags').innerHTML = '';

    // 重置下拉框选择
    document.getElementById('gameCodes').value = '';
    document.getElementById('failReasons').value = '';
    document.getElementById('machineIds').value = '';

    // 设置默认日期
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(endDate.getDate() - 30);

    document.getElementById('endDate').value = endDate.toISOString().split('T')[0];
    document.getElementById('startDate').value = startDate.toISOString().split('T')[0];
}

// 导出图表
function exportChart() {
    // 获取当前筛选条件
    const filters = {
        start_date: document.getElementById('startDate').value,
        end_date: document.getElementById('endDate').value,
        game_codes: selectedFilters.gameCodes,
        fail_reasons: selectedFilters.failReasons,
        machine_ids: selectedFilters.machineIds
    };

    // 构建查询参数
    const params = new URLSearchParams();
    if (filters.start_date) params.append('start_date', filters.start_date);
    if (filters.end_date) params.append('end_date', filters.end_date);
    filters.game_codes.forEach(code => params.append('game_codes', code));
    filters.fail_reasons.forEach(reason => params.append('fail_reasons', reason));
    filters.machine_ids.forEach(machine => params.append('machine_ids', machine));

    window.open(`/games_order/api/export-chart?${params.toString()}`, '_blank');
}

// 显示报表
function displayDashboard(data) {
    const dashboard = document.getElementById('dashboard');

    // 显示统计信息
    let statsHtml = '<div class="stats">';
    for (const [key, value] of Object.entries(data.report)) {
        statsHtml += `
            <div class="stat-card">
                <h3>${key}</h3>
                <p>${value}</p>
            </div>
        `;
    }
    statsHtml += '</div>';
    dashboard.innerHTML += statsHtml;

    // 显示图表
    dashboard.innerHTML += `<div class="chart-container"><img src="data:image/png;base64,${data.chart_image}" alt="数据图表" style="max-width: 100%;"></div>`;

    // 显示游戏统计表格
    let gameStatsHtml = `
        <div class="section">
            <h2 class="section-title">各游戏详细统计</h2>
            <table>
                <tr>
                    <th>游戏类型</th>
                    <th>订单数量</th>
                    <th>机器数量</th>
                    <th>成功率(%)</th>
                </tr>
    `;

    for (const [game, stats] of Object.entries(data.game_stats)) {
        gameStatsHtml += `
            <tr>
                <td>${game}</td>
                <td>${stats.订单数量}</td>
                <td>${stats.机器数量}</td>
                <td>${stats['成功率(%)']}</td>
            </tr>
        `;
    }

    gameStatsHtml += '</table></div>';
    dashboard.innerHTML += gameStatsHtml;

    // 显示失败原因统计（如果有失败数据）
    if (Object.keys(data.fail_stats).length > 0) {
        let failStatsHtml = `
            <div class="section">
                <h2 class="section-title">执行结果统计</h2>
                <table>
                    <tr>
                        <th>执行结果</th>
                        <th>数量</th>
                        <th>占比</th>
                    </tr>
        `;

        const totalFails = Object.values(data.fail_stats).reduce((a, b) => a + b, 0);

        for (const [reason, count] of Object.entries(data.fail_stats)) {
            const percentage = (count / totalFails * 100).toFixed(2);
            failStatsHtml += `
                <tr>
                    <td>${reason}</td>
                    <td>${count}</td>
                    <td>${percentage}%</td>
                </tr>
            `;
        }

        failStatsHtml += '</table></div>';
        dashboard.innerHTML += failStatsHtml;
    }
}
