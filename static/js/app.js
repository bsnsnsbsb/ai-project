// 短视频运营中心 - 前端逻辑

// Socket.IO 连接
const socket = io();

socket.on('connected', () => {
    console.log('[Socket] 已连接');
});

// 后端定时任务更新热点后，自动刷新当前页面数据
socket.on('hotspot_update', (data) => {
    console.log('[Socket] 热点已更新:', data);
    if (currentPage === 'dashboard') {
        loadHotspotPreview();
    } else if (currentPage === 'hotspots') {
        loadHotspots();
    }
    showToast('热点已更新', `已获取最新热点数据`);
});

// 状态
let currentPage = 'dashboard';
let accounts = [];
let currentAccount = null;
let trendChart = null;

// 页面切换
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        const page = item.dataset.page;
        switchPage(page);
    });
});

function switchPage(page) {
    currentPage = page;
    
    // 更新导航
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    document.querySelector(`[data-page="${page}"]`).classList.add('active');
    
    // 更新页面
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.getElementById(`page-${page}`).classList.add('active');
    
    // 更新标题
    const titles = {
        'dashboard': '数据看板',
        'hotspots': '热点中心',
        'create': '内容创作',
        'accounts': '账号管理',
        'history': '历史记录',
        'settings': '系统设置'
    };
    document.getElementById('page-title').textContent = titles[page] || page;
    
    // 加载数据
    loadPageData(page);
}

function loadPageData(page) {
    switch(page) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'hotspots':
            loadHotspots();
            break;
        case 'accounts':
            loadAccounts();
            break;
        case 'history':
            loadHistory();
            break;
        case 'create':
            loadQuickTopics();
            break;
        case 'settings':
            loadAIProviders();
            break;
    }
}

// 加载看板
async function loadDashboard() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        document.getElementById('stat-videos').textContent = data.total_videos || 0;
        document.getElementById('stat-views').textContent = formatNumber(data.total_views || 0);
        document.getElementById('stat-likes').textContent = formatNumber(data.total_likes || 0);
        document.getElementById('stat-hotspots').textContent = data.hotspot_count || 0;
        
        // 渲染图表
        renderTrendChart(data.trend || {});
        
        // 加载热点预览
        loadHotspotPreview();
    } catch (e) {
        console.error('加载看板失败:', e);
    }
}

// 渲染趋势图表
function renderTrendChart(data) {
    const ctx = document.getElementById('trend-chart').getContext('2d');
    
    if (trendChart) {
        trendChart.destroy();
    }
    
    const labels = Object.keys(data).sort();
    const videosData = labels.map(d => data[d]?.videos || 0);
    const viewsData = labels.map(d => data[d]?.views || 0);
    
    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels.map(d => d.slice(5)), // 只显示月-日
            datasets: [
                {
                    label: '视频数',
                    data: videosData,
                    borderColor: '#ff4757',
                    backgroundColor: 'rgba(255, 71, 87, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: '播放量',
                    data: viewsData,
                    borderColor: '#3498db',
                    backgroundColor: 'rgba(52, 152, 219, 0.1)',
                    tension: 0.4,
                    fill: true,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#888' }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#888' }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#888' }
                },
                y1: {
                    position: 'right',
                    grid: { display: false },
                    ticks: { color: '#888' }
                }
            }
        }
    });
}

// 加载热点预览
async function loadHotspotPreview() {
    try {
        const response = await fetch('/api/hotspots?limit=10&_t=' + Date.now());
        const hotspots = await response.json();
        
        const container = document.getElementById('hotspot-preview');
        container.innerHTML = hotspots.map((h, i) => `
            <li class="hotspot-item" onclick="useHotspot('${escapeHtml(h.title)}')">
                <div class="hotspot-item-left">
                    <span class="hotspot-rank ${i < 3 ? 'top-' + (i+1) : ''}">${i+1}</span>
                    <span class="hotspot-item-title">${escapeHtml(h.title)}</span>
                </div>
                <span class="hotspot-item-heat">
                    <i class="bi bi-fire"></i>
                    ${formatNumber(h.hot_value)}
                </span>
            </li>
        `).join('');
    } catch (e) {
        console.error('加载热点失败:', e);
    }
}

// 加载热点列表
async function loadHotspots() {
    const platform = document.getElementById('platform-filter').value;
    const url = `/api/hotspots${platform ? '?platform=' + platform : ''}` + (platform ? '&' : '?') + '_t=' + Date.now();
    
    try {
        const response = await fetch(url);
        const hotspots = await response.json();
        
        const container = document.getElementById('hotspot-table');
        container.innerHTML = hotspots.map((h, i) => `
            <tr>
                <td>
                    <span class="hotspot-rank ${i < 3 ? 'top-' + (i+1) : ''}">${i+1}</span>
                </td>
                <td>
                    <a href="${h.url || '#'}" target="_blank" class="hotspot-title-link">
                        <span class="hotspot-title">${escapeHtml(h.title)}</span>
                        ${i < 3 ? '<span class="hotspot-badge hot">🔥 热</span>' : ''}
                    </a>
                </td>
                <td>
                    <span class="platform-badge platform-${(h.platform || 'weibo').toLowerCase()}">${getPlatformIcon(h.platform)} ${h.platform}</span>
                </td>
                <td>
                    <span class="hotspot-heat">
                        <i class="bi bi-fire"></i>
                        ${formatNumber(h.hot_value)}
                    </span>
                </td>
                <td>
                    <span class="trend-badge trend-${h.trend || 'stable'}">
                        <i class="bi bi-arrow-${h.trend === 'up' ? 'up' : h.trend === 'down' ? 'down' : 'right'}"></i>
                        ${h.trend === 'up' ? '飙升' : h.trend === 'down' ? '下降' : '稳定'}
                    </span>
                </td>
                <td>
                    <div class="action-buttons">
                        <button class="btn btn-action btn-create" onclick="useHotspot('${escapeHtml(h.title)}')" title="创作内容">
                            <i class="bi bi-pencil-square"></i>
                        </button>
                        <button class="btn btn-action btn-analyze" onclick="analyzeHotspot('${escapeHtml(h.title)}')" title="分析热点">
                            <i class="bi bi-graph-up"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('加载热点失败:', e);
    }
}

// 获取平台图标
function getPlatformIcon(platform) {
    const icons = {
        '微博': '📱',
        '抖音': '🎵',
        '知乎': '💡',
        'B站': '📺',
        '快手': '⚡',
        '小红书': '📕'
    };
    return icons[platform] || '📱';
}

// 刷新热点
async function refreshHotspots() {
    showToast('刷新中...', '正在获取最新热点数据');
    
    try {
        const response = await fetch('/api/hotspots/refresh', { method: 'POST' });
        const data = await response.json();
        
        showToast('刷新成功', `获取了 ${data.count} 条热点`);
        
        if (currentPage === 'dashboard') {
            loadHotspotPreview();
        } else if (currentPage === 'hotspots') {
            loadHotspots();
        }
    } catch (e) {
        showToast('刷新失败', '请稍后重试');
    }
}

// 使用热点
function useHotspot(title) {
    switchPage('create');
    document.getElementById('topic-input').value = title;
}

// 分析热点
async function analyzeHotspot(title) {
    showToast('分析中...', `正在分析: ${title}`);
    
    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title })
        });
        
        const data = await response.json();
        
        // 显示分析结果
        alert(`热点分析:\n${data.analysis}\n\n推荐创作角度:\n${data.creative_angles?.join('\n')}`);
    } catch (e) {
        showToast('分析失败', '请稍后重试');
    }
}

// 快速选题
async function loadQuickTopics() {
    try {
        const response = await fetch('/api/hotspots?limit=10');
        const hotspots = await response.json();
        
        const container = document.getElementById('quick-topics');
        container.innerHTML = hotspots.map(h => `
            <li onclick="useHotspot('${escapeHtml(h.title)}')">
                <span>${escapeHtml(h.title)}</span>
                <span class="platform-tag">${h.platform}</span>
            </li>
        `).join('');
    } catch (e) {
        console.error('加载选题失败:', e);
    }
}

// 一键生成视频（完整工作流）
async function runFullWorkflow(topic, platform, style) {
    console.log('=== runFullWorkflow 开始 ===');
    console.log('参数:', { topic, platform, style });
    
    showToast('BOSS 调度中...', '正在启动多Agent协作流程，预计需要1-3分钟');
    
    // 显示加载状态
    document.getElementById('create-result').style.display = 'block';
    document.getElementById('result-content').innerHTML = `
        <div class="workflow-loading">
            <div class="loading-spinner"></div>
            <div class="loading-text">正在处理中，请稍候...</div>
            <div class="loading-steps">
                <div class="loading-step" id="step-hotbot">
                    <span class="step-icon">🔥</span>
                    <span class="step-name">热点挖掘</span>
                    <span class="step-status">处理中...</span>
                </div>
                <div class="loading-step" id="step-writer">
                    <span class="step-icon">✍️</span>
                    <span class="step-name">文案创作</span>
                    <span class="step-status">等待中...</span>
                </div>
                <div class="loading-step" id="step-editor">
                    <span class="step-icon">🎬</span>
                    <span class="step-name">视频生成</span>
                    <span class="step-status">等待中...</span>
                </div>
            </div>
            <div class="loading-tip">💡 AI生成需要时间，请耐心等待，不要关闭页面</div>
            <div class="loading-progress" id="loading-progress">已用时: 0秒</div>
        </div>
    `;
    
    // 显示计时器
    let elapsed = 0;
    const timerInterval = setInterval(() => {
        elapsed++;
        const progressEl = document.getElementById('loading-progress');
        if (progressEl) {
            progressEl.textContent = `已用时: ${elapsed}秒`;
        }
    }, 1000);
    
    const requestBody = JSON.stringify({ topic, platform, style });
    console.log('请求体:', requestBody);
    
    // 使用 AbortController 设置5分钟超时
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5 * 60 * 1000);
    
    try {
        console.log('发送请求到 /api/workflow/quick ...');
        const response = await fetch('/api/workflow/quick', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: requestBody,
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        clearInterval(timerInterval);
        
        console.log('响应状态:', response.status);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        // 更新状态
        document.querySelector('#step-hotbot .step-status').textContent = '✓ 完成';
        document.querySelector('#step-hotbot .step-status').style.color = '#34d399';
        document.querySelector('#step-writer .step-status').textContent = '✓ 完成';
        document.querySelector('#step-writer .step-status').style.color = '#34d399';
        document.querySelector('#step-editor .step-status').textContent = '✓ 完成';
        document.querySelector('#step-editor .step-status').style.color = '#34d399';
        
        const result = await response.json();
        console.log('响应结果:', result);
        
        if (result.error) {
            showToast('执行失败', result.error);
            document.getElementById('result-content').innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle"></i> ${result.error}
                </div>
            `;
            return null;
        }
        
        // 显示完整结果
        displayWorkflowResult(result);
        return result;
    } catch (e) {
        clearTimeout(timeoutId);
        clearInterval(timerInterval);
        
        let errorMsg = e.message;
        if (e.name === 'AbortError') {
            errorMsg = '请求超时（超过5分钟），请稍后重试';
        }
        
        showToast('执行失败', errorMsg);
        console.error('请求错误:', e);
        document.getElementById('result-content').innerHTML = `
            <div class="alert alert-danger">
                <i class="bi bi-exclamation-triangle"></i> ${errorMsg}
                <br><small>请检查网络连接后重试</small>
            </div>
        `;
        return null;
    }
}

// 显示工作流结果
function displayWorkflowResult(result) {
    document.getElementById('create-result').style.display = 'block';
    
    let html = '<div class="workflow-result">';
    
    // 任务ID
    html += `<div class="alert alert-info"><strong>任务ID:</strong> ${result.task_id}</div>`;
    
    // 热点结果
    if (result.results?.hotspots) {
        const hs = result.results.hotspots;
        html += `
            <div class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <span><i class="bi bi-fire"></i> Hotbot 热点挖掘</span>
                    <span class="badge bg-success">完成</span>
                </div>
                <div class="card-body">
                    <p>发现 ${hs.count} 个热点</p>
                    <ul class="list-group list-group-flush">
                        ${hs.top_3?.map((h, i) => `
                            <li class="list-group-item bg-transparent">
                                <span class="badge bg-primary me-2">${i+1}</span>
                                ${escapeHtml(h.title)}
                                <small class="text-muted ms-2">潜力分: ${h.potential_score}</small>
                            </li>
                        `).join('') || ''}
                    </ul>
                </div>
            </div>
        `;
    }
    
    // 文案结果 - 可编辑
    if (result.results?.content) {
        const ct = result.results.content;
        html += `
            <div class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <span><i class="bi bi-pencil-square"></i> Writer 文案创作</span>
                    <span class="badge bg-success">完成</span>
                </div>
                <div class="card-body">
                    <div class="mb-3">
                        <label class="form-label">标题（可编辑）</label>
                        <input type="text" class="form-control" id="edit-title" value="${escapeHtml(ct.recommended_title || ct.title || '')}">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">文案内容（可编辑）</label>
                        <textarea class="form-control" id="edit-script" rows="8" style="font-family: monospace;">${escapeHtml(ct.best_script || ct.script || '')}</textarea>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">标签</label>
                        <div id="edit-tags">
                            ${ct.hashtags?.map(t => `<span class="badge bg-secondary me-1" onclick="this.remove()">${escapeHtml(t)} <i class="bi bi-x"></i></span>`).join('') || ''}
                        </div>
                        <input type="text" class="form-control form-control-sm mt-2" id="new-tag" placeholder="输入新标签，回车添加">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">修改意见</label>
                        <textarea class="form-control" id="feedback-input" rows="2" placeholder="告诉 AI 需要改进的地方..."></textarea>
                    </div>
                    <div class="d-flex gap-2">
                        <button class="btn btn-warning" onclick="regenerateContent('${result.task_id}')">
                            <i class="bi bi-arrow-clockwise"></i> 重新生成
                        </button>
                        <button class="btn btn-outline-light" onclick="copyEditedContent()">
                            <i class="bi bi-clipboard"></i> 复制修改后内容
                        </button>
                    </div>
                </div>
            </div>
        `;
    }
    
    // 视频结果
    if (result.results?.video) {
        const vd = result.results.video;
        html += `
            <div class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <span><i class="bi bi-camera-video"></i> Editor 视频方案</span>
                    <span class="badge bg-success">完成</span>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6">
                            <p><strong>视频类型:</strong> ${vd.video_type}</p>
                            <p><strong>目标平台:</strong> ${vd.platform}</p>
                            <p><strong>预估时长:</strong> ${vd.estimated_duration}</p>
                        </div>
                        <div class="col-md-6">
                            <p><strong>分镜数:</strong> ${vd.scene_count}</p>
                            <p><strong>素材数:</strong> ${vd.materials_count}</p>
                        </div>
                    </div>
                    <div class="mt-3">
                        <h6>最佳发布时间</h6>
                        <p class="text-muted">${vd.publish_config?.best_publish_times?.join(', ') || '12:00-14:00, 18:00-20:00'}</p>
                    </div>
                </div>
            </div>
        `;
    }
    
    // 操作按钮
    html += `
        <div class="d-flex gap-2 mt-3">
            <button class="btn btn-primary" onclick="copyContent()">
                <i class="bi bi-clipboard"></i> 复制文案
            </button>
            <button class="btn btn-success" onclick="publishTask('${result.task_id}')">
                <i class="bi bi-upload"></i> 发布视频
            </button>
            <button class="btn btn-outline-light" onclick="viewTaskDetail('${result.task_id}')">
                <i class="bi bi-eye"></i> 查看详情
            </button>
        </div>
    `;
    
    html += '</div>';
    
    document.getElementById('result-content').innerHTML = html;
    showToast('执行完成', '多Agent协作完成');
    
    // 绑定新标签输入事件
    document.getElementById('new-tag')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            const tag = e.target.value.trim();
            if (tag) {
                document.getElementById('edit-tags').innerHTML += `<span class="badge bg-secondary me-1">${escapeHtml(tag)} <i class="bi bi-x" onclick="this.parentElement.remove()"></i></span>`;
                e.target.value = '';
            }
        }
    });
}

// 重新生成内容（带反馈）
async function regenerateContent(taskId) {
    const feedback = document.getElementById('feedback-input')?.value || '';
    const title = document.getElementById('edit-title')?.value || '';
    const script = document.getElementById('edit-script')?.value || '';
    
    showToast('重新生成中...', 'AI 正在根据您的反馈优化内容');
    
    try {
        const response = await fetch('/api/workflow/quick', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                topic: title,
                platform: document.getElementById('platform-select').value,
                style: document.getElementById('style-select').value,
                feedback: feedback,
                previous_content: { title, script }
            })
        });
        
        const result = await response.json();
        
        if (result.error) {
            showToast('生成失败', result.error);
            return;
        }
        
        displayWorkflowResult(result);
        showToast('重新生成完成', '内容已优化');
    } catch (e) {
        showToast('生成失败', '请稍后重试');
    }
}

// 复制修改后的内容
function copyEditedContent() {
    const title = document.getElementById('edit-title')?.value || '';
    const script = document.getElementById('edit-script')?.value || '';
    const content = `${title}\n\n${script}`;
    
    navigator.clipboard.writeText(content);
    showToast('已复制', '修改后的内容已复制到剪贴板');
}

// 发布视频
async function publishTask(taskId) {
    if (!currentAccount) {
        showToast('请选择账号', '需要先选择发布账号');
        return;
    }
    
    showToast('发布中...', '正在发布视频到账号');
    
    try {
        const response = await fetch(`/api/publish/${taskId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ account_id: currentAccount.id })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            showToast('发布成功', result.message);
        } else {
            showToast('发布失败', result.message);
        }
    } catch (e) {
        showToast('发布失败', '请稍后重试');
    }
}

// 查看任务详情
async function viewTaskDetail(taskId) {
    try {
        const response = await fetch(`/api/tasks/${taskId}`);
        const task = await response.json();
        
        if (task.error) {
            showToast('获取失败', '任务不存在');
            return;
        }
        
        // 显示详情模态框
        alert(`任务详情:\n${JSON.stringify(task, null, 2)}`);
    } catch (e) {
        showToast('获取失败', '请稍后重试');
    }
}

// 内容创作表单
document.getElementById('create-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const topic = document.getElementById('topic-input').value;
    if (!topic) {
        showToast('请输入主题', '需要提供创作主题');
        return;
    }
    
    const platform = document.getElementById('platform-select').value;
    const style = document.getElementById('style-select').value;
    const length = document.getElementById('length-select').value;
    
    console.log('=== 开始生成 ===');
    console.log('主题:', topic);
    console.log('平台:', platform);
    console.log('风格:', style);
    
    // 判断是否需要完整工作流
    const useWorkflow = true; // 默认使用完整工作流
    
    if (useWorkflow) {
        // 使用 BOSS Agent 完整工作流
        console.log('调用 runFullWorkflow...');
        await runFullWorkflow(topic, platform, style);
    } else {
        // 仅生成文案
        showToast('生成中...', 'AI 正在创作内容...');
        
        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic, platform, style, length })
            });
            
            const data = await response.json();
            
            // 显示结果
            document.getElementById('create-result').style.display = 'block';
            document.getElementById('result-content').innerHTML = `
                <div class="mb-3">
                    <h5>${escapeHtml(data.title)}</h5>
                    <small class="text-muted">预计时长: ${data.duration_estimate || '30-60秒'}</small>
                </div>
                <div class="mb-3">
                    <pre class="bg-dark p-3 rounded" style="white-space: pre-wrap;">${escapeHtml(data.script)}</pre>
                </div>
                <div class="mb-3">
                    ${data.tags?.map(t => `<span class="badge bg-secondary me-1">#${escapeHtml(t)}</span>`).join('') || ''}
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-primary btn-sm" onclick="copyContent()">
                        <i class="bi bi-clipboard"></i> 复制内容
                    </button>
                    <button class="btn btn-outline-light btn-sm" onclick="optimizeContent()">
                        <i class="bi bi-magic"></i> 优化
                    </button>
                </div>
            `;
            
            showToast('生成完成', '内容已生成');
        } catch (e) {
            showToast('生成失败', '请检查 AI 配置');
        }
    }
});

// 生成标题备选
document.getElementById('generate-titles-btn').addEventListener('click', async () => {
    const topic = document.getElementById('topic-input').value;
    if (!topic) {
        showToast('请输入主题', '需要提供创作主题');
        return;
    }
    
    const platform = document.getElementById('platform-select').value;
    
    try {
        const response = await fetch('/api/generate/titles', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic, platform })
        });
        
        const titles = await response.json();
        
        document.getElementById('create-result').style.display = 'block';
        document.getElementById('result-content').innerHTML = `
            <h5>推荐标题</h5>
            <ul class="list-group list-group-flush">
                ${titles.map((t, i) => `
                    <li class="list-group-item bg-transparent d-flex justify-content-between">
                        <span>${i+1}. ${escapeHtml(t)}</span>
                        <button class="btn btn-sm btn-outline-light" onclick="useTitle('${escapeHtml(t)}')">使用</button>
                    </li>
                `).join('')}
            </ul>
        `;
    } catch (e) {
        showToast('生成失败', '请稍后重试');
    }
});

// 账号管理
async function loadAccounts() {
    try {
        const response = await fetch('/api/accounts');
        accounts = await response.json();
        
        // 更新顶部账号选择器
        const accountList = document.getElementById('account-list');
        accountList.innerHTML = accounts.map(a => `
            <li>
                <a class="dropdown-item" href="#" onclick="selectAccount(${a.id})">
                    ${a.name} <small class="text-muted">(${a.platform})</small>
                    ${a.is_default ? '<i class="bi bi-star-fill text-warning"></i>' : ''}
                </a>
            </li>
        `).join('');
        
        // 更新账号网格
        const grid = document.getElementById('accounts-grid');
        grid.innerHTML = accounts.map(a => `
            <div class="col-md-4">
                <div class="account-card ${a.is_default ? 'default' : ''}">
                    <div class="d-flex justify-content-between align-items-start">
                        <div class="account-avatar">
                            <i class="bi bi-person"></i>
                        </div>
                        <div class="dropdown">
                            <button class="btn btn-link text-white p-0" data-bs-toggle="dropdown">
                                <i class="bi bi-three-dots-vertical"></i>
                            </button>
                            <ul class="dropdown-menu dropdown-menu-end">
                                <li><a class="dropdown-item" href="#" onclick="setDefaultAccount(${a.id})">设为默认</a></li>
                                <li><a class="dropdown-item text-danger" href="#" onclick="deleteAccount(${a.id})">删除</a></li>
                            </ul>
                        </div>
                    </div>
                    <h5>${escapeHtml(a.name)}</h5>
                    <p class="text-muted mb-0">${a.platform}</p>
                    <div class="account-stats">
                        <span><i class="bi bi-people"></i> ${formatNumber(a.followers)} 粉丝</span>
                        <span><i class="bi bi-play-circle"></i> ${a.stats?.total_videos || 0} 视频</span>
                    </div>
                </div>
            </div>
        `).join('');
        
        // 更新当前账号显示
        const defaultAcc = accounts.find(a => a.is_default);
        if (defaultAcc) {
            document.getElementById('current-account').textContent = defaultAcc.name;
            currentAccount = defaultAcc;
        }
    } catch (e) {
        console.error('加载账号失败:', e);
    }
}

async function saveAccount() {
    const form = document.getElementById('account-form');
    const formData = new FormData(form);
    
    const data = {
        name: formData.get('name'),
        platform: formData.get('platform'),
        followers: parseInt(formData.get('followers')) || 0,
        description: formData.get('description'),
        is_default: document.getElementById('is_default').checked
    };
    
    try {
        await fetch('/api/accounts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        bootstrap.Modal.getInstance(document.getElementById('account-modal')).hide();
        form.reset();
        loadAccounts();
        showToast('保存成功', '账号已添加');
    } catch (e) {
        showToast('保存失败', '请稍后重试');
    }
}

async function setDefaultAccount(id) {
    try {
        await fetch(`/api/accounts/${id}/default`, { method: 'POST' });
        loadAccounts();
    } catch (e) {
        showToast('设置失败', '请稍后重试');
    }
}

async function deleteAccount(id) {
    if (!confirm('确定要删除这个账号吗？')) return;
    
    try {
        await fetch(`/api/accounts/${id}`, { method: 'DELETE' });
        loadAccounts();
        showToast('删除成功', '账号已删除');
    } catch (e) {
        showToast('删除失败', '请稍后重试');
    }
}

// 历史记录
async function loadHistory() {
    try {
        const response = await fetch('/api/tasks');
        const tasks = await response.json();
        
        const container = document.getElementById('history-table');
        if (!tasks || tasks.length === 0) {
            container.innerHTML = '<tr><td colspan="5" class="text-center text-muted">暂无历史记录</td></tr>';
            return;
        }
        
        container.innerHTML = tasks.map(t => `
            <tr>
                <td><code>${t.id || '-'}</code></td>
                <td>${escapeHtml(t.instruction?.slice(0, 50) || '无')}...</td>
                <td><span class="badge bg-${t.status === 'completed' ? 'success' : t.status === 'processing' ? 'warning' : 'secondary'}">${t.status || 'unknown'}</span></td>
                <td>${t.created_at ? new Date(t.created_at).toLocaleString() : '-'}</td>
                <td>
                    <button class="btn btn-sm btn-outline-light" onclick="viewTaskDetail('${t.id}')">
                        <i class="bi bi-eye"></i> 详情
                    </button>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('加载历史失败:', e);
        document.getElementById('history-table').innerHTML = '<tr><td colspan="5" class="text-center text-danger">加载失败</td></tr>';
    }
}

// 查看任务详情（显示完整对话）
async function viewTaskDetail(taskId) {
    try {
        const response = await fetch(`/api/tasks/${taskId}`);
        const task = await response.json();
        
        if (task.error) {
            showToast('获取失败', '任务不存在');
            return;
        }
        
        // 创建详情模态框
        const modalHtml = `
            <div class="modal fade" id="task-detail-modal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content bg-dark text-white">
                        <div class="modal-header">
                            <h5 class="modal-title">任务详情 - ${taskId}</h5>
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body" style="max-height: 70vh; overflow-y: auto;">
                            ${renderTaskDetail(task)}
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
                            <button type="button" class="btn btn-primary" onclick="retryTask('${taskId}')">
                                <i class="bi bi-arrow-clockwise"></i> 重新执行
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // 移除旧模态框
        document.getElementById('task-detail-modal')?.remove();
        
        // 添加新模态框
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // 显示模态框
        new bootstrap.Modal(document.getElementById('task-detail-modal')).show();
    } catch (e) {
        showToast('获取失败', '请稍后重试');
    }
}

// 渲染任务详情
function renderTaskDetail(task) {
    let html = '';
    
    // 基本信息
    html += `
        <div class="mb-3">
            <h6><i class="bi bi-info-circle"></i> 基本信息</h6>
            <div class="row">
                <div class="col-md-6"><strong>状态:</strong> <span class="badge bg-${task.status === 'completed' ? 'success' : 'warning'}">${task.status}</span></div>
                <div class="col-md-6"><strong>创建时间:</strong> ${task.created_at || '-'}</div>
            </div>
        </div>
    `;
    
    // 用户指令
    if (task.instruction) {
        html += `
            <div class="mb-3">
                <h6><i class="bi bi-chat-dots"></i> 用户指令</h6>
                <div class="alert alert-primary">${escapeHtml(task.instruction)}</div>
            </div>
        `;
    }
    
    // Agent 执行过程
    if (task.steps && task.steps.length > 0) {
        html += `<div class="mb-3"><h6><i class="bi bi-robot"></i> Agent 执行过程</h6>`;
        task.steps.forEach((step, i) => {
            html += `
                <div class="card mb-2">
                    <div class="card-header d-flex justify-content-between">
                        <span><i class="bi bi-${getAgentIcon(step.agent)}"></i> ${step.agent || 'Agent'}</span>
                        <span class="badge bg-secondary">${step.status || 'done'}</span>
                    </div>
                    <div class="card-body">
                        ${step.output ? `<pre class="bg-black p-2 rounded" style="white-space: pre-wrap; max-height: 200px; overflow-y: auto;">${escapeHtml(JSON.stringify(step.output, null, 2))}</pre>` : '<p class="text-muted">无输出</p>'}
                    </div>
                </div>
            `;
        });
        html += `</div>`;
    }
    
    // 最终结果
    if (task.result) {
        html += `
            <div class="mb-3">
                <h6><i class="bi bi-check-circle"></i> 最终结果</h6>
                <div class="card">
                    <div class="card-body">
                        ${renderTaskResult(task.result)}
                    </div>
                </div>
            </div>
        `;
    }
    
    return html;
}

// 渲染任务结果
function renderTaskResult(result) {
    if (typeof result === 'string') {
        return `<pre class="bg-black p-2 rounded" style="white-space: pre-wrap;">${escapeHtml(result)}</pre>`;
    }
    
    let html = '';
    
    // 文案结果
    if (result.title || result.script) {
        html += `
            <div class="mb-3">
                <h6 class="text-primary">📝 文案</h6>
                <h5>${escapeHtml(result.title || '')}</h5>
                <pre class="bg-black p-2 rounded" style="white-space: pre-wrap; max-height: 300px; overflow-y: auto;">${escapeHtml(result.script || result.content || '')}</pre>
                ${result.tags ? `<div>${result.tags.map(t => `<span class="badge bg-secondary me-1">#${escapeHtml(t)}</span>`).join('')}</div>` : ''}
            </div>
        `;
    }
    
    // 视频方案
    if (result.video_plan || result.video_type) {
        const vp = result.video_plan || result;
        html += `
            <div class="mb-3">
                <h6 class="text-success">🎬 视频方案</h6>
                <p><strong>类型:</strong> ${vp.video_type || '-'}</p>
                <p><strong>时长:</strong> ${vp.estimated_duration || vp.duration_estimate || '-'}</p>
                ${vp.scenes ? `<pre class="bg-black p-2 rounded" style="white-space: pre-wrap; max-height: 200px; overflow-y: auto;">${escapeHtml(JSON.stringify(vp.scenes, null, 2))}</pre>` : ''}
            </div>
        `;
    }
    
    // 完整结果（如果没有解析出结构）
    if (!html) {
        html = `<pre class="bg-black p-2 rounded" style="white-space: pre-wrap; max-height: 400px; overflow-y: auto;">${escapeHtml(JSON.stringify(result, null, 2))}</pre>`;
    }
    
    return html;
}

// 获取 Agent 图标
function getAgentIcon(agent) {
    const icons = {
        'boss': 'crown',
        'hotbot': 'fire',
        'writer': 'pencil-square',
        'editor': 'camera-video'
    };
    return icons[agent?.toLowerCase()] || 'robot';
}

// 重新执行任务
async function retryTask(taskId) {
    showToast('重新执行', '正在重新执行任务...');
    // TODO: 实现重新执行逻辑
}

// Socket 事件
socket.on('task_update', (data) => {
    console.log('Task update:', data);
    showToast('任务更新', data.message);
});

socket.on('hotspot_update', (data) => {
    console.log('Hotspot update:', data);
    if (currentPage === 'dashboard') {
        loadHotspotPreview();
    }
});

// 工具函数
function formatNumber(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showToast(title, body) {
    document.getElementById('toast-title').textContent = title;
    document.getElementById('toast-body').textContent = body;
    new bootstrap.Toast(document.getElementById('toast')).show();
}

function copyContent() {
    const content = document.querySelector('#result-content pre')?.textContent || '';
    navigator.clipboard.writeText(content);
    showToast('已复制', '内容已复制到剪贴板');
}

// 平台筛选
document.getElementById('platform-filter')?.addEventListener('change', loadHotspots);

// ---- AI 提供商设置 ----

async function loadAIProviders() {
    try {
        const res = await fetch('/api/ai/config');
        const data = await res.json();
        const providers = data.providers || [];
        const container = document.getElementById('ai-providers-list');

        const icons = {
            deepseek: '🤖', openai: '🧠', zhipu: '💬', doubao: '🥨', custom: '🔧'
        };

        container.innerHTML = providers.map(p => `
            <div class="d-flex align-items-center justify-content-between p-3 mb-2 rounded"
                 style="background:${p.active ? 'rgba(124,58,237,0.15)' : 'rgba(255,255,255,0.03)'};
                        border:1px solid ${p.active ? 'rgba(124,58,237,0.5)' : 'rgba(255,255,255,0.08)'};">
                <div class="d-flex align-items-center gap-3">
                    <span style="font-size:22px">${icons[p.id] || '🔌'}</span>
                    <div>
                        <div style="font-weight:600;color:#fff">${p.label}</div>
                        <div style="font-size:12px;color:${p.configured ? '#34d399' : '#f87171'}">
                            ${p.configured ? '✓ 已配置 API Key' : '✗ 未配置 API Key（请填写 .env）'}
                        </div>
                    </div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    ${p.active ? '<span class="badge" style="background:var(--gradient-primary)">当前使用</span>' : ''}
                    ${p.configured && !p.active ? `
                        <button class="btn btn-sm btn-outline-light" onclick="switchAIProvider('${p.id}')">
                            切换
                        </button>` : ''}
                </div>
            </div>
        `).join('');

        // 更新侧边栏状态
        const activeProvider = providers.find(p => p.active);
        if (activeProvider) {
            document.getElementById('ai-provider').textContent = activeProvider.label;
        }
    } catch (e) {
        console.error('加载 AI 配置失败:', e);
    }
}

async function switchAIProvider(provider) {
    try {
        const res = await fetch('/api/ai/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ provider })
        });
        const data = await res.json();
        showToast(data.success ? '切换成功' : '切换失败', data.message || data.error);
        if (data.success) loadAIProviders();
    } catch (e) {
        showToast('切换失败', '请稍后重试');
    }
}

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadPageData('dashboard');
    // 初始化时加载 AI 状态到侧边栏
    fetch('/api/ai/config').then(r => r.json()).then(data => {
        const providers = data.providers || [];
        const active = providers.find(p => p.active);
        if (active) document.getElementById('ai-provider').textContent = active.label;
    }).catch(() => {});
});
