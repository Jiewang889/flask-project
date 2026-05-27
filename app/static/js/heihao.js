class BlackUserManager {
    constructor() {
        this.currentPage = 1;
        this.pageSize = 10;
        this.searchType = '';
        this.searchHeihao = '';
        this.selectedIds = new Set();
        this.types = []; // 存储类型列表

        this.init();
    }

    async init() {
        await this.loadTypes(); // 先加载类型列表
        this.bindEvents();
        this.loadData();
    }

    async loadTypes() {
        try {
            const response = await fetch('/api/blackuser/types');
            const result = await response.json();

            if (result.success) {
                this.types = result.data;
                this.renderTypeOptions();
            } else {
                throw new Error(result.message || '获取类型列表失败');
            }
        } catch (error) {
            console.error('加载类型列表失败:', error);
            // 如果API调用失败，使用默认类型
            this.types = ["恶意刷单", "欺诈行为", "违规操作", "账号异常", "虚假信息", "其他违规"];
            this.renderTypeOptions();
        }
    }

    renderTypeOptions() {
        // 渲染搜索下拉框的类型选项
        const searchTypeSelect = document.getElementById('searchType');
        searchTypeSelect.innerHTML = '<option value="">全部类型</option>' +
            this.types.map(type => `<option value="${type}">${type}</option>`).join('');

        // 渲染添加表单的类型选项
        const addTypeSelect = document.getElementById('type');
        addTypeSelect.innerHTML = '<option value="">请选择类型</option>' +
            this.types.map(type => `<option value="${type}">${type}</option>`).join('');
    }

    bindEvents() {
        // 搜索按钮
        document.getElementById('searchBtn').addEventListener('click', () => {
            this.currentPage = 1;
            this.getSearchParams();
            this.loadData();
        });

        // 重置按钮
        document.getElementById('resetBtn').addEventListener('click', () => {
            this.resetSearch();
        });

        // 添加按钮
        document.getElementById('addBtn').addEventListener('click', () => {
            this.showModal();
        });

        // 保存按钮
        document.getElementById('saveBtn').addEventListener('click', () => {
            this.saveBlackuser();
        });

        // 批量删除按钮
        document.getElementById('batchDeleteBtn').addEventListener('click', () => {
            this.batchDelete();
        });

        // 全选复选框
        document.getElementById('selectAll').addEventListener('change', (e) => {
            this.toggleSelectAll(e.target.checked);
        });

        // 每页显示数量变化
        document.getElementById('pageSize').addEventListener('change', (e) => {
            this.pageSize = parseInt(e.target.value);
            this.currentPage = 1;
            this.loadData();
        });

        // 回车键搜索
        document.getElementById('searchHeihao').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.searchBtn.click();
        });
    }

    getSearchParams() {
        this.searchType = document.getElementById('searchType').value;
        this.searchHeihao = document.getElementById('searchHeihao').value.trim();
    }

    resetSearch() {
        document.getElementById('searchType').value = '';
        document.getElementById('searchHeihao').value = '';
        document.getElementById('pageSize').value = '10';

        this.currentPage = 1;
        this.pageSize = 10;
        this.searchType = '';
        this.searchHeihao = '';

        this.loadData();
    }

    async loadData() {
        try {
            this.showLoading();

            const params = new URLSearchParams({
                page: this.currentPage,
                page_size: this.pageSize,
                search_type: this.searchType,
                search_heihao: this.searchHeihao
            });

            const response = await fetch(`/api/blackuser/list?${params}`);
            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || '获取数据失败');
            }

            if (result.success) {
                this.renderTable(result.data.list);
                this.renderPagination(result.data.pagination);
            } else {
                throw new Error(result.message);
            }
        } catch (error) {
            this.showError('获取数据失败: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }

    renderTable(data) {
        const tbody = document.getElementById('tableBody');
        this.selectedIds.clear();
        this.updateBatchDeleteButton();

        if (data.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center py-4 text-muted">
                        <i class="fas fa-inbox fa-2x mb-2"></i><br>
                        暂无数据
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = data.map(item => `
            <tr>
                <td>
                    <input type="checkbox" class="row-checkbox" value="${item.id}"
                           onchange="blackuserManager.toggleSelect(${item.id}, this.checked)">
                </td>
                <td>${item.id}</td>
                <td>
                    <span class="badge bg-primary">${this.escapeHtml(item.type)}</span>
                </td>
                <td>${this.escapeHtml(item.heihao)}</td>
                <td>${item.create_time}</td>
                <td>
                    <button class="btn btn-danger btn-sm" onclick="blackuserManager.deleteSingle(${item.id})">
                        <i class="fas fa-trash"></i> 删除
                    </button>
                </td>
            </tr>
        `).join('');
    }

    showModal() {
        document.getElementById('blackuserForm').reset();
        document.getElementById('modalTitle').textContent = '添加黑号';
        const modal = new bootstrap.Modal(document.getElementById('blackuserModal'));
        modal.show();
    }

    async saveBlackuser() {
        const type = document.getElementById('type').value;
        const heihao = document.getElementById('heihao').value.trim();

        if (!type) {
            this.showError('请选择类型');
            document.getElementById('type').focus();
            return;
        }

        if (!heihao) {
            this.showError('请输入黑号');
            document.getElementById('heihao').focus();
            return;
        }

        try {
            const response = await fetch('/api/blackuser/add', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    type: type,
                    heihao: heihao
                })
            });

            const result = await response.json();

            if (response.ok && result.success) {
                this.showSuccess('添加成功');
                document.getElementById('blackuserModal').querySelector('.btn-close').click();
                this.loadData();
            } else {
                throw new Error(result.message || '添加失败');
            }
        } catch (error) {
            this.showError('添加失败: ' + error.message);
        }
    }

    // 其他方法保持不变...
    toggleSelect(id, checked) {
        if (checked) {
            this.selectedIds.add(id);
        } else {
            this.selectedIds.delete(id);
        }
        this.updateBatchDeleteButton();
        this.updateSelectAllCheckbox();
    }

    toggleSelectAll(checked) {
        const checkboxes = document.querySelectorAll('.row-checkbox');
        checkboxes.forEach(checkbox => {
            checkbox.checked = checked;
            const id = parseInt(checkbox.value);
            if (checked) {
                this.selectedIds.add(id);
            } else {
                this.selectedIds.delete(id);
            }
        });
        this.updateBatchDeleteButton();
    }

    updateBatchDeleteButton() {
        const btn = document.getElementById('batchDeleteBtn');
        btn.disabled = this.selectedIds.size === 0;
    }

    updateSelectAllCheckbox() {
        const checkboxes = document.querySelectorAll('.row-checkbox');
        const selectAll = document.getElementById('selectAll');

        if (checkboxes.length === 0) {
            selectAll.checked = false;
            return;
        }

        const allChecked = Array.from(checkboxes).every(cb => cb.checked);
        const someChecked = Array.from(checkboxes).some(cb => cb.checked);

        selectAll.checked = allChecked;
        selectAll.indeterminate = someChecked && !allChecked;
    }

    async deleteSingle(id) {
        const result = await Swal.fire({
            title: '确认删除',
            text: '您确定要删除这条黑号记录吗？',
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: '确定删除',
            cancelButtonText: '取消'
        });

        if (result.isConfirmed) {
            try {
                const response = await fetch('/api/blackuser/delete', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ id: id })
                });

                const result = await response.json();

                if (response.ok && result.success) {
                    this.showSuccess('删除成功');
                    this.loadData();
                } else {
                    throw new Error(result.message || '删除失败');
                }
            } catch (error) {
                this.showError('删除失败: ' + error.message);
            }
        }
    }

    async batchDelete() {
        if (this.selectedIds.size === 0) {
            this.showWarning('请选择要删除的记录');
            return;
        }

        const result = await Swal.fire({
            title: '确认批量删除',
            text: `您确定要删除选中的 ${this.selectedIds.size} 条记录吗？`,
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: '确定删除',
            cancelButtonText: '取消'
        });

        if (result.isConfirmed) {
            try {
                const response = await fetch('/api/blackuser/batch-delete', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ ids: Array.from(this.selectedIds) })
                });

                const result = await response.json();

                if (response.ok && result.success) {
                    this.showSuccess(`成功删除 ${result.data.success_count} 条记录`);
                    this.selectedIds.clear();
                    this.loadData();
                } else {
                    throw new Error(result.message || '批量删除失败');
                }
            } catch (error) {
                this.showError('批量删除失败: ' + error.message);
            }
        }
    }

    // 分页方法保持不变...
    goToPage(page) {
        this.currentPage = page;
        this.loadData();
    }

    renderPagination(pagination) {
        const paginationEl = document.getElementById('pagination');
        const { current, total_pages, total } = pagination;

        if (total_pages <= 1) {
            paginationEl.innerHTML = '';
            return;
        }

        let html = '';

        // 上一页
        html += `<li class="page-item ${current === 1 ? 'disabled' : ''}">
            <a class="page-link" href="javascript:void(0)" onclick="blackuserManager.goToPage(${current - 1})">上一页</a>
        </li>`;

        // 页码
        for (let i = 1; i <= total_pages; i++) {
            if (i === 1 || i === total_pages || (i >= current - 2 && i <= current + 2)) {
                html += `<li class="page-item ${i === current ? 'active' : ''}">
                    <a class="page-link" href="javascript:void(0)" onclick="blackuserManager.goToPage(${i})">${i}</a>
                </li>`;
            } else if (i === current - 3 || i === current + 3) {
                html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
            }
        }

        // 下一页
        html += `<li class="page-item ${current === total_pages ? 'disabled' : ''}">
            <a class="page-link" href="javascript:void(0)" onclick="blackuserManager.goToPage(${current + 1})">下一页</a>
        </li>`;

        // 显示总数
        html += `<li class="page-item disabled">
            <span class="page-link">共 ${total} 条</span>
        </li>`;

        paginationEl.innerHTML = html;
    }

    // 工具方法保持不变...
    escapeHtml(unsafe) {
        if (unsafe === null || unsafe === undefined) return '';
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    showLoading() {
        document.getElementById('tableBody').innerHTML = `
            <tr>
                <td colspan="6" class="text-center py-4">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">加载中...</span>
                    </div>
                    <div class="mt-2">加载中...</div>
                </td>
            </tr>
        `;
    }

    hideLoading() {
        // 移除加载指示器
    }

    showSuccess(message) {
        Swal.fire({
            icon: 'success',
            title: '成功',
            text: message,
            timer: 2000,
            showConfirmButton: false
        });
    }

    showError(message) {
        Swal.fire({
            icon: 'error',
            title: '错误',
            text: message
        });
    }

    showWarning(message) {
        Swal.fire({
            icon: 'warning',
            title: '提示',
            text: message
        });
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    window.blackuserManager = new BlackUserManager();
});