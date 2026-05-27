// 文件导入功能JavaScript - 更新版本（处理文件名显示）
document.addEventListener('DOMContentLoaded', function() {
    console.log('文件导入页面已加载');
    initFileImport();
});

// 在初始化时设置文件名验证
function initFileImport() {
    // 初始化事件监听器
    initEventListeners();

    // 初始化业务类型选择
    initBusinessTypeSelection();

    // 设置文件名验证
    setupFileNameValidation();
}

// 添加实时文件名格式提示
function setupFileNameValidation() {
    const fileInput = document.getElementById('file-input');
    const uploadArea = document.getElementById('upload-area');

    if (fileInput) {
        fileInput.addEventListener('change', function(e) {
            const files = e.target.files;
            let hasExcelFiles = false;
            let excelFileNames = [];

            // 检查是否有Excel文件
            for (let i = 0; i < files.length; i++) {
                if (isExcelFile(files[i].name)) {
                    hasExcelFiles = true;
                    excelFileNames.push(files[i].name);
                }
            }

            // 如果有Excel文件，显示格式要求提示
            if (hasExcelFiles) {
                showMessage(
                    'Excel文件名称格式要求：\n' +
                    '• 文件名前后不能有空格\n' +
                    '• 扩展名前后不能有空格\n' +
                    '• 日期格式（如10.11）前后不能有空格\n' +
                    '• 不能有连续空格\n' +
                    '• 不能包含特殊字符：<>:"/\\|?*',
                    'info',
                    10000 // 显示10秒
                );
            }
        });
    }
}

// 初始化事件监听器
function initEventListeners() {
    // 业务类型选择变化
    const businessTypeSelect = document.getElementById('business-type');
    if (businessTypeSelect) {
        businessTypeSelect.addEventListener('change', handleBusinessTypeChange);
    }

    // 刷新文件夹按钮
    const refreshBtn = document.getElementById('refresh-folder');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', refreshFolderInfo);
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

    // 下载全部文件按钮
    const downloadAllBtn = document.getElementById('download-all');
    if (downloadAllBtn) {
        downloadAllBtn.addEventListener('click', handleDownloadAll);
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

// 处理下载全部文件
async function handleDownloadAll() {
    const businessType = document.getElementById('business-type').value;

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    // 检查文件夹中是否有文件
    const folderContents = document.getElementById('folder-contents');
    if (!folderContents || folderContents.children.length === 0) {
        showMessage('文件夹中没有文件可下载', 'warning');
        return;
    }

    try {
        // 显示加载状态
        showLoading('正在准备下载全部文件...');

        // 禁用下载按钮，防止重复点击
        const downloadAllBtn = document.getElementById('download-all');
        if (downloadAllBtn) {
            downloadAllBtn.disabled = true;
            downloadAllBtn.innerHTML = '<i class="icon-download"></i> 下载中...';
        }

        // 从服务器获取文件列表
        const response = await fetch(`/api/files?business_type=${encodeURIComponent(businessType)}`);
        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message || '获取文件列表失败');
        }

        if (!data.files || data.files.length === 0) {
            showMessage('文件夹中没有文件可下载', 'warning');
            return;
        }

        // 开始批量下载
        await downloadAllFiles(data.files, businessType);

        showMessage(`成功下载 ${data.files.length} 个文件`, 'success');

    } catch (error) {
        console.error('下载全部文件失败:', error);
        showMessage('下载全部文件失败: ' + error.message, 'error');
    } finally {
        // 恢复下载按钮状态
        const downloadAllBtn = document.getElementById('download-all');
        if (downloadAllBtn) {
            downloadAllBtn.disabled = false;
            downloadAllBtn.innerHTML = '<i class="icon-download"></i> 下载全部文件';
        }
        hideLoading();
    }
}

// 批量下载所有文件
async function downloadAllFiles(files, businessType) {
    // 创建下载进度显示
    const progressInfo = createDownloadProgress(files.length);

    try {
        // 逐个下载文件
        for (let i = 0; i < files.length; i++) {
            const file = files[i];

            // 更新进度
            updateDownloadProgress(progressInfo, i + 1, files.length, file.original_name);

            try {
                // 下载单个文件
                await downloadSingleFile(file.filename, file.original_name, businessType);

                // 添加短暂延迟，避免请求过于频繁
                if (i < files.length - 1) {
                    await new Promise(resolve => setTimeout(resolve, 500));
                }
            } catch (error) {
                console.error(`下载文件失败: ${file.original_name}`, error);
                // 继续下载其他文件，不中断整个流程
                showMessage(`文件 "${file.original_name}" 下载失败，将继续下载其他文件`, 'warning');
            }
        }

        // 完成进度
        updateDownloadProgress(progressInfo, files.length, files.length, '下载完成');

    } finally {
        // 清理进度显示
        setTimeout(() => {
            if (progressInfo.container && progressInfo.container.parentElement) {
                progressInfo.container.remove();
            }
        }, 3000);
    }
}

// 下载单个文件
async function downloadSingleFile(filename, originalName, businessType) {
    return new Promise((resolve, reject) => {
        try {
            // 使用之前实现的downloadFile函数
            downloadFile(filename, originalName);
            resolve();
        } catch (error) {
            reject(error);
        }
    });
}

// 创建下载进度显示
function createDownloadProgress(totalFiles) {
    const progressContainer = document.createElement('div');
    progressContainer.className = 'upload-progress';
    progressContainer.innerHTML = `
        <h5>下载进度</h5>
        <div class="progress-container">
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-text">0%</div>
        </div>
        <div class="upload-details">准备下载 ${totalFiles} 个文件...</div>
        <div class="file-progress">
            <div class="current-file">等待开始...</div>
            <div class="file-count">0/${totalFiles}</div>
        </div>
    `;

    // 添加到消息区域上方
    const messageArea = document.getElementById('message-area');
    if (messageArea && messageArea.parentElement) {
        messageArea.parentElement.insertBefore(progressContainer, messageArea);
    }

    return {
        container: progressContainer,
        progressFill: progressContainer.querySelector('.progress-fill'),
        progressText: progressContainer.querySelector('.progress-text'),
        uploadDetails: progressContainer.querySelector('.upload-details'),
        currentFile: progressContainer.querySelector('.current-file'),
        fileCount: progressContainer.querySelector('.file-count')
    };
}

// 更新下载进度
function updateDownloadProgress(progressInfo, current, total, fileName) {
    const percent = Math.round((current / total) * 100);

    if (progressInfo.progressFill) {
        progressInfo.progressFill.style.width = percent + '%';
    }
    if (progressInfo.progressText) {
        progressInfo.progressText.textContent = percent + '%';
    }
    if (progressInfo.uploadDetails) {
        progressInfo.uploadDetails.textContent = `已下载 ${current}/${total} 个文件`;
    }
    if (progressInfo.currentFile) {
        progressInfo.currentFile.textContent = fileName;
    }
    if (progressInfo.fileCount) {
        progressInfo.fileCount.textContent = `${current}/${total}`;
    }
}

// 初始化业务类型选择
function initBusinessTypeSelection() {
    console.log('业务类型选择初始化完成');
}

// 处理业务类型变化
function handleBusinessTypeChange(e) {
    const businessType = e.target.value;

    if (!businessType) {
        hideFolderInfo();
        return;
    }

    // 显示加载状态
    showLoading('正在获取文件夹信息...');

    // 从服务器获取文件夹信息
    loadFolderInfo(businessType);
}

// 加载文件夹信息
async function loadFolderInfo(businessType) {
    try {
        const response = await fetch(`/api/files?business_type=${businessType}`);
        const data = await response.json();

        if (data.success) {
            // 更新文件夹信息
            updateFolderInfo(data.folder_info);

            // 加载文件夹内容预览
            loadFolderContents(data.files);
        } else {
            showMessage('获取文件夹信息失败: ' + data.message, 'error');
        }
    } catch (error) {
        console.error('获取文件夹信息失败:', error);
        showMessage('获取文件夹信息失败，请检查网络连接', 'error');
    } finally {
        hideLoading();
    }
}

// 更新文件夹信息显示
function updateFolderInfo(info) {
    const folderInfo = document.getElementById('folder-info');
    const folderPath = document.getElementById('folder-path');
    const fileCount = document.getElementById('file-count');
    const folderSize = document.getElementById('folder-size');
    const lastModified = document.getElementById('last-modified');

    if (folderInfo) folderInfo.style.display = 'block';
    if (folderPath) folderPath.textContent = info.path;
    if (fileCount) fileCount.textContent = info.file_count;
    if (folderSize) folderSize.textContent = formatFileSize(info.folder_size);
    if (lastModified) lastModified.textContent = new Date().toLocaleString();
}

// 隐藏文件夹信息
function hideFolderInfo() {
    const folderInfo = document.getElementById('folder-info');
    const folderPreview = document.getElementById('folder-preview');

    if (folderInfo) folderInfo.style.display = 'none';
    if (folderPreview) folderPreview.style.display = 'none';
}

// 刷新文件夹信息
function refreshFolderInfo() {
    const businessType = document.getElementById('business-type').value;

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    showLoading('正在刷新文件夹信息...');

    // 从服务器获取最新信息
    loadFolderInfo(businessType);
    showMessage('文件夹信息已刷新', 'success');
}

// 处理清空文件夹
async function handleClearFolder() {
    const businessType = document.getElementById('business-type').value;

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    if (!confirm('确定要清空文件夹吗？此操作将删除文件夹中的所有文件，且不可恢复！')) {
        return;
    }

    showLoading('正在清空文件夹...');

    try {
        // 先获取文件列表
        const response = await fetch(`/api/files?business_type=${businessType}`);
        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message);
        }

        // 逐个删除文件
        const deletePromises = data.files.map(file =>
            fetch('/api/files/delete', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    filename: file.filename,
                    business_type: businessType
                })
            })
        );

        await Promise.all(deletePromises);

        // 重新加载文件夹信息
        await loadFolderInfo(businessType);
        showMessage('文件夹已清空', 'success');
    } catch (error) {
        console.error('清空文件夹失败:', error);
        showMessage('清空文件夹失败: ' + error.message, 'error');
    } finally {
        hideLoading();
    }
}

// 初始化拖拽上传功能
function initDragAndDrop(uploadArea) {
    // 防止默认拖拽行为
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    // 高亮拖拽区域
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadArea.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, unhighlight, false);
    });

    // 处理文件拖放
    uploadArea.addEventListener('drop', handleDrop, false);

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    function highlight() {
        uploadArea.classList.add('dragover');
    }

    function unhighlight() {
        uploadArea.classList.remove('dragover');
    }

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    }
}

// 修改处理文件函数，添加更详细的错误处理
function handleFiles(files) {
    if (files.length === 0) return;

    const businessType = document.getElementById('business-type').value;

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    // 验证文件类型、大小和文件名格式
    const validationResult = validateFilesWithDetails(files);

    if (validationResult.validFiles.length === 0) {
        if (validationResult.invalidFiles.length > 0) {
            const errorMessages = validationResult.invalidFiles.map(item =>
                `• ${item.file.name}: ${item.reason}`
            ).join('\n');

            showMessage(`文件校验失败:\n${errorMessages}`, 'error', 10000);
        } else {
            showMessage('没有有效的文件可上传', 'error');
        }
        return;
    }

    // 显示文件列表
    displaySelectedFiles(validationResult.validFiles);
}

// 增强的验证函数，返回详细结果
function validateFilesWithDetails(files) {
    const result = {
        validFiles: [],
        invalidFiles: [] // {file: File, reason: string}
    };

    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const fileType = file.type;
        const fileSize = file.size;
        const fileName = file.name;

        // 检查文件类型
        const isValidType = isFileTypeAllowed(fileType, fileName);
        if (!isValidType) {
            result.invalidFiles.push({
                file: file,
                reason: '文件类型不支持'
            });
            continue;
        }

        // 检查文件大小
        if (fileSize > 100 * 1024 * 1024) {
            result.invalidFiles.push({
                file: file,
                reason: '文件大小超过100MB限制'
            });
            continue;
        }

        // 对Excel文件进行特殊文件名校验
        if (isExcelFile(fileName)) {
            const validationResult = validateExcelFileName(fileName);
            if (!validationResult.isValid) {
                result.invalidFiles.push({
                    file: file,
                    reason: `Excel文件名格式错误: ${validationResult.message}`
                });
                continue;
            }
        }

        result.validFiles.push(file);
    }

    return result;
}

// 检查文件类型是否允许
function isFileTypeAllowed(fileType, fileName) {
    const allowedTypes = [
        'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp', 'image/webp', 'image/svg+xml',
        'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain', 'application/rtf', 'application/vnd.oasis.opendocument.text',
        'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'text/csv', 'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        'application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed', 'application/x-tar', 'application/gzip'
    ];

    return allowedTypes.includes(fileType) ||
           fileName.toLowerCase().endsWith('.csv') ||
           fileType === '';
}

// 在 validateFiles 函数中添加文件名校验
function validateFiles(files) {
    const allowedTypes = [
        // 图片类型
        'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp', 'image/webp', 'image/svg+xml',
        // 文档类型
        'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain', 'application/rtf', 'application/vnd.oasis.opendocument.text',
        // Excel类型
        'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'text/csv',
        // 演示文稿
        'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        // 压缩文件
        'application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed', 'application/x-tar', 'application/gzip'
    ];

    const maxSize = 100 * 1024 * 1024; // 100MB
    const validFiles = [];

    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const fileType = file.type;
        const fileSize = file.size;
        const fileName = file.name;

        // 检查文件类型
        const isValidType = allowedTypes.includes(fileType) ||
                           fileName.toLowerCase().endsWith('.csv') || // CSV文件type可能为空
                           fileType === '';

        if (!isValidType) {
            showMessage(`文件 "${fileName}" 类型不支持`, 'warning');
            continue;
        }

        // 检查文件大小
        if (fileSize > maxSize) {
            showMessage(`文件 "${fileName}" 大小超过 100MB 限制`, 'warning');
            continue;
        }

        // 对Excel文件进行特殊文件名校验
        if (isExcelFile(fileName)) {
            const validationResult = validateExcelFileName(fileName);
            if (!validationResult.isValid) {
                showMessage(`Excel文件名称格式错误: ${validationResult.message}`, 'warning');
                continue;
            }
        }

        validFiles.push(file);
    }

    return validFiles;
}

// 检查是否为Excel文件
function isExcelFile(filename) {
    const excelExtensions = ['.xlsx', '.xls', '.csv'];
    const ext = filename.toLowerCase().substring(filename.lastIndexOf('.'));
    return excelExtensions.includes(ext);
}

// 校验Excel文件名格式
function validateExcelFileName(filename) {
    const result = {
        isValid: true,
        message: ''
    };

    // 移除扩展名
    const nameWithoutExt = filename.substring(0, filename.lastIndexOf('.'));
    const ext = filename.substring(filename.lastIndexOf('.')).toLowerCase();

    // 检查文件名是否为空
    if (!nameWithoutExt.trim()) {
        result.isValid = false;
        result.message = '文件名不能为空';
        return result;
    }

    // 检查前后空格
    if (filename !== filename.trim()) {
        result.isValid = false;
        result.message = '文件名前后不能有空格';
        return result;
    }

    // 检查扩展名前后空格
    if (filename.includes(' .' + ext) || filename.includes(ext + ' ')) {
        result.isValid = false;
        result.message = '扩展名前后不能有空格';
        return result;
    }

    // 检查日期格式前后空格（假设日期格式为数字.数字，如10.11）
    const datePattern = /(\d+\.\d+)/g;
    const dates = nameWithoutExt.match(datePattern);

    if (dates) {
        for (const date of dates) {
            const patternWithSpaces = new RegExp(`\\s+${date}|${date}\\s+`, 'g');
            if (patternWithSpaces.test(nameWithoutExt)) {
                result.isValid = false;
                result.message = `日期 "${date}" 前后不能有空格`;
                return result;
            }
        }
    }

    // 检查文件名中的连续空格
    if (/\s{2,}/.test(nameWithoutExt)) {
        result.isValid = false;
        result.message = '文件名中不能有连续空格';
        return result;
    }

    // 检查特殊字符（允许中英文、数字、下划线、点、连字符）
    const invalidChars = /[<>:"/\\|?*]/;
    if (invalidChars.test(nameWithoutExt)) {
        result.isValid = false;
        result.message = '文件名包含非法字符: <>:"/\\|?*';
        return result;
    }

    return result;
}

// 在文件选择时实时校验文件名
function handleFileSelection(e) {
    const files = e.target.files;

    // 先进行文件名校验提示
    const invalidFiles = [];
    const validFiles = [];

    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        if (isExcelFile(file.name)) {
            const validationResult = validateExcelFileName(file.name);
            if (!validationResult.isValid) {
                invalidFiles.push({
                    file: file,
                    message: validationResult.message
                });
                continue;
            }
        }
        validFiles.push(file);
    }

    // 显示校验错误信息
    if (invalidFiles.length > 0) {
        const errorMessages = invalidFiles.map(item =>
            `"${item.file.name}" - ${item.message}`
        ).join('\n');

        showMessage(`以下Excel文件名称格式不正确:\n${errorMessages}`, 'error');

        // 清空文件选择，让用户重新选择
        e.target.value = '';
        return;
    }

    // 如果所有文件都有效，继续处理
    handleFiles(files);
}

// 显示选中的文件列表
function displaySelectedFiles(files) {
    const fileList = document.getElementById('file-list');
    const selectedFiles = document.getElementById('selected-files');

    if (!fileList || !selectedFiles) return;

    selectedFiles.innerHTML = '';

    files.forEach((file, index) => {
        const fileItem = createFileItem(file, index);
        selectedFiles.appendChild(fileItem);
    });

    fileList.style.display = 'block';
}

// 创建文件项 - 修改：直接使用原始文件名
function createFileItem(file, index) {
    const fileItem = document.createElement('div');
    fileItem.className = 'file-item';
    fileItem.dataset.index = index;

    const fileSize = formatFileSize(file.size);
    const fileExtension = getFileExtension(file.name);
    // 直接使用原始文件名，不需要处理
    const displayName = file.name;

    fileItem.innerHTML = `
        <div class="file-info">
            <div class="file-icon ${getFileIconClass(file.name)}">${fileExtension.toUpperCase()}</div>
            <div>
                <div class="file-name">${displayName}</div>
                <div class="file-size">${fileSize}</div>
            </div>
        </div>
        <div class="file-actions">
            <span class="file-status status-pending">等待上传</span>
            <button class="btn-remove" onclick="removeFile(${index})">移除</button>
        </div>
    `;

    return fileItem;
}

// 获取显示文件名（去掉UUID前缀）
function getDisplayFileName(filename) {
    // 检查是否是UUID格式的文件名（32字符的十六进制+下划线）
    const uuidRegex = /^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}_/i;

    // 如果是UUID格式，去掉UUID部分
    if (uuidRegex.test(filename)) {
        // 找到第一个下划线后的内容
        const underscoreIndex = filename.indexOf('_');
        if (underscoreIndex !== -1) {
            return filename.substring(underscoreIndex + 1);
        }
    }

    // 如果不是UUID格式，返回原文件名
    return filename;
}

// 获取文件图标类名
function getFileIconClass(filename) {
    const ext = filename.toLowerCase().split('.').pop();

    if (['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg'].includes(ext)) {
        return 'image';
    } else if (['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt'].includes(ext)) {
        return 'document';
    } else if (['xlsx', 'xls', 'csv'].includes(ext)) {
        return 'excel';
    } else if (['ppt', 'pptx', 'odp'].includes(ext)) {
        return 'presentation';
    } else if (['zip', 'rar', '7z', 'tar', 'gz'].includes(ext)) {
        return 'archive';
    } else {
        return 'other';
    }
}

// 移除文件
function removeFile(index) {
    const fileInput = document.getElementById('file-input');
    const selectedFiles = document.getElementById('selected-files');
    const fileItem = selectedFiles.querySelector(`[data-index="${index}"]`);

    if (fileItem) {
        fileItem.remove();
    }

    // 更新文件输入
    if (fileInput.files.length > 0) {
        // 创建一个新的FileList来移除文件比较复杂
        // 这里简单处理：如果移除了所有文件，隐藏文件列表
        const remainingFiles = selectedFiles.querySelectorAll('.file-item');
        if (remainingFiles.length === 0) {
            document.getElementById('file-list').style.display = 'none';
            fileInput.value = '';
        }
    }
}

// 清空文件选择
function clearFileSelection() {
    const fileInput = document.getElementById('file-input');
    const fileList = document.getElementById('file-list');

    fileInput.value = '';
    if (fileList) fileList.style.display = 'none';

    showMessage('文件选择已清空', 'info');
}

// 开始文件上传
async function startFileUpload() {
    const businessType = document.getElementById('business-type').value;
    const fileInput = document.getElementById('file-input');

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    if (fileInput.files.length === 0) {
        showMessage('请先选择要上传的文件', 'warning');
        return;
    }

    // 显示上传进度
    const uploadProgress = document.getElementById('upload-progress');
    if (uploadProgress) uploadProgress.style.display = 'block';

    // 开始上传
    await uploadFiles(businessType, fileInput.files);
}

// 修改上传文件函数，确保正确处理中文
async function uploadFiles(businessType, files) {
    const formData = new FormData();
    formData.append('business_type', businessType);

    // 添加所有文件
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    try {
        // 禁用上传按钮
        const startUploadBtn = document.getElementById('start-upload');
        if (startUploadBtn) {
            startUploadBtn.disabled = true;
            startUploadBtn.textContent = '上传中...';
        }

        // 显示上传进度
        updateUploadProgress(0, '开始上传...');

        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            updateUploadProgress(100, '上传完成');

            // 显示包含覆盖信息的消息
            showMessage(data.message, 'success');

            // 清空文件选择
            clearFileSelection();

            // 刷新文件夹信息
            await loadFolderInfo(businessType);
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        console.error('上传失败:', error);
        showMessage('上传失败: ' + error.message, 'error');
        updateUploadProgress(0, '上传失败');
    } finally {
        // 重新启用上传按钮
        const startUploadBtn = document.getElementById('start-upload');
        if (startUploadBtn) {
            startUploadBtn.disabled = false;
            startUploadBtn.textContent = '开始导入';
        }
    }
}

// 修改下载函数，添加Promise包装和错误处理
async function downloadFile(filename, originalName) {
    return new Promise((resolve, reject) => {
        console.log('下载请求:', { filename, originalName });

        const businessType = document.getElementById('business-type').value;
        console.log('当前业务类型:', businessType);

        if (!businessType) {
            reject(new Error('请先选择业务类型'));
            return;
        }

        try {
            // 对所有参数进行编码
            const encodedFilename = encodeURIComponent(filename);
            const encodedOriginalName = encodeURIComponent(originalName);
            const encodedBusinessType = encodeURIComponent(businessType);

            // 构建完整的下载URL
            const url = `/api/download?business_type=${encodedBusinessType}&filename=${encodedFilename}&original_name=${encodedOriginalName}`;
            console.log('下载URL:', url);

            // 使用更直接的方法创建下载链接
            const link = document.createElement('a');
            link.href = url;
            link.download = originalName;
            link.style.display = 'none';
            document.body.appendChild(link);

            // 添加加载和错误事件监听
            link.addEventListener('click', () => {
                setTimeout(() => {
                    // 假设下载在3秒内开始
                    resolve();
                }, 3000);
            });

            // 触发点击事件
            link.click();

            // 清理
            setTimeout(() => {
                document.body.removeChild(link);
                resolve(); // 确保即使没有事件也resolve
            }, 100);

            console.log('下载请求已发送');

        } catch (error) {
            console.error('下载失败:', error);
            reject(error);
        }
    });
}

// 更新上传进度
function updateUploadProgress(percent, message) {
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    const uploadDetails = document.getElementById('upload-details');

    if (progressFill) {
        progressFill.style.width = percent + '%';
    }
    if (progressText) {
        progressText.textContent = percent + '%';
    }
    if (uploadDetails) {
        uploadDetails.textContent = message;
    }
}

// 加载文件夹内容预览
function loadFolderContents(files) {
    const folderPreview = document.getElementById('folder-preview');
    const folderContents = document.getElementById('folder-contents');

    if (!folderPreview || !folderContents) return;

    if (files.length === 0) {
        folderPreview.style.display = 'none';
        return;
    }

    folderContents.innerHTML = '';

    files.forEach((file, index) => {
        const contentItem = createContentItem(file, index);
        folderContents.appendChild(contentItem);
    });

    folderPreview.style.display = 'block';
}

// 创建文件夹内容项 - 修改：直接使用原始文件名
function createContentItem(file, index) {
    const contentItem = document.createElement('div');
    contentItem.className = 'content-item';

    const fileSize = formatFileSize(file.file_size);
    const fileExtension = getFileExtension(file.original_name);
    // 直接使用原始文件名，不需要处理
    const displayName = file.original_name;

    // 创建下载按钮，使用事件监听器而不是内联onclick，避免文件名中特殊字符的问题
    contentItem.innerHTML = `
        <div class="content-icon ${getFileIconClass(file.original_name)}">${fileExtension.toUpperCase()}</div>
        <div class="content-info">
            <div class="content-name">${displayName}</div>
            <div class="content-meta">${fileSize} • 修改时间: ${file.modified_time}</div>
        </div>
        <div class="content-actions">
            <button class="btn-download">下载</button>
            <button class="btn-delete">删除</button>
        </div>
    `;

    // 添加事件监听器
    const downloadBtn = contentItem.querySelector('.btn-download');
    const deleteBtn = contentItem.querySelector('.btn-delete');
    
    if (downloadBtn) {
        downloadBtn.addEventListener('click', function() {
            downloadFile(file.filename, file.original_name);
        });
    }
    
    if (deleteBtn) {
        deleteBtn.addEventListener('click', function() {
            deleteFileFromServer(file.filename);
        });
    }

    return contentItem;
}


// 从服务器删除文件
async function deleteFileFromServer(filename) {
    const businessType = document.getElementById('business-type').value;

    if (!businessType) {
        showMessage('请先选择业务类型', 'warning');
        return;
    }

    if (!confirm('确定要删除这个文件吗？此操作不可恢复！')) {
        return;
    }

    try {
        const response = await fetch('/api/files/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                filename: filename,
                business_type: businessType
            })
        });

        const data = await response.json();

        if (data.success) {
            showMessage('文件删除成功', 'success');
            // 刷新文件夹信息
            await loadFolderInfo(businessType);
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        console.error('删除失败:', error);
        showMessage('删除失败: ' + error.message, 'error');
    }
}

// 工具函数：格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';

    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 工具函数：获取文件扩展名
function getFileExtension(filename) {
    return filename.split('.').pop().toLowerCase();
}

// 修改showMessage函数支持自定义显示时间
function showMessage(message, type, duration = 5000) {
    const messageArea = document.getElementById('message-area');
    if (!messageArea) return;

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    messageDiv.innerHTML = `
        <span>${message}</span>
        <button class="message-close" onclick="this.parentElement.remove()">×</button>
    `;

    messageArea.appendChild(messageDiv);

    // 自动移除消息
    setTimeout(() => {
        if (messageDiv.parentElement) {
            messageDiv.remove();
        }
    }, duration);
}

// 工具函数：显示加载状态
function showLoading(message) {
    // 这里可以添加加载动画的实现
    console.log('Loading:', message);
}

// 工具函数：隐藏加载状态
function hideLoading() {
    // 这里可以移除加载动画
    console.log('Loading completed');
}

// 全局函数，供HTML调用
window.removeFile = removeFile;
window.downloadFile = downloadFile;
window.deleteFileFromServer = deleteFileFromServer;