# 短视频运营中心

> 基于 Flask + 多智能体协作的短视频内容自动化生产平台

## 功能特性

- **热点监控**：自动抓取抖音、微博、知乎等平台的热门话题
- **AI 内容生成**：支持 DeepSeek、OpenAI、智谱 GLM、豆包等多种 AI 提供商
- **视频生成**：集成豆包、MiniMax、可灵、Runway、Pika 等视频生成服务
- **多智能体协作**：Boss、Hotbot、Writer、Editor 四大智能体协同工作
- **任务调度**：支持定时任务和自动重试
- **实时通信**：基于 WebSocket 的实时状态推送

## 系统架构

```
短视频运营中心
├── agents/              # 智能体模块
│   ├── boss_agent.py    # 决策中心
│   ├── hotbot_agent.py  # 热点监控
│   ├── writer_agent.py  # 内容创作
│   └── editor_agent.py  # 视频编辑
├── services/            # 服务模块
│   ├── ai_service.py    # AI 服务封装
│   ├── hotspot_service.py # 热点抓取
│   ├── video_generator.py # 视频生成
│   └── task_service.py  # 任务管理
├── models/              # 数据模型
├── templates/           # 前端模板
├── static/              # 静态资源
└── app.py               # 主应用入口
```

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/YOUR_USERNAME/shortvideo-system.git
cd shortvideo-system
```

### 2. 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或
.venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 3. 配置环境变量

复制环境变量模板并填写您的 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置您的 AI 提供商：

```env
# 选择 AI 提供商
AI_PROVIDER=deepseek

# 配置对应的 API Key
DEEPSEEK_API_KEY=your_api_key_here
```

### 4. 运行应用

```bash
python app.py
```

访问 http://localhost:5000 即可使用。

## 支持的 AI 提供商

| 提供商 | 模型示例 | 用途 |
|--------|----------|------|
| DeepSeek | deepseek-chat | 内容生成 |
| OpenAI | gpt-4o-mini | 内容生成 |
| 智谱 GLM | glm-4-flash | 内容生成 |
| 豆包 | doubao-seed-2-0-mini | 内容生成 |
| 自定义 | - | 兼容 OpenAI API 格式的服务 |

## 支持的视频生成服务

| 服务商 | 模型 | 说明 |
|--------|------|------|
| 豆包 | doubao-seedance-1-5-pro | 字节跳动视频生成 |
| MiniMax | video-01 | MiniMax 视频生成 |
| 可灵 | - | 快手视频生成 |
| Runway | - | Runway Gen-3 |
| Pika | - | Pika Labs |

## 智能体说明

### Boss Agent（决策中心）
- 分析热点话题
- 制定内容策略
- 协调其他智能体工作

### Hotbot Agent（热点监控）
- 监控各平台热搜
- 筛选优质话题
- 分析趋势走向

### Writer Agent（内容创作）
- 生成视频脚本
- 撰写标题文案
- 优化内容质量

### Editor Agent（视频编辑）
- 调用视频生成 API
- 处理视频素材
- 输出最终作品

## 技术栈

- **后端**：Flask + Flask-SocketIO + SQLAlchemy
- **前端**：Bootstrap 5 + Socket.IO
- **AI**：OpenAI API 兼容接口
- **数据库**：SQLite（可切换 MySQL/PostgreSQL）
- **任务调度**：APScheduler

## 注意事项

⚠️ **安全提醒**：
- 请勿将 `.env` 文件提交到 Git
- 不要在代码中硬编码 API Key
- 定期更换敏感密钥

## License

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
