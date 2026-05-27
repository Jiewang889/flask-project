// 视频内容审核功能JavaScript
document.addEventListener('DOMContentLoaded', function() {
    console.log('视频内容审核页面已加载');
    initVideoAudit();
});

// 初始化视频审核功能
function initVideoAudit() {
    // 初始化事件监听器
    initEventListeners();
    
    // 初始化审核状态筛选
    initAuditFilters();
    
    // 初始化模态框
    initModal();
    
    // 自动加载视频文件列表
    loadVideoFiles();
}

// 初始化事件监听器
function initEventListeners() {
    // 刷新文件夹按钮
    const refreshBtn = document.getElementById('refresh-folder');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', refreshFolderInfo);
    }
    
    // 业务类型选择变化时，自动刷新文件夹信息
    const businessTypeSelect = document.getElementById('business-type');
    if (businessTypeSelect) {
        businessTypeSelect.addEventListener('change', function() {
            const folderInfo = document.getElementById('folder-info');
            if (folderInfo && this.value) {
                folderInfo.style.display = 'block';
                loadVideoFiles();
            } else if (folderInfo) {
                folderInfo.style.display = 'none';
            }
        });
    }

    // 清空文件夹按钮
    const clearBtn = document.getElementById('clear-folder');
    if (clearBtn) {
        clearBtn.addEventListener('click', handleClearFolder);
    }

    // 文件选择按钮
    const selectFilesBtn = document.getElementById('select-files');
    const fileInput = document.getElementById('file-input');
    if (selectFilesBtn && fileInput) {
        selectFilesBtn.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', handleFileSelection);
    }

    // 清空选择按钮
    const clearSelectionBtn = document.getElementById('clear-selection');
    if (clearSelectionBtn) {
        clearSelectionBtn.addEventListener('click', clearFileSelection);
    }

    // 开始上传按钮
    const startUploadBtn = document.getElementById('start-upload');
    if (startUploadBtn) {
        startUploadBtn.addEventListener('click', startFileUpload);
    }

    // 拖拽上传功能
    const uploadArea = document.getElementById('upload-area');
    if (uploadArea) {
        initDragAndDrop(uploadArea);
    }

    // 键盘快捷键
    document.addEventListener('keydown', function(e) {
        // Ctrl + R 刷新文件夹
        if (e.ctrlKey && e.key === 'r') {
            e.preventDefault();
            refreshFolderInfo();
        }

        // Ctrl + U 打开文件选择
        if (e.ctrlKey && e.key === 'u') {
            e.preventDefault();
            fileInput.click();
        }
    });
}

// 初始化审核状态筛选
function initAuditFilters() {
    const filterButtons = document.querySelectorAll('.filter-buttons .btn');
    filterButtons.forEach(button => {
        button.addEventListener('click', function() {
            // 移除所有按钮的active状态
            filterButtons.forEach(btn => btn.classList.remove('active'));
            // 添加当前按钮的active状态
            this.classList.add('active');
            
            const status = this.getAttribute('data-status');
            filterFilesByStatus(status);
        });
    });
}

// 初始化模态框
function initModal() {
    const modal = document.getElementById('audit-modal');
    const closeModalBtn = document.getElementById('close-modal');
    const cancelAuditBtn = document.getElementById('cancel-audit');
    const submitAuditBtn = document.getElementById('submit-audit');
    
    if (closeModalBtn) {
        closeModalBtn.addEventListener('click', closeModal);
    }
    
    if (cancelAuditBtn) {
        cancelAuditBtn.addEventListener('click', closeModal);
    }
    
    if (submitAuditBtn) {
        submitAuditBtn.addEventListener('click', submitAuditResult);
    }
    
    // 点击模态框外部关闭
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                closeModal();
            }
        });
    }
    
    // ESC键关闭模态框
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            closeModal();
        }
    });
}

// 加载视频文件列表
async function loadVideoFiles() {
    showLoading('正在加载视频文件...');
    
    try {
        const businessType = document.getElementById('business-type').value;
        const response = await fetch(`/api/files?business_type=${businessType}`);
        const data = await response.json();

        if (data.success) {
            // 更新文件夹信息
            updateFolderInfo(data.folder_info);

            // 加载文件夹内容预览
            loadFolderContents(data.files);
        } else {
            showMessage('获取视频文件失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('获取视频文件失败:', error);
        showMessage('获取视频文件失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 刷新文件夹信息
function refreshFolderInfo() {
    showLoading('正在刷新文件夹信息...');
    loadVideoFiles();
    showMessage('文件夹信息已刷新', 'success');
}

// 更新文件夹信息显示
function updateFolderInfo(info) {
    const folderPath = document.getElementById('folder-path');
    const fileCount = document.getElementById('file-count');
    const folderSize = document.getElementById('folder-size');
    const lastModified = document.getElementById('last-modified');

    if (folderPath) folderPath.textContent = info.path || folderPath.textContent;
    if (fileCount) fileCount.textContent = info.file_count || '0';
    if (folderSize) folderSize.textContent = formatFileSize(info.folder_size || 0);
    if (lastModified) lastModified.textContent = new Date().toLocaleString();
}

// 加载文件夹内容预览
function loadFolderContents(files) {
    const folderContents = document.getElementById('folder-contents');
    const folderPreview = document.getElementById('folder-preview');
    
    if (!folderContents) return;
    
    folderContents.innerHTML = '';
    
    if (files && files.length > 0) {
        files.forEach(file => {
            const fileItem = createVideoFileItem(file);
            folderContents.appendChild(fileItem);
        });
    } else {
        const emptyState = document.createElement('div');
        emptyState.className = 'empty-state';
        emptyState.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #7f8c8d;">
                <i style="font-size: 48px; margin-bottom: 15px; display: block;"></i>
                <h5>暂无视频文件</h5>
                <p>请上传视频文件进行审核</p>
            </div>
        `;
        folderContents.appendChild(emptyState);
    }
    
    if (folderPreview) {
        folderPreview.style.display = 'block';
    }
}

// 创建视频文件项
function createVideoFileItem(file) {
    const item = document.createElement('div');
    item.className = 'video-file-item';
    item.setAttribute('data-status', file.status || 'pending');
    item.setAttribute('data-filename', file.name);
    
    // 获取审核状态文本和样式
    const statusInfo = getStatusInfo(file.status);
    
    item.innerHTML = `
        <div class="video-file-info">
            <div class="video-thumbnail">
                <i></i>
            </div>
            <div class="video-file-details">
                <div class="video-file-name">${file.name}</div>
                <div class="video-file-meta">
                    <span>${formatFileSize(file.size)}</span>
                    <span>${new Date(file.mtime).toLocaleString()}</span>
                    <span class="file-status ${statusInfo.className}">${statusInfo.text}</span>
                </div>
            </div>
        </div>
        <div class="video-actions">
            <button class="btn btn-primary btn-sm audit-btn" data-filename="${file.name}">
                审核
            </button>
            <button class="btn btn-info btn-sm download-btn" data-filename="${file.name}">
                下载
            </button>
            <button class="btn btn-danger btn-sm delete-btn" data-filename="${file.name}">
                删除
            </button>
        </div>
    `;
    
    // 添加事件监听器
    const auditBtn = item.querySelector('.audit-btn');
    const downloadBtn = item.querySelector('.download-btn');
    const deleteBtn = item.querySelector('.delete-btn');
    
    if (auditBtn) {
        auditBtn.addEventListener('click', function() {
            openAuditModal(file.name);
        });
    }
    
    if (downloadBtn) {
        downloadBtn.addEventListener('click', function() {
            downloadFile(file.name);
        });
    }
    
    if (deleteBtn) {
        deleteBtn.addEventListener('click', function() {
            deleteVideoFile(file.name);
        });
    }
    
    return item;
}

// 获取状态信息
function getStatusInfo(status) {
    switch(status) {
        case 'approved':
            return { text: '已通过', className: 'status-approved' };
        case 'rejected':
            return { text: '已拒绝', className: 'status-rejected' };
        case 'pending':
        default:
            return { text: '待审核', className: 'status-pending' };
    }
}

// 按状态筛选文件
function filterFilesByStatus(status) {
    const fileItems = document.querySelectorAll('.video-file-item');
    
    fileItems.forEach(item => {
        if (status === 'all' || item.getAttribute('data-status') === status) {
            item.style.display = 'flex';
        } else {
            item.style.display = 'none';
        }
    });
}

// 打开审核模态框
function openAuditModal(filename) {
    const modal = document.getElementById('audit-modal');
    const auditFilename = document.getElementById('audit-filename');
    
    if (modal && auditFilename) {
        auditFilename.textContent = filename;
        modal.style.display = 'flex';
        
        // 存储当前正在审核的文件名
        modal.setAttribute('data-current-file', filename);
    }
}

// 关闭模态框
function closeModal() {
    const modal = document.getElementById('audit-modal');
    if (modal) {
        modal.style.display = 'none';
        
        // 清空表单
        document.getElementById('audit-status').value = 'approved';
        document.getElementById('audit-comments').value = '';
        
        // 清除当前审核的文件
        modal.removeAttribute('data-current-file');
    }
}

// 提交审核结果
async function submitAuditResult() {
    const modal = document.getElementById('audit-modal');
    const filename = modal ? modal.getAttribute('data-current-file') : null;
    const status = document.getElementById('audit-status').value;
    const comments = document.getElementById('audit-comments').value;
    
    if (!filename) {
        showMessage('无法获取文件名', 'error');
        return;
    }
    
    showLoading('正在提交审核结果...');
    
    try {
        const response = await fetch('/api/audit-video', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: filename,
                status: status,
                comments: comments
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('审核结果提交成功', 'success');
            closeModal();
            // 重新加载文件列表
            loadVideoFiles();
        } else {
            showMessage('提交失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('提交审核结果失败:', error);
        showMessage('提交失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 下载文件
function downloadFile(filename) {
    // 创建下载链接
    const downloadLink = document.createElement('a');
    const businessType = document.getElementById('business-type').value;
    downloadLink.href = `/api/download?business_type=${businessType}&filename=${encodeURIComponent(filename)}`;
    downloadLink.click();
}

// 删除视频文件
async function deleteVideoFile(filename) {
    if (!confirm(`确定要删除文件 "${filename}" 吗？`)) {
        return;
    }
    
    showLoading('正在删除文件...');
    
    try {
        const response = await fetch('/api/files/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                business_type: document.getElementById('business-type').value,
                filename: filename
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('文件删除成功', 'success');
            // 重新加载文件列表
            loadVideoFiles();
        } else {
            showMessage('删除失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('删除文件失败:', error);
        showMessage('删除失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 处理文件选择
function handleFileSelection(e) {
    const files = e.target.files;
    const fileList = document.getElementById('file-list');
    const selectedFiles = document.getElementById('selected-files');
    
    if (!files.length) return;
    
    // 清空之前的选择
    selectedFiles.innerHTML = '';
    
    // 添加新选择的文件
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.innerHTML = `
            <div class="file-info">
                <div class="file-icon">V</div>
                <span class="file-name">${file.name}</span>
                <span class="file-size">${formatFileSize(file.size)}</span>
            </div>
            <div class="file-actions">
                <span class="file-status status-pending">等待上传</span>
            </div>
        `;
        selectedFiles.appendChild(fileItem);
    }
    
    // 显示文件列表
    if (fileList) {
        fileList.style.display = 'block';
    }
}

// 清空文件选择
function clearFileSelection() {
    const fileInput = document.getElementById('file-input');
    const fileList = document.getElementById('file-list');
    const selectedFiles = document.getElementById('selected-files');
    
    if (fileInput) {
        fileInput.value = '';
    }
    
    if (selectedFiles) {
        selectedFiles.innerHTML = '';
    }
    
    if (fileList) {
        fileList.style.display = 'none';
    }
}

// 初始化拖拽上传
function initDragAndDrop(uploadArea) {
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        this.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', function() {
        this.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        this.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length) {
            const fileInput = document.getElementById('file-input');
            if (fileInput) {
                // 设置文件到input元素
                fileInput.files = files;
                // 触发change事件
                const event = new Event('change');
                fileInput.dispatchEvent(event);
            }
        }
    });
    
    // 点击上传区域也可以选择文件
    uploadArea.addEventListener('click', function() {
        const fileInput = document.getElementById('file-input');
        if (fileInput) {
            fileInput.click();
        }
    });
}

// 开始文件上传
async function startFileUpload() {
    const fileInput = document.getElementById('file-input');
    const files = fileInput.files;
    
    if (!files.length) {
        showMessage('请先选择要上传的文件', 'warning');
        return;
    }
    
    // 显示上传进度
    const uploadProgress = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    const uploadDetails = document.getElementById('upload-details');
    
    if (uploadProgress) uploadProgress.style.display = 'block';
    if (progressFill) progressFill.style.width = '0%';
    if (progressText) progressText.textContent = '0%';
    if (uploadDetails) uploadDetails.innerHTML = '';
    
    // 创建FormData
    const formData = new FormData();
    formData.append('business_type', document.getElementById('business-type').value);
    
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }
    
    showLoading('正在上传文件...');
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('文件上传成功', 'success');
            // 清空选择
            clearFileSelection();
            // 隐藏进度
            if (uploadProgress) uploadProgress.style.display = 'none';
            // 重新加载文件列表
            loadVideoFiles();
        } else {
            showMessage('上传失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('文件上传失败:', error);
        showMessage('上传失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 处理清空文件夹
async function handleClearFolder() {
    if (!confirm('确定要清空视频审核文件夹吗？此操作不可恢复！')) {
        return;
    }
    
    showLoading('正在清空文件夹...');
    
    try {
        const response = await fetch('/api/files/clear', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                business_type: document.getElementById('business-type').value
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('文件夹清空成功', 'success');
            // 重新加载文件列表
            loadVideoFiles();
        } else {
            showMessage('清空失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('清空文件夹失败:', error);
        showMessage('清空失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 显示消息
function showMessage(message, type = 'info', duration = 3000) {
    const messageArea = document.getElementById('message-area');
    if (!messageArea) return;
    
    const msgElement = document.createElement('div');
    msgElement.className = `message ${type}`;
    msgElement.innerHTML = message;
    
    messageArea.appendChild(msgElement);
    
    // 自动关闭
    setTimeout(() => {
        msgElement.remove();
    }, duration);
}

// 显示加载状态
function showLoading(text = '加载中...') {
    // 移除已存在的加载
    hideLoading();
    
    const loading = document.createElement('div');
    loading.className = 'loading-overlay';
    loading.innerHTML = `
        <div class="loading-spinner"></div>
        <span class="loading-text">${text}</span>
    `;
    
    document.body.appendChild(loading);
}

// 隐藏加载状态
function hideLoading() {
    const loading = document.querySelector('.loading-overlay');
    if (loading) {
        loading.remove();
    }
}