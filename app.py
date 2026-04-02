"""
短视频账号运营系统 - 主应用
多智能体协作的短视频内容生产平台
"""
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from datetime import datetime
import uuid
import json
import os
import threading
import time
from apscheduler.schedulers.background import BackgroundScheduler

# 导入数据库和服务
from models import db, Task, TaskStep, Account, Hotspot, Content
from models.database import init_db
from services import HotspotService, AIService, AccountService, TaskService
from services.hotspot_service import hotspot_service
from services.ai_service import ai_service
from services.video_generator import video_generator

# 导入 Agents
from agents import BossAgent, HotbotAgent, WriterAgent, EditorAgent

# 创建应用
app = Flask(__name__)
app.config['SECRET_KEY'] = 'shortvideo-secret-key-2024'

# 初始化 SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 初始化数据库
init_db(app)

# 初始化服务
account_service = AccountService(db)
task_service = TaskService(db)

# 调试：检查 AI 服务配置
print(f"[DEBUG] AI Service Provider: {ai_service.current_provider}")
print(f"[DEBUG] AI Client: {'已初始化' if ai_service.client else '未初始化'}")
print(f"[DEBUG] Video Generator Provider: {video_generator.current_provider}")
print(f"[DEBUG] Video Generator Configured: {video_generator.is_configured()}")

# 初始化 Agents（带服务依赖）
boss_agent = BossAgent(
    db=db,
    hotspot_service=hotspot_service,
    ai_service=ai_service,
    account_service=account_service,
    video_generator=video_generator
)
hotbot_agent = HotbotAgent(db=db, hotspot_service=hotspot_service)
writer_agent = WriterAgent(db=db, ai_service=ai_service)
editor_agent = EditorAgent(db=db, ai_service=ai_service, video_generator=video_generator)

print(f"[DEBUG] Editor video_generator: {'已设置' if editor_agent.video_generator else '未设置'}")


# ============ 页面路由 ============

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


# ============ API 路由 ============

# ---- 统计数据 ----

@app.route('/api/stats')
def get_stats():
    """获取统计数据"""
    try:
        # 账号统计
        total_videos = db.session.query(db.func.sum(Account.total_videos)).scalar() or 0
        total_views = db.session.query(db.func.sum(Account.total_views)).scalar() or 0
        total_likes = db.session.query(db.func.sum(Account.total_likes)).scalar() or 0
        
        # 热点统计
        hotspot_count = Hotspot.query.count()
        
        # 任务统计
        task_count = Task.query.count()
        completed_count = Task.query.filter_by(status='completed').count()
        
        # 近7天趋势
        from datetime import timedelta
        trend = {}
        for i in range(7):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            tasks = Task.query.filter(
                Task.created_at >= datetime.now() - timedelta(days=i),
                Task.created_at < datetime.now() - timedelta(days=i-1)
            ).all()
            trend[date] = {
                'videos': len([t for t in tasks if t.status == 'completed']),
                'views': sum(len(t.steps) for t in tasks)
            }
        
        return jsonify({
            'total_videos': total_videos,
            'total_views': total_views,
            'total_likes': total_likes,
            'hotspot_count': hotspot_count,
            'task_count': task_count,
            'completed_count': completed_count,
            'trend': trend
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 热点相关 ----

def auto_refresh_hotspots():
    """自动刷新热点（定时任务）"""
    with app.app_context():
        try:
            print(f"[定时任务] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} 开始更新热点...")

            platforms_fetchers = {
                '百度': hotspot_service.get_baidu_hot,
                'B站': hotspot_service.get_bilibili_hot,
                '微博': hotspot_service.get_weibo_hot,
                '知乎': hotspot_service.get_zhihu_hot,
                '抖音': hotspot_service.get_douyin_hot,
            }
            total_count = 0

            for platform, fetcher in platforms_fetchers.items():
                try:
                    hotspots = fetcher(limit=20)
                    if not hotspots:
                        print(f"[定时任务] {platform} 未返回数据，跳过")
                        continue

                    # 删除该平台旧数据，全量替换
                    Hotspot.query.filter_by(platform=platform).delete()

                    for spot in hotspots:
                        title = spot.get('title', '').strip()
                        if not title:
                            continue
                        new_hotspot = Hotspot(
                            title=title,
                            platform=platform,
                            hot_value=spot.get('hot_value', 0),
                            rank=spot.get('rank', 0),
                            trend=spot.get('trend', 'stable'),
                            url=spot.get('url', ''),
                            fetched_at=datetime.now()
                        )
                        db.session.add(new_hotspot)
                        total_count += 1

                except Exception as e:
                    print(f"[定时任务] 获取 {platform} 热点失败: {e}")

            db.session.commit()
            print(f"[定时任务] 热点更新完成，共写入 {total_count} 条")

            # 通知前端
            socketio.emit('hotspot_update', {
                'status': 'success',
                'count': total_count,
                'time': datetime.now().isoformat()
            })

        except Exception as e:
            db.session.rollback()
            print(f"[定时任务] 热点更新失败: {e}")


@app.route('/api/hotspots')
def get_hotspots():
    """获取热点列表"""
    try:
        platform = request.args.get('platform', '')
        limit = int(request.args.get('limit', 50))

        query = Hotspot.query

        if platform:
            query = query.filter_by(platform=platform)

        # 只取3小时内的数据，过期则实时拉取
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(hours=3)
        fresh = query.filter(Hotspot.fetched_at >= cutoff).order_by(Hotspot.rank).limit(limit).all()

        if fresh:
            return jsonify([h.to_dict() for h in fresh])

        # 数据库没有新鲜数据，实时拉取并存库
        return get_hotspots_from_api(platform, limit)

    except Exception as e:
        return get_hotspots_from_api(request.args.get('platform', ''), int(request.args.get('limit', 50)))


def get_hotspots_from_api(platform, limit):
    """从 API 实时获取热点，并写入数据库"""
    try:
        if platform:
            fetchers = {
                '微博': hotspot_service.get_weibo_hot,
                '抖音': hotspot_service.get_douyin_hot,
                '知乎': hotspot_service.get_zhihu_hot,
                'B站': hotspot_service.get_bilibili_hot,
            }
            fetcher = fetchers.get(platform, hotspot_service.get_weibo_hot)
            data = fetcher(limit)
            platforms_data = {platform: data}
        else:
            all_data = hotspot_service.get_all_hot()
            platforms_data = all_data
            data = []
            for items in all_data.values():
                data.extend(items[:10])
            data.sort(key=lambda x: x.get('hot_value', 0), reverse=True)

        # 写入数据库（全量替换对应平台）
        try:
            for plat, items in platforms_data.items():
                Hotspot.query.filter_by(platform=plat).delete()
                for spot in items:
                    title = spot.get('title', '').strip()
                    if not title:
                        continue
                    db.session.add(Hotspot(
                        title=title,
                        platform=plat,
                        hot_value=spot.get('hot_value', 0),
                        rank=spot.get('rank', 0),
                        trend=spot.get('trend', 'stable'),
                        url=spot.get('url', ''),
                        fetched_at=datetime.now()
                    ))
            db.session.commit()
        except Exception as db_err:
            db.session.rollback()
            print(f"[API] 写库失败: {db_err}")

        return jsonify(data[:limit])
    except Exception as e:
        return jsonify([])


@app.route('/api/hotspots/refresh', methods=['POST'])
def refresh_hotspots():
    """刷新热点数据"""
    try:
        all_hotspots = hotspot_service.get_all_hot()
        count = 0
        
        for platform, hotspots in all_hotspots.items():
            for spot in hotspots:
                # 检查是否已存在
                existing = Hotspot.query.filter_by(
                    title=spot['title'],
                    platform=platform
                ).first()
                
                if not existing:
                    new_hotspot = Hotspot(
                        title=spot['title'],
                        platform=platform,
                        hot_value=spot.get('hot_value', 0),
                        rank=spot.get('rank', 0),
                        trend=spot.get('trend', 'stable'),
                        url=spot.get('url', ''),
                        fetched_at=datetime.now()
                    )
                    db.session.add(new_hotspot)
                    count += 1
        
        db.session.commit()
        
        # 广播更新
        socketio.emit('hotspot_update', {'count': count})
        
        return jsonify({'status': 'success', 'count': count})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze', methods=['POST'])
def analyze_hotspot():
    """分析热点"""
    try:
        data = request.get_json()
        title = data.get('title', '')
        
        # 使用 Hotbot 分析
        result = hotbot_agent.process(f"分析热点: {title}")
        
        return jsonify(result.get('trend_analysis', {}))
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- Agent 工作流 ----

@app.route('/api/workflow/run', methods=['POST'])
def run_workflow():
    """运行完整工作流（BOSS 协调）"""
    try:
        data = request.get_json()
        instruction = data.get('instruction', '')
        
        if not instruction:
            return jsonify({'error': '请输入指令'}), 400
        
        # 创建任务 ID
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        
        # 广播任务开始
        socketio.emit('task_update', {
            'task_id': task_id,
            'status': 'processing',
            'message': f'BOSS 收到指令，开始执行...'
        })
        
        # 调用 BOSS Agent 执行
        result = boss_agent.process(instruction)
        
        # 广播完成
        socketio.emit('task_update', {
            'task_id': task_id,
            'status': 'completed',
            'message': '任务执行完成',
            'result': result
        })
        
        return jsonify(result)
        
    except Exception as e:
        socketio.emit('task_update', {
            'status': 'error',
            'message': str(e)
        })
        return jsonify({'error': str(e)}), 500


@app.route('/api/workflow/quick', methods=['POST'])
def quick_workflow():
    """快速视频生成流程"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        platform = data.get('platform', '抖音')
        style = data.get('style', '轻松幽默')
        
        if not topic:
            return jsonify({'error': '请输入主题'}), 400
        
        # 创建任务ID
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        
        # 保存任务状态
        import os
        import json
        task_dir = os.path.join('videos', task_id)
        os.makedirs(task_dir, exist_ok=True)
        
        task_info = {
            'task_id': task_id,
            'topic': topic,
            'platform': platform,
            'style': style,
            'status': 'processing',
            'created_at': datetime.now().isoformat()
        }
        
        with open(os.path.join(task_dir, 'task.json'), 'w', encoding='utf-8') as f:
            json.dump(task_info, f, ensure_ascii=False, indent=2)
        
        # 同步执行（但返回结果更快）
        result = boss_agent.create_video_pipeline(topic, platform, style)
        
        # 更新任务状态
        task_info['status'] = 'completed'
        task_info['result'] = result
        task_info['completed_at'] = datetime.now().isoformat()
        
        with open(os.path.join(task_dir, 'task.json'), 'w', encoding='utf-8') as f:
            json.dump(task_info, f, ensure_ascii=False, indent=2)
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# ---- Agent 单独调用 ----

@app.route('/api/agent/hotbot', methods=['POST'])
def call_hotbot():
    """单独调用 Hotbot"""
    try:
        data = request.get_json()
        platforms = data.get('platforms', [])
        keywords = data.get('keywords', [])
        
        context = {
            'platforms': platforms,
            'keywords': keywords
        }
        
        result = hotbot_agent.process("查找热点", context)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/agent/writer', methods=['POST'])
def call_writer():
    """单独调用 Writer"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        platform = data.get('platform', '抖音')
        style = data.get('style', '轻松幽默')
        
        result = writer_agent.create_copy(topic, platform, style)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/agent/editor', methods=['POST'])
def call_editor():
    """单独调用 Editor"""
    try:
        data = request.get_json()
        title = data.get('title', '')
        script = data.get('script', '')
        platform = data.get('platform', '抖音')
        
        result = editor_agent.create_video(title, script, platform)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 内容创作 ----

@app.route('/api/generate', methods=['POST'])
def generate_content():
    """生成内容（兼容旧接口）"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        platform = data.get('platform', '抖音')
        style = data.get('style', '轻松幽默')
        length = data.get('length', '中等')
        
        # 使用 Writer Agent
        result = writer_agent.create_copy(topic, platform, style)
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate/titles', methods=['POST'])
def generate_titles():
    """生成标题"""
    try:
        data = request.get_json()
        topic = data.get('topic', '')
        platform = data.get('platform', '抖音')
        
        # 使用 Writer Agent
        result = writer_agent.process(
            f"为 {topic} 生成标题",
            {'hotspot': {'title': topic}, 'platform': platform}
        )
        
        titles = [t['content'] for t in result.get('titles', [])]
        return jsonify(titles)
    except Exception as e:
        return jsonify([])


# ---- 账号管理 ----

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """获取账号列表"""
    try:
        accounts = account_service.get_accounts()
        return jsonify(accounts)
    except Exception as e:
        return jsonify([])


@app.route('/api/accounts', methods=['POST'])
def create_account():
    """创建账号"""
    try:
        data = request.get_json()
        account = account_service.create_account(data)
        return jsonify(account)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/accounts/<int:account_id>', methods=['DELETE'])
def delete_account(account_id):
    """删除账号"""
    try:
        success = account_service.delete_account(account_id)
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/accounts/<int:account_id>/default', methods=['POST'])
def set_default_account(account_id):
    """设置默认账号"""
    try:
        success = account_service.set_default(account_id)
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 视频发布 ----

@app.route('/api/publish/<task_id>', methods=['POST'])
def publish_video(task_id):
    """发布视频到账号"""
    try:
        data = request.get_json() or {}
        account_id = data.get('account_id')
        
        result = boss_agent.publish_video(task_id, account_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 任务历史 ----

@app.route('/api/tasks')
def get_tasks():
    """获取任务列表"""
    try:
        status = request.args.get('status', '')
        limit = int(request.args.get('limit', 50))
        
        tasks = task_service.get_tasks(status, limit)
        return jsonify(tasks)
    except Exception as e:
        return jsonify([])


@app.route('/api/tasks/<task_id>')
def get_task(task_id):
    """获取任务详情"""
    try:
        task = task_service.get_task(task_id)
        return jsonify(task) if task else jsonify({'error': 'Not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- AI 配置 ----

@app.route('/api/ai/config', methods=['GET'])
def get_ai_config():
    """获取 AI 配置"""
    return jsonify({
        'provider': ai_service.current_provider,
        'configured': bool(ai_service.client),
        'providers': ai_service.get_available_providers()
    })


@app.route('/api/ai/config', methods=['POST'])
def set_ai_config():
    """切换 AI 提供商"""
    try:
        data = request.get_json()
        provider = data.get('provider', 'deepseek')
        ai_service.set_provider(provider)
        cfg = ai_service.get_available_providers()
        active = next((p for p in cfg if p['id'] == provider), {})
        return jsonify({
            'success': True,
            'provider': provider,
            'configured': active.get('configured', False),
            'message': f"已切换到 {active.get('label', provider)}" + ('' if active.get('configured') else '（未配置 API Key）')
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 平台账号登录 ----

@app.route('/api/platforms')
def get_platforms():
    """获取支持的平台列表"""
    from services.platform_auth import platform_auth
    return jsonify(platform_auth.get_all_platforms())


@app.route('/api/accounts/<int:account_id>/login', methods=['POST'])
def login_account(account_id):
    """
    账号登录
    
    方式1: Cookie 登录（B站、小红书）
    方式2: OAuth 登录（抖音、快手、微博 - 需开放平台申请）
    """
    from services.platform_auth import platform_auth
    
    try:
        data = request.get_json()
        login_type = data.get('type', 'cookie')  # cookie 或 oauth
        cookies = data.get('cookies', '')
        
        # 获取账号信息
        account = account_service.get_account(account_id)
        if not account:
            return jsonify({'error': '账号不存在'}), 404
        
        platform = account.get('platform')
        
        if login_type == 'cookie':
            if not cookies:
                return jsonify({'error': '请提供 Cookie'}), 400
            
            # 验证 Cookie
            verify_result = platform_auth.verify_account(platform, cookies)
            
            if verify_result.get('success'):
                # 保存 Cookie
                platform_auth.save_cookie(platform, account_id, cookies)
                
                # 更新账号信息
                user_info = verify_result.get('user', {})
                account_service.update_account(account_id, {
                    'name': user_info.get('name', account.get('name')),
                    'avatar': user_info.get('avatar'),
                    'status': 'active'
                })
                
                return jsonify({
                    'success': True,
                    'message': f'{platform} 账号登录成功',
                    'user': user_info
                })
            else:
                return jsonify({
                    'success': False,
                    'message': verify_result.get('message', '验证失败')
                }), 400
        
        elif login_type == 'oauth':
            # OAuth 登录需要配置开放平台
            redirect_uri = data.get('redirect_uri', '')
            oauth_url = platform_auth.get_oauth_url(platform, redirect_uri)
            
            if oauth_url:
                return jsonify({
                    'success': True,
                    'oauth_url': oauth_url,
                    'message': '请在浏览器中完成授权'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': f'{platform} OAuth 未配置，请在 .env 中设置开放平台密钥'
                }), 400
        
        else:
            return jsonify({'error': '不支持的登录方式'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/accounts/<int:account_id>/logout', methods=['POST'])
def logout_account(account_id):
    """账号登出"""
    from services.platform_auth import platform_auth
    
    try:
        account = account_service.get_account(account_id)
        if not account:
            return jsonify({'error': '账号不存在'}), 404
        
        platform = account.get('platform')
        platform_auth.delete_cookie(platform, account_id)
        account_service.update_account(account_id, {'status': 'inactive'})
        
        return jsonify({'success': True, 'message': '已登出'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/accounts/<int:account_id>/verify', methods=['GET'])
def verify_account(account_id):
    """验证账号登录状态"""
    from services.platform_auth import platform_auth
    
    try:
        account = account_service.get_account(account_id)
        if not account:
            return jsonify({'error': '账号不存在'}), 404
        
        platform = account.get('platform')
        cookies = platform_auth.load_cookie(platform, account_id)
        
        if not cookies:
            return jsonify({
                'logged_in': False,
                'message': '账号未登录'
            })
        
        # 验证 Cookie 是否有效
        verify_result = platform_auth.verify_account(platform, cookies)
        
        return jsonify({
            'logged_in': verify_result.get('success', False),
            'user': verify_result.get('user'),
            'message': verify_result.get('message', '')
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/accounts/<int:account_id>/publish', methods=['POST'])
def publish_to_platform(account_id):
    """
    发布视频到平台账号
    """
    from services.platform_auth import platform_auth
    
    try:
        data = request.get_json()
        task_id = data.get('task_id')
        video_path = data.get('video_path')
        title = data.get('title', '')
        description = data.get('description', '')
        tags = data.get('tags', [])
        
        account = account_service.get_account(account_id)
        if not account:
            return jsonify({'error': '账号不存在'}), 404
        
        platform = account.get('platform')
        
        # 发布视频
        result = platform_auth.publish_video(
            platform=platform,
            account_id=account_id,
            video_path=video_path,
            title=title,
            description=description,
            tags=tags
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- 视频生成 ----

@app.route('/api/video/generate/<task_id>', methods=['POST'])
def generate_video(task_id):
    """
    为任务生成视频
    
    需要在 .env 中配置视频生成服务的 API Key：
    - MINIMAX_API_KEY: MiniMax 视频
    - KLING_API_KEY: 可灵
    - RUNWAY_API_KEY: Runway
    """
    try:
        data = request.get_json() or {}
        provider = data.get('provider', 'minimax')  # minimax, kling, runway, pika
        
        # 加载任务结果
        editor_result = editor_agent.load_result(task_id)
        
        if not editor_result:
            return jsonify({'error': '任务不存在，请先生成视频方案'}), 404
        
        video_plan = editor_result.get('video_plan', {})
        title = video_plan.get('title', '')
        script = data.get('script', '') or editor_result.get('script', {}).get('content', '')
        video_type = video_plan.get('video_type', '解说类')
        platform = video_plan.get('platform', '抖音')
        
        # 设置视频生成服务
        video_generator.set_provider(provider)
        
        if not video_generator.is_configured():
            return jsonify({
                'error': f'{provider} API Key 未配置',
                'hint': f'请在 .env 文件中设置 {provider.upper()}_API_KEY'
            }), 400
        
        # 生成视频
        result = video_generator.generate_video(
            prompt=data.get('prompt', f"{title}\n\n{script[:500]}"),
            task_id=task_id,
            aspect_ratio=video_plan.get('aspect_ratio', '9:16'),
            style=data.get('style')
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/video/status/<task_id>', methods=['GET'])
def get_video_status(task_id):
    """获取视频生成状态"""
    try:
        video_task_id = request.args.get('video_task_id')
        result = video_generator.get_task_status(task_id, video_task_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/video/list', methods=['GET'])
def list_videos():
    """列出已生成的视频"""
    try:
        limit = int(request.args.get('limit', 20))
        videos = video_generator.list_videos(limit)
        return jsonify(videos)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/video/providers', methods=['GET'])
def get_video_providers():
    """获取支持的视频生成服务"""
    return jsonify([
        {
            'name': 'MiniMax',
            'id': 'minimax',
            'description': '国产AI视频生成，支持中文提示词',
            'pricing': '按秒计费',
            'env_key': 'MINIMAX_API_KEY',
            'configured': bool(video_generator.providers['minimax'].get('api_key'))
        },
        {
            'name': '可灵',
            'id': 'kling',
            'description': '快手旗下，效果优秀',
            'pricing': '按次计费',
            'env_key': 'KLING_API_KEY',
            'configured': bool(video_generator.providers['kling'].get('api_key'))
        },
        {
            'name': 'Runway',
            'id': 'runway',
            'description': '国际顶级AI视频生成',
            'pricing': '按秒计费',
            'env_key': 'RUNWAY_API_KEY',
            'configured': bool(video_generator.providers['runway'].get('api_key'))
        },
        {
            'name': 'Pika',
            'id': 'pika',
            'description': '快速生成，效果稳定',
            'pricing': '按次计费',
            'env_key': 'PIKA_API_KEY',
            'configured': bool(video_generator.providers['pika'].get('api_key'))
        }
    ])


# ============ Socket.IO 事件 ============

@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    print(f'[Socket] Client connected')
    emit('connected', {'status': 'ok'})


@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开"""
    print(f'[Socket] Client disconnected')


@socketio.on('run_task')
def handle_run_task(data):
    """接收任务"""
    instruction = data.get('instruction', '')
    
    # 广播任务开始
    emit('task_update', {
        'status': 'processing',
        'message': f'收到任务: {instruction}'
    })
    
    # 异步执行任务
    try:
        result = boss_agent.process(instruction)
        emit('task_update', {
            'status': 'completed',
            'message': '任务执行完成',
            'result': result
        })
    except Exception as e:
        emit('task_update', {
            'status': 'error',
            'message': str(e)
        })


# ============ 定时任务调度器 ============
# 放在模块级别，确保任何启动方式（flask run / gunicorn / python app.py）都能运行
_scheduler = None

def start_scheduler():
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone='Asia/Shanghai')
    _scheduler.add_job(
        func=auto_refresh_hotspots,
        trigger='interval',
        hours=3,
        id='hotspot_refresh',
        next_run_time=datetime.now()  # 启动时立即执行一次
    )
    _scheduler.start()
    print("[定时任务] 热点自动更新已启动，每3小时更新一次，启动时立即执行首次更新")

# 只在主进程中启动（避免 Flask debug reload 时重复启动）
if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
    start_scheduler()


# ============ 启动应用 ============

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════════════╗
    ║     短视频账号运营系统 v2.0                        ║
    ║     Multi-Agent Short Video System                ║
    ╠═══════════════════════════════════════════════════╣
    ║  Agents:                                          ║
    ║    - BOSS 指令官   : 任务调度与协调               ║
    ║    - Hotbot 热点猎手: 热点挖掘与分析              ║
    ║    - Writer 文案创作者: 文案生成与优化            ║
    ║    - Editor 视频制作师: 视频生成与发布            ║
    ╚═══════════════════════════════════════════════════╝

    [OK] 系统启动中...
    [OK] 数据库已初始化
    [OK] Agents 已加载
    [OK] 服务已就绪
    [OK] 热点定时更新已启动（每3小时，启动时立即执行）

    访问地址: http://127.0.0.1:5000
    """)

    socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
