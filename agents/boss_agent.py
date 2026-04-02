"""BOSS 指令官 - 任务调度与协调中心"""
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List

from .base_agent import BaseAgent
from .hotbot_agent import HotbotAgent
from .writer_agent import WriterAgent
from .editor_agent import EditorAgent


class BossAgent(BaseAgent):
    """
    BOSS 指令官
    
    职责：
    1. 接收用户指令，解析任务需求
    2. 协调 Hotbot、Writer、Editor 三个 Agent 协作
    3. 管理用户账号信息
    4. 发布视频到各平台账号
    5. 汇总结果并反馈给用户
    
    工作流程：
    用户指令 → BOSS解析 → 调度Agent → 汇总结果 → 发布视频
    """
    
    def __init__(self, db=None, hotspot_service=None, ai_service=None, account_service=None, video_generator=None):
        super().__init__('boss', 'BOSS 指令官', '负责任务调度与协调', db)
        
        # 初始化子 Agent
        self.hotbot = HotbotAgent(db=db, hotspot_service=hotspot_service)
        self.writer = WriterAgent(db=db, ai_service=ai_service)
        self.editor = EditorAgent(db=db, ai_service=ai_service, video_generator=video_generator)
        
        # 服务
        self.account_service = account_service
        
        # 工作流配置
        self.workflow_config = {
            'full_pipeline': ['hotbot', 'writer', 'editor'],
            'content_video': ['writer', 'editor'],  # 跳过热点，直接用用户主题
            'hotspot_only': ['hotbot'],
            'content_only': ['writer'],
            'video_only': ['editor'],
            'hotspot_content': ['hotbot', 'writer']
        }
    
    def process(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理用户指令
        
        Args:
            message: 用户指令
            context: 上下文信息
        
        Returns:
            任务执行结果
        """
        self.log(f"收到指令: {message}")
        
        # 生成任务ID
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        
        # 解析指令
        parsed = self._parse_instruction(message)
        
        # 创建任务记录
        if self.db:
            self._create_task(task_id, message, parsed)
        
        # 执行工作流
        result = self._execute_workflow(task_id, parsed, context)
        
        # 汇总结果
        final_result = self._summarize_results(task_id, result)
        
        # 更新任务状态
        if self.db:
            self._complete_task(task_id, final_result)
        
        self.log(f"任务完成: {task_id}")
        self.save_result(task_id, final_result)
        
        return final_result
    
    def _parse_instruction(self, message: str) -> Dict[str, Any]:
        """解析用户指令"""
        message_lower = message.lower()
        
        # 解析任务类型
        task_type = self._detect_task_type(message_lower)
        
        # 解析目标平台
        platforms = self._detect_platforms(message_lower)
        
        # 解析关键词
        keywords = self._extract_keywords(message)
        
        # 解析风格偏好
        style = self._detect_style(message_lower)
        
        # 解析账号
        account = self._detect_account(message_lower)
        
        parsed = {
            'task_type': task_type,
            'platforms': platforms,
            'keywords': keywords,
            'style': style,
            'account': account,
            'original_message': message,
            'workflow': self.workflow_config.get(task_type, ['hotbot', 'writer', 'editor'])
        }
        
        self.log(f"指令解析: 类型={task_type}, 平台={platforms}, 工作流={parsed['workflow']}")
        
        return parsed
    
    def _detect_task_type(self, message: str) -> str:
        """检测任务类型"""
        # 检查用户是否提供了明确的主题（不是要求找热点）
        has_explicit_topic = any(kw in message for kw in ['生成', '制作', '创建', '帮我', '狗', '猫', '恐龙', '视频'])
        wants_hotspot = any(kw in message for kw in ['热点', '热门', '趋势', '热搜', '找话题', '什么火', '蹭热点'])
        
        # 如果用户提供了明确主题，且没有要求找热点，跳过热点挖掘
        if has_explicit_topic and not wants_hotspot:
            # 直接进入文案+视频流程
            return 'content_video'
        
        # 全流程关键词（明确要求全流程）
        full_keywords = ['全流程', '完整', '从头到尾', '一条龙']
        if any(kw in message for kw in full_keywords):
            return 'full_pipeline'
        
        # 热点相关（明确要求热点）
        if wants_hotspot:
            if '文案' not in message and '视频' not in message:
                return 'hotspot_only'
        
        # 文案相关（但不是视频制作）
        content_keywords = ['文案', '标题', '脚本', '内容', '写']
        if any(kw in message for kw in content_keywords):
            if '视频' not in message and '制作' not in message:
                return 'content_only'
        
        # 视频相关（仅视频制作）
        video_keywords = ['剪辑', '生成视频', '做视频']
        if any(kw in message for kw in video_keywords):
            if '热点' not in message and '文案' not in message:
                return 'video_only'
        
        # 组合任务
        if wants_hotspot and any(kw in message for kw in content_keywords):
            return 'hotspot_content'
        
        # 默认：跳过热点，直接用用户主题
        return 'content_video'
    
    def _detect_platforms(self, message: str) -> List[str]:
        """检测目标平台"""
        platforms = []
        platform_keywords = {
            '抖音': ['抖音', 'douyin'],
            '快手': ['快手', 'kuaishou'],
            'B站': ['b站', 'bilibili', '哔哩哔哩'],
            '小红书': ['小红书', 'redbook'],
            '微博': ['微博', 'weibo']
        }
        
        for platform, keywords in platform_keywords.items():
            if any(kw in message for kw in keywords):
                platforms.append(platform)
        
        return platforms if platforms else ['抖音']  # 默认抖音
    
    def _extract_keywords(self, message: str) -> List[str]:
        """提取关键词"""
        import re
        # 提取引号内的关键词
        keywords = re.findall(r'["\']([^"\']+)["\']', message)
        # 提取#标签
        keywords.extend(re.findall(r'#([^#\s]+)', message))
        return keywords
    
    def _detect_style(self, message: str) -> str:
        """检测文案风格"""
        style_keywords = {
            '轻松幽默': ['轻松', '幽默', '搞笑', '有趣'],
            '专业严谨': ['专业', '严谨', '正式', '严肃'],
            '情感共鸣': ['情感', '共鸣', '感人', '走心'],
            '悬念引导': ['悬念', '引导', '吸引', '好奇心'],
            '干货分享': ['干货', '教程', '攻略', '分享']
        }
        
        for style, keywords in style_keywords.items():
            if any(kw in message for kw in keywords):
                return style
        
        return '轻松幽默'  # 默认
    
    def _detect_account(self, message: str) -> Optional[str]:
        """检测指定账号"""
        # 检查是否有指定账号
        import re
        account_match = re.search(r'账号[：:]\s*(\S+)', message)
        if account_match:
            return account_match.group(1)
        return None
    
    def _execute_workflow(self, task_id: str, parsed: Dict, context: Optional[Dict]) -> Dict[str, Any]:
        """执行工作流"""
        workflow = parsed['workflow']
        results = {}
        current_context = context or {}
        current_context['task_id'] = task_id
        
        # 创建任务步骤记录
        step_id = 1
        
        for agent_name in workflow:
            self.log(f"执行步骤 {step_id}: {agent_name}")
            
            step_result = None
            
            if agent_name == 'hotbot':
                # 更新步骤状态
                if self.db:
                    self._create_step(task_id, 'hotbot', '热点挖掘', step_id)
                
                # 执行 Hotbot
                hotbot_context = {
                    **current_context,
                    'platforms': parsed['platforms'],
                    'keywords': parsed['keywords']
                }
                step_result = self.hotbot.process(parsed['original_message'], hotbot_context)
                current_context['hotspots'] = step_result.get('hotspots', [])
                current_context['recommendations'] = step_result.get('recommendations', [])
            
            elif agent_name == 'writer':
                if self.db:
                    self._create_step(task_id, 'writer', '文案创作', step_id)
                
                # 优先用 context 里直接传入的 hotspot（如 create_video_pipeline 传的 topic）
                hotspot = current_context.get('hotspot') or None
                if not hotspot:
                    if current_context.get('recommendations'):
                        hotspot = current_context['recommendations'][0]
                    elif current_context.get('hotspots'):
                        hotspot = current_context['hotspots'][0]
                
                writer_context = {
                    **current_context,
                    'hotspot': hotspot,
                    'platform': parsed['platforms'][0] if parsed['platforms'] else '抖音',
                    'style': parsed['style']
                }
                step_result = self.writer.process(parsed['original_message'], writer_context)
                current_context['titles'] = step_result.get('titles', [])
                current_context['scripts'] = step_result.get('scripts', [])
                current_context['script'] = step_result.get('scripts', [{}])[0] if step_result.get('scripts') else {}
                current_context['title'] = step_result.get('recommendation', {}).get('title', '')
            
            elif agent_name == 'editor':
                if self.db:
                    self._create_step(task_id, 'editor', '视频制作', step_id)
                
                editor_context = {
                    **current_context,
                    'title': current_context.get('title', parsed['original_message'][:30]),
                    'script': current_context.get('script', {'content': parsed['original_message']}),
                    'platform': parsed['platforms'][0] if parsed['platforms'] else '抖音'
                }
                step_result = self.editor.process(parsed['original_message'], editor_context)
                current_context['video_plan'] = step_result.get('video_plan', {})
                current_context['storyboard'] = step_result.get('storyboard', [])
                current_context['publish_config'] = step_result.get('publish_config', {})
            
            results[agent_name] = step_result
            step_id += 1
        
        return results
    
    def _summarize_results(self, task_id: str, results: Dict[str, Any]) -> Dict[str, Any]:
        """汇总结果"""
        summary = {
            'task_id': task_id,
            'timestamp': datetime.now().isoformat(),
            'status': 'completed',
            'agents_executed': list(results.keys()),
            'results': {}
        }
        
        # 提取关键结果
        if 'hotbot' in results:
            hotbot_result = results['hotbot']
            summary['results']['hotspots'] = {
                'count': hotbot_result.get('summary', {}).get('returned', 0),
                'top_3': hotbot_result.get('recommendations', [])[:3],
                'trend_analysis': hotbot_result.get('trend_analysis', {})
            }
        
        if 'writer' in results:
            writer_result = results['writer']
            summary['results']['content'] = {
                'recommended_title': writer_result.get('recommendation', {}).get('title', ''),
                'recommended_script_type': writer_result.get('recommendation', {}).get('script_type', ''),
                'titles_count': len(writer_result.get('titles', [])),
                'scripts_count': len(writer_result.get('scripts', [])),
                'best_script': writer_result.get('scripts', [{}])[0].get('content', '') if writer_result.get('scripts') else '',
                'hashtags': writer_result.get('hashtags', [])
            }
        
        if 'editor' in results:
            editor_result = results['editor']
            summary['results']['video'] = {
                'video_type': editor_result.get('video_type', ''),
                'platform': editor_result.get('platform', ''),
                'estimated_duration': editor_result.get('video_plan', {}).get('estimated_duration', ''),
                'scene_count': len(editor_result.get('storyboard', [])),
                'materials_count': len(editor_result.get('materials', [])),
                'publish_config': editor_result.get('publish_config', {}),
                'output_path': editor_result.get('video_plan', {}).get('output_path', '')
            }
        
        # 生成执行报告
        summary['report'] = self._generate_report(summary)
        
        return summary
    
    def _generate_report(self, summary: Dict) -> str:
        """生成执行报告"""
        lines = []
        lines.append("=" * 50)
        lines.append("【任务执行报告】")
        lines.append(f"任务ID: {summary['task_id']}")
        lines.append(f"执行时间: {summary['timestamp']}")
        lines.append(f"执行状态: {summary['status']}")
        lines.append("")
        
        if 'hotspots' in summary['results']:
            hs = summary['results']['hotspots']
            lines.append(f"【热点挖掘】共发现 {hs['count']} 个热点")
            if hs['top_3']:
                lines.append("推荐选题:")
                for i, rec in enumerate(hs['top_3'][:3], 1):
                    lines.append(f"  {i}. {rec.get('title', '')} (潜力分: {rec.get('potential_score', 0)})")
            lines.append("")
        
        if 'content' in summary['results']:
            ct = summary['results']['content']
            lines.append(f"【文案创作】生成 {ct['titles_count']} 个标题, {ct['scripts_count']} 个脚本")
            lines.append(f"推荐标题: {ct['recommended_title']}")
            lines.append(f"推荐脚本类型: {ct['recommended_script_type']}")
            lines.append("")
        
        if 'video' in summary['results']:
            vd = summary['results']['video']
            lines.append(f"【视频方案】类型: {vd['video_type']}, 平台: {vd['platform']}")
            lines.append(f"预估时长: {vd['estimated_duration']}")
            lines.append(f"分镜数: {vd['scene_count']}, 素材数: {vd['materials_count']}")
            lines.append("")
        
        lines.append("=" * 50)
        lines.append("任务执行完毕，可以开始发布视频！")
        
        return "\n".join(lines)
    
    def _create_task(self, task_id: str, instruction: str, parsed: Dict):
        """创建任务记录"""
        from models import Task
        
        task = Task(
            id=task_id,
            instruction=instruction,
            platform=parsed.get('platforms', ['未知'])[0] if parsed.get('platforms') else '未知',
            category=parsed.get('task_type', '未知'),
            status='processing'
        )
        self.db.session.add(task)
        self.db.session.commit()
    
    def _create_step(self, task_id: str, agent: str, action: str, step: int):
        """创建步骤记录"""
        from models import TaskStep
        
        task_step = TaskStep(
            task_id=task_id,
            agent=agent,
            action=action,
            status='processing'
        )
        self.db.session.add(task_step)
        self.db.session.commit()
    
    def _complete_task(self, task_id: str, result: Dict):
        """完成任务"""
        from models import Task, TaskStep
        
        task = Task.query.get(task_id)
        if task:
            task.status = 'completed'
            task.result = json.dumps(result, ensure_ascii=False)
            task.completed_at = datetime.now()
            self.db.session.commit()
        
        # 更新所有步骤
        steps = TaskStep.query.filter_by(task_id=task_id).all()
        for step in steps:
            if step.status == 'processing':
                step.status = 'completed'
                step.completed_at = datetime.now()
        self.db.session.commit()
    
    # ============ 账号管理接口 ============
    
    def get_accounts(self, platform: str = None) -> List[Dict]:
        """获取账号列表"""
        if self.account_service:
            return self.account_service.get_accounts(platform)
        return []
    
    def get_default_account(self) -> Optional[Dict]:
        """获取默认账号"""
        if self.account_service:
            accounts = self.account_service.get_accounts()
            for acc in accounts:
                if acc.get('is_default'):
                    return acc
            return accounts[0] if accounts else None
        return None
    
    def publish_video(self, task_id: str, account_id: int = None) -> Dict[str, Any]:
        """
        发布视频到账号
        
        Args:
            task_id: 任务ID
            account_id: 账号ID（可选，不指定则使用默认账号）
        
        Returns:
            发布结果
        """
        self.log(f"开始发布视频: task_id={task_id}, account_id={account_id}")
        
        # 加载任务结果
        result = self.load_result(task_id)
        if not result:
            return {'status': 'error', 'message': '任务不存在'}
        
        # 获取账号
        account = None
        if account_id and self.account_service:
            account = self.account_service.get_account(account_id)
        if not account:
            account = self.get_default_account()
        
        if not account:
            return {'status': 'error', 'message': '没有可用账号'}
        
        # 获取发布配置
        publish_config = result.get('results', {}).get('video', {}).get('publish_config', {})
        
        # 模拟发布（实际需要接入各平台API）
        publish_result = {
            'status': 'success',
            'message': f'视频已发布到 {account["name"]} ({account["platform"]})',
            'account': account,
            'publish_time': datetime.now().isoformat(),
            'video_info': {
                'title': result.get('results', {}).get('content', {}).get('recommended_title', ''),
                'platform': account['platform'],
                'video_type': result.get('results', {}).get('video', {}).get('video_type', '')
            },
            'publish_config': publish_config,
            'note': '当前为模拟发布，实际需要接入平台API'
        }
        
        self.log(f"视频发布成功: {account['name']}")
        
        return publish_result
    
    # ============ 简化接口 ============
    
    def create_video_pipeline(self, topic: str, platform: str = '抖音', style: str = '轻松幽默') -> Dict:
        """
        一键视频生成流程
        """
        instruction = f"为 {topic} 制作一个 {platform} 短视频，风格：{style}"
        context = {
            'platforms': [platform],
            'style': style,
            'hotspot': {'title': topic},  # 直接把 topic 传给 writer，避免从 message 解析出错
        }
        return self.process(instruction, context)
    
    def find_hotspots(self, platforms: List[str] = None, keywords: List[str] = None) -> List[Dict]:
        """快速查找热点"""
        context = {
            'platforms': platforms or ['抖音', '微博'],
            'keywords': keywords or []
        }
        result = self.hotbot.process("查找热点", context)
        return result.get('recommendations', [])
    
    def create_content(self, topic: str, platform: str = '抖音', style: str = '轻松幽默') -> Dict:
        """快速生成文案"""
        return self.writer.create_copy(topic, platform, style)
    
    def create_video_plan(self, title: str, script: str, platform: str = '抖音') -> Dict:
        """快速生成视频方案"""
        return self.editor.create_video(title, script, platform)
