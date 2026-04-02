const socket = io();
let currentTab = 'dashboard';
let currentAgent = '';

// 切换标签
function showTab(tab) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('d-none'));
    document.querySelectorAll('.nav-link').forEach(el => el.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.remove('d-none');
    document.querySelector(`[href="#${tab}"]`).classList.add('active');
    currentTab = tab;
}

// 添加日志
function addLog(message, level = 'info', taskId = 'system') {
    const logAreas = [document.getElementById('log-area'), document.getElementById('log-area-full')];
    const time = new Date().toLocaleTimeString();
    const logText = `[${time}] ${message}`;
    
    logAreas.forEach(logArea => {
        if (!logArea) return;
        const p = document.createElement('p');
        if (level === 'error') p.style.color = '#ff4444';
        if (level === 'success') p.style.color = '#00ff00';
        if (level === 'info') p.style.color = '#00ccff';
        p.textContent = logText;
        logArea.appendChild(p);
        logArea.scrollTop = logArea.scrollHeight;
    });
}

// 打开Agent调用模态框
function openAgentModal(agentId) {
    currentAgent = agentId;
    const agentNames = {
        'boss': 'BOSS 指令官',
        'hotbot': 'Hotbot 热点猎手',
        'writer': 'Writer 文案大师',
        'editor': 'Editor 视频工匠'
    };
    document.getElementById('agentModalHeader').querySelector('.modal-title').textContent = `调用 ${agentNames[agentId]}`;
    document.getElementById('agent-message').value = '';
    document.getElementById('agent-result').classList.add('d-none');
    document.getElementById('agent-send-btn').disabled = false;
    
    // 默认指令
    const defaultMessages = {
        'boss': '发布一条全流程短视频生产任务，主题是：',
        'hotbot': '抓取当前抖音、快手、B站的Top10热门热点，分类整理：',
        'writer': '根据以下热点生成5条爆款短视频文案：',
        'editor': '根据以下文案生成竖屏短视频分镜脚本：'
    };
    document.getElementById('agent-message').placeholder = defaultMessages[agentId];
    
    const modal = new bootstrap.Modal(document.getElementById('agentModal'));
    modal.show();
}

// 发送Agent指令
function sendAgentCommand() {
    const message = document.getElementById('agent-message').value;
    if (!message) {
        alert('请输入指令内容');
        return;
    }
    
    document.getElementById('agent-send-btn').disabled = true;
    addLog(`正在调用${currentAgent}Agent...`, 'info');
    
    socket.emit('call_agent', {
        agent_id: currentAgent,
        message: message
    });
}

// 启动全流程任务
function startTask() {
    const requirements = document.getElementById('task-requirements').value;
    const style = document.getElementById('video-style').value;
    
    if (!requirements) {
        alert('请填写任务要求');
        return;
    }

    addLog('BOSS收到指令，启动全流程内容生产工作流...', 'success');
    socket.emit('start_task', { requirements: requirements, style: style });
}

// 添加账号
function addAccount() {
    const platform = document.getElementById('account-platform').value;
    const name = document.getElementById('account-name').value;
    const token = document.getElementById('account-token').value;

    if (!name || !token) {
        alert('请填写完整信息');
        return;
    }

    fetch('/api/accounts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ platform, name, token })
    }).then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('账号添加成功');
            bootstrap.Modal.getInstance(document.getElementById('addAccountModal')).hide();
            refreshAccounts();
            addLog(`成功添加${platform}账号：${name}`, 'success');
        } else {
            alert('添加失败：' + data.error);
        }
    });
}

// 刷新任务列表
function refreshTasks() {
    fetch('/api/tasks')
        .then(res => res.json())
        .then(tasks => {
            const list = document.getElementById('tasks-list');
            if (tasks.length === 0) {
                list.innerHTML = '<tr><td colspan="7" class="text-center text-muted">暂无任务</td></tr>';
                return;
            }
            
            list.innerHTML = tasks.map(task => `
                <tr>
                    <td>${task.id}</td>
                    <td>${new Date(task.created_at).toLocaleString()}</td>
                    <td><span class="status-badge status-${task.status}">${task.status === 'running' ? '运行中' : task.status === 'completed' ? '已完成' : '失败'}</span></td>
                    <td>${task.hotspots ? '<button class="btn btn-sm btn-outline-primary" onclick="showDetail(\'热点\', task.hotspots)">查看</button>' : '-'}</td>
                    <td>${task.copy ? '<button class="btn btn-sm btn-outline-primary" onclick="showDetail(\'文案\', task.copy)">查看</button>' : '-'}</td>
                    <td>${task.video ? '<button class="btn btn-sm btn-outline-success" onclick="downloadVideo(task.video)">下载</button>' : '-'}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-danger" onclick="deleteTask('${task.id}')">删除</button>
                    </td>
                </tr>
            `).join('');
        });
}

// 刷新账号列表
function refreshAccounts() {
    fetch('/api/accounts')
        .then(res => res.json())
        .then(accounts => {
            const list = document.getElementById('accounts-list');
            if (accounts.length === 0) {
                list.innerHTML = '<tr><td colspan="5" class="text-center text-muted">暂无账号</td></tr>';
                return;
            }
            
            list.innerHTML = accounts.map(account => `
                <tr>
                    <td><span class="badge bg-${account.platform === 'douyin' ? 'dark' : account.platform === 'kuaishou' ? 'success' : 'primary'}">${account.platform === 'douyin' ? '抖音' : account.platform === 'kuaishou' ? '快手' : account.platform === 'bilibili' ? 'B站' : '小红书'}</span></td>
                    <td>${account.name}</td>
                    <td><span class="status-badge status-completed">已授权</span></td>
                    <td>${new Date(account.created_at).toLocaleString()}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary" onclick="editAccount(${account.id})">编辑</button>
                        <button class="btn btn-sm btn-outline-danger" onclick="deleteAccount(${account.id})">删除</button>
                    </td>
                </tr>
            `).join('');
        });
}

// 显示详情
function showDetail(title, content) {
    const modal = new bootstrap.Modal(document.createElement('div'));
    modal._element.innerHTML = `
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">${title}详情</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <pre style="white-space: pre-wrap;">${content}</pre>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(modal._element);
    modal.show();
}

// 下载视频
function downloadVideo(path) {
    window.open('/' + path, '_blank');
}

// Socket事件监听
socket.on('connect', () => {
    addLog('WebSocket连接成功，系统就绪', 'success');
});

socket.on('disconnect', () => {
    addLog('WebSocket断开连接，正在重连...', 'error');
});

socket.on('log', (data) => {
    addLog(data.message, data.level, data.task_id);
});

socket.on('agent_call_result', (data) => {
    document.getElementById('agent-result-content').textContent = data.result;
    document.getElementById('agent-result').classList.remove('d-none');
    document.getElementById('agent-send-btn').disabled = false;
    addLog(`${data.agent_id}Agent返回结果`, 'success');
});

socket.on('agent_call_error', (data) => {
    document.getElementById('agent-result-content').innerHTML = `<span class="text-danger">调用失败：${data.error}</span>`;
    document.getElementById('agent-result').classList.remove('d-none');
    document.getElementById('agent-send-btn').disabled = false;
    addLog(`${data.agent_id}Agent调用失败：${data.error}`, 'error');
});

socket.on('task_start', (task) => {
    addLog(`任务${task.id}开始执行`, 'info');
    refreshTasks();
});

socket.on('task_complete', (task) => {
    addLog(`任务${task.id}执行完成`, 'success');
    refreshTasks();
    
    // 弹出完成提示
    const toast = document.createElement('div');
    toast.className = 'toast align-items-center text-bg-success border-0 position-fixed bottom-0 end-0 m-3';
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ✅ 任务执行完成！视频已经生成。
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    document.body.appendChild(toast);
    new bootstrap.Toast(toast).show();
});

socket.on('task_failed', (task) => {
    addLog(`任务${task.id}执行失败：${task.error}`, 'error');
    refreshTasks();
});

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    refreshTasks();
    refreshAccounts();
});
