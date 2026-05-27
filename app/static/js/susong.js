// 显示选中的文件名
document.getElementById('excelFile').addEventListener('change', function(e) {
    const fileNameDisplay = document.getElementById('fileNameDisplay');
    if (e.target.files.length > 0) {
        fileNameDisplay.textContent = e.target.files[0].name;
    } else {
        fileNameDisplay.textContent = '未选择文件';
    }
});

// 处理导入表单提交
document.getElementById('importForm').addEventListener('submit', function(e) {
    e.preventDefault();
    const formData = new FormData(this);
    const resultDiv = document.getElementById('importResult');
    const resultMessage = document.getElementById('resultMessage');

    fetch('/import-excel', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        resultDiv.style.display = 'block';
        if (data.status === 'success') {
            resultMessage.className = 'success';
            resultMessage.textContent = data.message;
        } else {
            resultMessage.className = 'error';
            resultMessage.textContent = '导入失败: ' + data.message;
        }
    })
    .catch(error => {
        resultDiv.style.display = 'block';
        resultMessage.className = 'error';
        resultMessage.textContent = '导入失败: 服务器错误';
    });
});

// 设置默认日期
document.addEventListener('DOMContentLoaded', function() {
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    function formatDate(date) {
        return date.toISOString().split('T')[0];
    }

    document.getElementById('startDate').value = formatDate(yesterday);
    document.getElementById('endDate').value = formatDate(today);
});