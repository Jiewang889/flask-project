// 直播时长监测页面JavaScript - 基于susong.js重构

window.addEventListener('DOMContentLoaded', function() {
    // 显示选中的文件名
    const excelFile = document.getElementById('excelFile');
    const fileNameDisplay = document.getElementById('fileNameDisplay');
    
    if (excelFile && fileNameDisplay) {
        excelFile.addEventListener('change', function(e) {
            if (e.target.files.length > 0) {
                fileNameDisplay.textContent = e.target.files[0].name;
            } else {
                fileNameDisplay.textContent = '未选择文件';
            }
        });
    }
    
    // 处理导入表单提交
    const importForm = document.getElementById('importForm');
    if (importForm) {
        importForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const fileInput = document.getElementById('excelFile');
            const resultDiv = document.getElementById('importResult');
            const resultMessage = document.getElementById('resultMessage');

            if (!fileInput.files || fileInput.files.length === 0) {
                alert('请选择要上传的Excel文件');
                return;
            }

            const file = fileInput.files[0];
            
            // 检查文件类型
            if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
                alert('请上传Excel文件(.xlsx或.xls格式)');
                return;
            }

            // 显示加载状态
            resultDiv.style.display = 'block';
            resultMessage.className = '';
            resultMessage.textContent = '正在读取文件，请稍候...';

            // 创建FormData对象直接上传文件
            const formData = new FormData();
            formData.append('excelFile', file);
            formData.append('checkDuplicate', document.getElementById('checkDuplicate')?.checked || false);
            // 添加machineId参数
            const machineIdSelect = document.getElementById('machineId');
            if (machineIdSelect) {
                formData.append('machineId', machineIdSelect.value);
                console.log('添加machineId到FormData:', machineIdSelect.value);
            }
            
            resultMessage.textContent = '正在上传并处理数据，请稍候...';

            // 发送文件到服务器
            fetch('/import-live-duration-excel', {
                method: 'POST',
                // 不要设置Content-Type，让浏览器自动设置为multipart/form-data
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                if (data.status === 'success' || data.status === 'partial') {
                    resultMessage.className = data.status === 'success' ? 'success' : 'warning';
                    // 使用新的响应格式
                    resultMessage.textContent = data.message || `数据导入完成！\n` +
                                              `总记录数: ${data.summary?.total || 0}\n` +
                                              `成功导入: ${data.summary?.success || 0}\n` +
                                              `跳过重复: ${data.summary?.skipped || 0}\n` +
                                              `失败数量: ${data.summary?.failed || 0}`;
                } else {
                    resultMessage.className = 'error';
                    resultMessage.textContent = '导入失败: ' + (data.error || data.message || '未知错误');
                }
            })
            .catch(error => {
                resultDiv.style.display = 'block';
                resultMessage.className = 'error';
                resultMessage.textContent = '导入失败: 服务器错误 - ' + error.message;
            });
        });
    }
    
    // 设置默认日期
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    function formatDate(date) {
        return date.toISOString().split('T')[0];
    }

    // 设置默认日期范围为昨天到今天
    const startDate = document.getElementById('startDate');
    const endDate = document.getElementById('endDate');
    if (startDate && endDate) {
        startDate.value = formatDate(yesterday);
        endDate.value = formatDate(today);
    }

    // 添加拖拽上传支持
    const fileUpload = document.querySelector('.file-upload');
    
    if (fileUpload) {
        fileUpload.addEventListener('dragover', function(e) {
            e.preventDefault();
            this.classList.add('drag-over');
        });
        
        fileUpload.addEventListener('dragleave', function() {
            this.classList.remove('drag-over');
        });
        
        fileUpload.addEventListener('drop', function(e) {
            e.preventDefault();
            this.classList.remove('drag-over');
            
            if (e.dataTransfer.files.length > 0) {
                const file = e.dataTransfer.files[0];
                // 检查文件类型
                if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
                    if (excelFile) {
                        excelFile.files = e.dataTransfer.files;
                        if (fileNameDisplay) {
                            fileNameDisplay.textContent = file.name;
                        }
                    }
                } else {
                    alert('请上传Excel文件(.xlsx或.xls格式)');
                }
            }
        });

        // 为文件上传区域添加样式变化
        fileUpload.addEventListener('mouseenter', function() {
            this.style.borderColor = '#3498db';
            this.style.backgroundColor = '#f0f7fb';
        });
        
        fileUpload.addEventListener('mouseleave', function() {
            if (!this.classList.contains('drag-over')) {
                this.style.borderColor = '';
                this.style.backgroundColor = '';
            }
        });
    }

    // 表单验证
    const exportForm = document.getElementById('exportForm');
    
    if (exportForm) {
        exportForm.addEventListener('submit', function(e) {
            const startTime = document.getElementById('startTime');
            const endTime = document.getElementById('endTime');
            if (startDate && endDate && startTime && endTime) {
                const startDateTime = new Date(startDate.value + 'T' + startTime.value);
                const endDateTime = new Date(endDate.value + 'T' + endTime.value);
                
                if (startDateTime > endDateTime) {
                    e.preventDefault();
                    alert('开始时间不能晚于结束时间');
                }
            }
        });
    }
});

// 添加CSS样式用于拖拽状态
window.addEventListener('load', function() {
    const style = document.createElement('style');
    style.textContent = `
        .file-upload.drag-over {
            border-color: #3498db;
            background-color: #f0f7fb;
            box-shadow: 0 0 10px rgba(52, 152, 219, 0.2);
        }
        
        /* 按钮加载状态 */
        button:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        
        /* 平滑过渡 */
        .result, .file-upload, button {
            transition: all 0.3s ease;
        }
    `;
    document.head.appendChild(style);
});