// app/static/js/script.js

// 菜单交互功能
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM已加载，开始初始化菜单功能');

    // 处理有子菜单的菜单项点击
    const menuItems = document.querySelectorAll('.menu-item.has-submenu');
    console.log('找到有子菜单的菜单项:', menuItems.length);

    menuItems.forEach(item => {
        item.addEventListener('click', function(e) {
            console.log('点击菜单项:', this.dataset.menu);

            // 阻止默认行为（如果有的话）
            e.preventDefault();
            e.stopPropagation();

            // 切换当前菜单项的展开状态
            this.classList.toggle('expanded');

            // 获取对应的子菜单
            const submenu = document.getElementById('submenu-' + this.dataset.menu);
            if (submenu) {
                submenu.classList.toggle('expanded');
                console.log('子菜单状态:', submenu.classList.contains('expanded') ? '展开' : '收缩');
            }

            // 关闭其他展开的菜单
            menuItems.forEach(otherItem => {
                if (otherItem !== this && otherItem.classList.contains('expanded')) {
                    otherItem.classList.remove('expanded');
                    const otherSubmenu = document.getElementById('submenu-' + otherItem.dataset.menu);
                    if (otherSubmenu) {
                        otherSubmenu.classList.remove('expanded');
                    }
                }
            });
        });
    });

    // 根据当前URL高亮菜单项
    const currentPath = window.location.pathname;
    console.log('当前路径:', currentPath);

    const menuLinks = document.querySelectorAll('.menu-item, .submenu-item');
    menuLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href && href !== '#' && currentPath.includes(href.split('/')[1])) {
            link.classList.add('active');
            console.log('高亮菜单项:', link.textContent);

            // 如果这是子菜单项，展开父菜单
            if (link.classList.contains('submenu-item')) {
                const parentMenu = link.closest('.submenu');
                if (parentMenu) {
                    const menuId = parentMenu.id.replace('submenu-', '');
                    const parentMenuItem = document.querySelector(`.menu-item[data-menu="${menuId}"]`);
                    if (parentMenuItem) {
                        parentMenuItem.classList.add('expanded');
                        parentMenu.classList.add('expanded');
                        console.log('展开父菜单:', parentMenuItem.textContent);
                    }
                }
            }
        }
    });

    // 图表时间范围按钮点击效果
    const chartButtons = document.querySelectorAll('.chart-actions button');
    chartButtons.forEach(button => {
        button.addEventListener('click', function() {
            chartButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // 搜索功能
    const searchButton = document.getElementById('search-btn');
    const searchInput = document.getElementById('search-input');

    if (searchButton && searchInput) {
        searchButton.addEventListener('click', function() {
            performSearch();
        });

        // 按回车键搜索
        searchInput.addEventListener('keypress', function(e) {
            if(e.key === 'Enter') {
                performSearch();
            }
        });

        function performSearch() {
            const query = searchInput.value.trim();
            if(query !== '') {
                // 显示加载状态
                const originalIcon = searchButton.innerHTML;
                searchButton.innerHTML = '<div class="loading"></div>';
                searchButton.disabled = true;

                // 模拟搜索请求
                fetch(`/search?q=${encodeURIComponent(query)}`)
                    .then(response => response.json())
                    .then(data => {
                        // 在实际应用中，这里会处理搜索结果
                        alert(`搜索: ${data.query}\n(此处将显示搜索结果)`);
                    })
                    .catch(error => {
                        console.error('搜索错误:', error);
                    })
                    .finally(() => {
                        // 恢复按钮状态
                        searchButton.innerHTML = originalIcon;
                        searchButton.disabled = false;
                        searchInput.value = '';
                    });
            }
        }
    }

    // 功能模块1的操作按钮
    const operationButtons = document.querySelectorAll('.view-btn, .edit-btn, .delete-btn');
    operationButtons.forEach(button => {
        button.addEventListener('click', function() {
            const operation = this.classList.contains('view-btn') ? '查看' :
                            this.classList.contains('edit-btn') ? '编辑' : '删除';
            const itemId = this.dataset.id;

            alert(`执行${operation}操作，项目ID: ${itemId}`);
        });
    });

    // 功能模块1的快速操作按钮
    const actionButtons = document.querySelectorAll('.action-btn');
    actionButtons.forEach(button => {
        button.addEventListener('click', function() {
            const action = this.dataset.action;
            const actionText = this.querySelector('span').textContent;

            alert(`执行操作: ${actionText}`);
        });
    });

    // 工具卡片按钮
    const toolButtons = document.querySelectorAll('.tool-card .btn');
    toolButtons.forEach(button => {
        button.addEventListener('click', function() {
            const toolName = this.closest('.tool-card').querySelector('h4').textContent;
            alert(`启动工具: ${toolName}`);
        });
    });

    // 报表筛选按钮
    const reportButtons = document.querySelectorAll('.report-filters button');
    reportButtons.forEach(button => {
        button.addEventListener('click', function() {
            const reportType = document.querySelector('.report-filters select').value;
            alert(`生成报表: ${reportType}`);
        });
    });

    // 添加一些辅助功能
    addKeyboardShortcuts();
    addSmoothScrolling();
});

// 添加键盘快捷键
function addKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl + K 聚焦搜索框
        if (e.ctrlKey && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.getElementById('search-input');
            if (searchInput) {
                searchInput.focus();
            }
        }

        // Esc 键清除搜索框
        if (e.key === 'Escape') {
            const searchInput = document.getElementById('search-input');
            if (searchInput && document.activeElement === searchInput) {
                searchInput.value = '';
                searchInput.blur();
            }
        }
    });
}

// 添加平滑滚动
function addSmoothScrolling() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// 添加页面加载动画
function addPageLoadAnimation() {
    const mainContent = document.querySelector('.main-content');
    if (mainContent) {
        mainContent.style.opacity = '0';
        mainContent.style.transition = 'opacity 0.3s ease-in-out';

        setTimeout(() => {
            mainContent.style.opacity = '1';
        }, 100);
    }
}

// 添加页面离开确认
function addPageLeaveConfirmation() {
    let formModified = false;

    // 监听表单修改
    document.querySelectorAll('input, select, textarea').forEach(element => {
        element.addEventListener('change', function() {
            formModified = true;
        });
    });

    // 页面离开确认
    window.addEventListener('beforeunload', function(e) {
        if (formModified) {
            const confirmationMessage = '您有未保存的更改，确定要离开吗？';
            e.returnValue = confirmationMessage;
            return confirmationMessage;
        }
    });
}

// 添加实时时间显示
function addLiveTime() {
    const timeElement = document.createElement('div');
    timeElement.id = 'live-time';
    timeElement.style.position = 'fixed';
    timeElement.style.bottom = '10px';
    timeElement.style.right = '10px';
    timeElement.style.background = 'rgba(0,0,0,0.7)';
    timeElement.style.color = 'white';
    timeElement.style.padding = '5px 10px';
    timeElement.style.borderRadius = '5px';
    timeElement.style.fontSize = '12px';
    timeElement.style.zIndex = '1000';

    document.body.appendChild(timeElement);

    function updateTime() {
        const now = new Date();
        timeElement.textContent = now.toLocaleString('zh-CN');
    }

    updateTime();
    setInterval(updateTime, 1000);
}

// 添加网络状态检测
function addNetworkStatus() {
    const statusElement = document.createElement('div');
    statusElement.id = 'network-status';
    statusElement.style.position = 'fixed';
    statusElement.style.bottom = '10px';
    statusElement.style.left = '10px';
    statusElement.style.background = 'rgba(0,0,0,0.7)';
    statusElement.style.color = 'white';
    statusElement.style.padding = '5px 10px';
    statusElement.style.borderRadius = '5px';
    statusElement.style.fontSize = '12px';
    statusElement.style.zIndex = '1000';

    document.body.appendChild(statusElement);

    function updateStatus() {
        statusElement.textContent = navigator.onLine ? '网络连接正常' : '网络连接断开';
        statusElement.style.background = navigator.onLine ? 'rgba(0,255,0,0.7)' : 'rgba(255,0,0,0.7)';
    }

    updateStatus();
    window.addEventListener('online', updateStatus);
    window.addEventListener('offline', updateStatus);
}

// 添加页面性能监控
function addPerformanceMonitor() {
    if (window.performance) {
        window.addEventListener('load', function() {
            setTimeout(function() {
                const timing = performance.timing;
                const loadTime = timing.loadEventEnd - timing.navigationStart;
                console.log(`页面加载时间: ${loadTime}ms`);

                // 可以在这里发送性能数据到服务器
            }, 0);
        });
    }
}

// 初始化所有功能
function initAll() {
    addKeyboardShortcuts();
    addSmoothScrolling();
    addPageLoadAnimation();
    // addPageLeaveConfirmation(); // 已禁用页面离开确认功能（用户要求）
    addLiveTime();
    addNetworkStatus();
    addPerformanceMonitor();
}

// 页面完全加载后执行初始化
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
} else {
    initAll();
}