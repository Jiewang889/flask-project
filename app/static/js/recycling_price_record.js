// 回收价格记录页面JavaScript
class RecyclingPriceRecord {
    constructor() {
        this.currentPage = 1;
        this.pageSize = 10;
        this.totalRecords = 0;
        this.currentFilters = {};

        this.init();
    }

    init() {
        this.bindEvents();
        this.setDefaultDates();
        this.restoreFilters();
        // 页面加载时自动查询所有记录
        this.loadData();
    }

    bindEvents() {
        // 筛选表单提交
        $('#filter-form').on('submit', (e) => {
            e.preventDefault();
            this.currentPage = 1;
            this.getFilters();
            this.loadData();
        });

        // 重置按钮
        $('#reset-btn').on('click', () => {
            this.resetFilters();
        });

        // 导出按钮
        $('#export-btn').on('click', () => {
            this.exportData();
        });

        // 分页点击事件
        $(document).on('click', '.page-link', (e) => {
            e.preventDefault();
            const page = $(e.target).data('page');
            if (page) {
                this.currentPage = page;
                this.getFilters(); // 获取当前筛选条件
                this.loadData();
            }
        });

        // 详情查看事件
        $(document).on('click', '.view-detail', (e) => {
            const recordId = $(e.target).closest('.view-detail').data('id');
            this.viewDetail(recordId);
        });

        // 时间选择器变化时自动保存筛选条件
        $('#start-date, #start-time, #end-date, #end-time, #get-data-status, #update-data-status').on('change', () => {
            this.getFilters();
        });
    }

    getFilters() {
        const startDate = $('#start-date').val();
        const startTime = $('#start-time').val();
        const endDate = $('#end-date').val();
        const endTime = $('#end-time').val();

        // 合并日期和时间
        const startDateTime = startDate && startTime ? `${startDate} ${startTime}` : '';
        const endDateTime = endDate && endTime ? `${endDate} ${endTime}` : '';

        this.currentFilters = {
            start_date: startDateTime,
            end_date: endDateTime,
            get_data_status: $('#get-data-status').val(),
            update_data_status: $('#update-data-status').val()
        };

        // 保存筛选条件到本地存储
        localStorage.setItem('recyclingFilters', JSON.stringify({
            startDate: startDate,
            startTime: startTime,
            endDate: endDate,
            endTime: endTime,
            getDataStatus: $('#get-data-status').val(),
            updateDataStatus: $('#update-data-status').val()
        }));

        this.updateFilterInfo();
    }

    restoreFilters() {
        const savedFilters = localStorage.getItem('recyclingFilters');
        if (savedFilters) {
            try {
                const filters = JSON.parse(savedFilters);

                $('#start-date').val(filters.startDate || '');
                $('#start-time').val(filters.startTime || '00:00');
                $('#end-date').val(filters.endDate || '');
                $('#end-time').val(filters.endTime || '23:59');
                $('#get-data-status').val(filters.getDataStatus || '');
                $('#update-data-status').val(filters.updateDataStatus || '');

                this.getFilters();
            } catch (e) {
                console.error('恢复筛选条件失败:', e);
                localStorage.removeItem('recyclingFilters');
            }
        }
    }

    updateFilterInfo() {
        let info = '';
        if (this.currentFilters.start_date) {
            const startDate = this.currentFilters.start_date.split(' ')[0];
            const endDate = this.currentFilters.end_date.split(' ')[0];
            info += `时间: ${startDate} 至 ${endDate} `;
        }
        if (this.currentFilters.get_data_status) {
            info += `获取状态: ${this.currentFilters.get_data_status === '1' ? '成功' : '失败'} `;
        }
        if (this.currentFilters.update_data_status) {
            const statusMap = {'1': '成功', '0': '失败', '2': '不做修改'};
            info += `更新状态: ${statusMap[this.currentFilters.update_data_status] || '全部'} `;
        }

        $('#filter-info').text(info || '显示全部数据');
    }

    resetFilters() {
        $('#filter-form')[0].reset();
        // 设置默认时间值
        $('#start-time').val('00:00');
        $('#end-time').val('23:59');
        this.setDefaultDates();

        // 清除本地存储的筛选条件
        localStorage.removeItem('recyclingFilters');

        this.currentFilters = {};
        this.currentPage = 1;
        this.updateFilterInfo();
        this.loadData();
    }

    setDefaultDates() {
        const today = new Date();
        const oneWeekAgo = new Date(today);
        oneWeekAgo.setDate(today.getDate() - 7);

        // 如果开始日期为空，设置默认值（最近7天）
        if (!$('#start-date').val()) {
            $('#start-date').val(oneWeekAgo.toISOString().split('T')[0]);
        }

        // 如果结束日期为空，设置默认值
        if (!$('#end-date').val()) {
            $('#end-date').val(today.toISOString().split('T')[0]);
        }
    }

     // 在 loadData 方法中，修改API请求路径
    async loadData() {
        this.showLoading(true);

        try {
            this.getFilters();

            const params = new URLSearchParams({
                ...this.currentFilters,
                page: this.currentPage,
                size: this.pageSize
            });

            console.log('请求参数:', params.toString());

            // 使用绝对路径，确保路径正确
            const apiUrl = `/recycling/api/price_record/data?${params}`;
            console.log('请求URL:', apiUrl);

            const response = await fetch(apiUrl);

            if (!response.ok) {
                throw new Error(`HTTP错误! 状态: ${response.status}`);
            }

            const result = await response.json();
            console.log('API响应:', result);

            if (result.status === 'success') {
                this.updateStatistics(result.statistics, result.pagination);
                this.renderTable(result.data);
                this.totalRecords = result.pagination.total;
                this.updatePagination(result.pagination);
            } else {
                this.showError('加载数据失败: ' + result.message);
            }
        } catch (error) {
            console.error('加载数据失败:', error);
            this.showError('加载数据失败: ' + error.message);

            // 添加更详细的错误信息
            if (error.message.includes('404')) {
                this.showError('API接口不存在，请检查后端路由配置');
            }
        } finally {
            this.showLoading(false);
        }
    }

    updateStatistics(statistics, pagination) {
        $('#total-count').text(statistics.total_count.toLocaleString());
        $('#today-count').text(statistics.today_count.toLocaleString());
        $('#get-success-count').text(statistics.get_success_count.toLocaleString());
        $('#update-success-count').text(statistics.update_success_count.toLocaleString());

        // 更新分页信息
        const start = (pagination.page - 1) * pagination.size + 1;
        const end = Math.min(pagination.page * pagination.size, pagination.total);
        $('#pagination-info').text(`第 ${pagination.page} 页，共 ${pagination.total.toLocaleString()} 条记录，显示 ${start}-${end} 条`);
    }

    renderTable(data) {
        const tbody = $('#data-body');
        tbody.empty();

        if (!data || data.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="8" class="text-center py-5 empty-state">
                        <i class="bi bi-inbox"></i>
                        <p class="mt-2">暂无数据</p>
                        <small class="text-muted">请尝试调整筛选条件</small>
                    </td>
                </tr>
            `);
            return;
        }

        data.forEach(record => {
            const row = this.createTableRow(record);
            tbody.append(row);
        });
    }

    createTableRow(record) {
        const getStatusClass = this.getStatusClass(record.get_data_fromzhunxing_status, 'get');
        const updateStatusClass = this.getStatusClass(record.update_data_status, 'update');

        const getStatusText = this.getStatusText(record.get_data_fromzhunxing_status, 'get');
        const updateStatusText = this.getStatusText(record.update_data_status, 'update');

        return `
            <tr>
                <td><strong>#${record.id || '-'}</strong></td>
                <td>
                    <span class="status-badge ${getStatusClass}">${getStatusText}</span>
                </td>
                <td>${this.formatDateTime(record.get_data_fromzhunxing_time)}</td>
                <td>
                    <span class="status-badge ${updateStatusClass}">${updateStatusText}</span>
                </td>
                <td>${this.formatDateTime(record.update_data_time)}</td>
                <td title="${record.get_data_fromzhunxing_data || ''}">
                    ${this.truncateText(record.get_data_fromzhunxing_data || '-', 30)}
                </td>
                <td title="${record.update_data || ''}">
                    ${this.truncateText(record.update_data || '-', 30)}
                </td>
                <td title="${record.fail_reason || ''}">
                    ${this.truncateText(record.fail_reason || '-', 30)}
                </td>
                <td>
                    <button class="btn btn-sm btn-outline-primary btn-action view-detail"
                            data-id="${record.id}"
                            title="查看详情">
                        <i class="bi bi-eye"></i>
                    </button>
                </td>
            </tr>
        `;
    }

    getStatusClass(status, type) {
        if (type === 'get') {
            return status === 1 ? 'status-success' : 'status-danger';
        } else {
            switch (status) {
                case 1: return 'status-success';
                case 0: return 'status-danger';
                case 2: return 'status-warning';
                default: return 'status-info';
            }
        }
    }

    getStatusText(status, type) {
        if (type === 'get') {
            return status === 1 ? '成功' : '失败';
        } else {
            switch (status) {
                case 1: return '成功';
                case 0: return '失败';
                case 2: return '不做修改';
                default: return '未知';
            }
        }
    }

    formatDateTime(dateTime) {
        if (!dateTime) return '-';
        try {
            let date;

            // 处理不同的日期格式
            if (typeof dateTime === 'string') {
                // 如果是ISO格式字符串
                if (dateTime.includes('T')) {
                    date = new Date(dateTime);
                } else {
                    // 处理数据库返回的格式 "2025-12-16 04:30:24"
                    date = new Date(dateTime.replace(' ', 'T') + 'Z');
                }
            } else {
                date = new Date(dateTime);
            }

            if (isNaN(date.getTime())) {
                console.warn('无效的日期时间:', dateTime);
                return dateTime;
            }

            // 使用UTC时间显示，与数据库保持一致
            const year = date.getUTCFullYear();
            const month = String(date.getUTCMonth() + 1).padStart(2, '0');
            const day = String(date.getUTCDate()).padStart(2, '0');
            const hours = String(date.getUTCHours()).padStart(2, '0');
            const minutes = String(date.getUTCMinutes()).padStart(2, '0');
            const seconds = String(date.getUTCSeconds()).padStart(2, '0');

            return `${year}/${month}/${day} ${hours}:${minutes}:${seconds}`;
        } catch (e) {
            console.error('日期格式化错误:', e, '原始值:', dateTime);
            return dateTime;
        }
    }

    truncateText(text, maxLength) {
        if (!text || text === '-') return '-';
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }

    updatePagination(pagination) {
        const totalPages = pagination.pages || Math.ceil(this.totalRecords / this.pageSize);
        const paginationEl = $('#pagination');
        paginationEl.empty();

        if (totalPages <= 1) return;

        // 上一页
        const prevDisabled = this.currentPage <= 1 ? 'disabled' : '';
        paginationEl.append(`
            <li class="page-item ${prevDisabled}">
                <a class="page-link" href="#" data-page="${this.currentPage - 1}" aria-label="上一页">
                    <span aria-hidden="true">&laquo;</span>
                </a>
            </li>
        `);

        // 页码
        const startPage = Math.max(1, this.currentPage - 2);
        const endPage = Math.min(totalPages, startPage + 4);

        for (let i = startPage; i <= endPage; i++) {
            const active = i === this.currentPage ? 'active' : '';
            paginationEl.append(`
                <li class="page-item ${active}">
                    <a class="page-link" href="#" data-page="${i}">${i}</a>
                </li>
            `);
        }

        // 下一页
        const nextDisabled = this.currentPage >= totalPages ? 'disabled' : '';
        paginationEl.append(`
            <li class="page-item ${nextDisabled}">
                <a class="page-link" href="#" data-page="${this.currentPage + 1}" aria-label="下一页">
                    <span aria-hidden="true">&raquo;</span>
                </a>
            </li>
        `);
    }

    showLoading(show) {
        if (show) {
            $('#loading-spinner').show();
            $('#data-body').html(`
                <tr>
                    <td colspan="8" class="text-center py-5 loading-state">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">加载中...</span>
                        </div>
                        <span class="ms-2">正在加载数据...</span>
                    </td>
                </tr>
            `);
        } else {
            $('#loading-spinner').hide();
        }
    }

    async viewDetail(recordId) {
        try {
            $('#detail-content').text('正在加载详细数据...');

            const apiUrl = `/recycling/api/price_record/detail/${recordId}`;
            const response = await fetch(apiUrl);

            if (!response.ok) {
                throw new Error(`HTTP错误! 状态: ${response.status}`);
            }

            const result = await response.json();

            if (result.status === 'success') {
                $('#detail-content').text(JSON.stringify(result.data, null, 2));
            } else {
                $('#detail-content').text('获取详情失败: ' + result.message);
            }
        } catch (error) {
            console.error('获取详情失败:', error);
            $('#detail-content').text('获取详情失败: ' + error.message);
        }
    }

    async exportData() {
        try {
            this.getFilters();
            const params = new URLSearchParams(this.currentFilters);

            const apiUrl = `/recycling/api/price_record/export?${params}`;

            this.showLoading(true);

            const response = await fetch(`/recycling/api/price_record/export?${params}`);

            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.style.display = 'none';
                a.href = url;

                // 生成文件名
                const timestamp = new Date().toISOString().split('T')[0];
                a.download = `recycling_price_export_${timestamp}.xlsx`;

                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);

                this.showSuccess('导出成功！文件已开始下载。');
            } else {
                const error = await response.json();
                this.showError('导出失败: ' + error.message);
            }
        } catch (error) {
            console.error('导出失败:', error);
            this.showError('导出失败: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    showError(message) {
        this.showToast(message, 'danger');
    }

    showSuccess(message) {
        this.showToast(message, 'success');
    }

    showToast(message, type = 'info') {
        const toastId = 'toast-' + Date.now();
        const bgClass = type === 'success' ? 'bg-success' : type === 'danger' ? 'bg-danger' : 'bg-info';

        const toastHtml = `
            <div id="${toastId}" class="toast align-items-center text-white ${bgClass} border-0" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="d-flex">
                    <div class="toast-body">${message}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            </div>
        `;

        $('.toast-container').remove();
        $('body').append(`<div class="toast-container position-fixed top-0 end-0 p-3">${toastHtml}</div>`);

        const toastElement = document.getElementById(toastId);
        const toast = new bootstrap.Toast(toastElement, { delay: 3000 });
        toast.show();

        // 3秒后自动移除Toast
        setTimeout(() => {
            $(`#${toastId}`).closest('.toast-container').remove();
        }, 3000);
    }
}

// 页面加载完成后初始化
$(document).ready(function() {
    // 创建全局实例
    window.recyclingApp = new RecyclingPriceRecord();

    // 添加键盘快捷键支持
    $(document).on('keydown', function(e) {
        // Ctrl + Enter 执行查询
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            $('#filter-form').submit();
        }

        // Esc 键重置筛选条件
        if (e.key === 'Escape') {
            e.preventDefault();
            window.recyclingApp.resetFilters();
        }
    });

    // 添加响应式表格处理
    $(window).on('resize', function() {
        if ($(window).width() < 768) {
            $('.table-responsive').addClass('small-table');
        } else {
            $('.table-responsive').removeClass('small-table');
        }
    }).trigger('resize');
});

// 添加CSS类用于小屏幕表格
$(document).ready(function() {
    $('<style>')
        .text(`
            @media (max-width: 767.98px) {
                .small-table .table {
                    font-size: 0.75rem;
                }
                .small-table .btn-action {
                    padding: 0.125rem 0.25rem;
                    font-size: 0.7rem;
                }
                .small-table .status-badge {
                    font-size: 0.7rem;
                    padding: 0.125rem 0.25rem;
                }
            }
        `)
        .appendTo('head');
});

// 自动刷新功能（可选）
function startAutoRefresh(interval = 300000) { // 默认5分钟刷新一次
    if (window.autoRefreshInterval) {
        clearInterval(window.autoRefreshInterval);
    }

    window.autoRefreshInterval = setInterval(() => {
        if (window.recyclingApp) {
            console.log('自动刷新数据...');
            window.recyclingApp.loadData();
        }
    }, interval);
}

// 停止自动刷新
function stopAutoRefresh() {
    if (window.autoRefreshInterval) {
        clearInterval(window.autoRefreshInterval);
        window.autoRefreshInterval = null;
    }
}

// 导出函数供全局使用
window.startAutoRefresh = startAutoRefresh;
window.stopAutoRefresh = stopAutoRefresh;
