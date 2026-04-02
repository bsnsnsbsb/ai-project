"""Editor 视频制作师 - 视频生成Agent"""
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

from .base_agent import BaseAgent

load_dotenv()

# 视频生成时长配置（豆包视频最多15秒）
VIDEO_GENERATION_MAX_DURATION = min(int(os.getenv('VIDEO_GENERATION_DURATION', 10)), 15)


class EditorAgent(BaseAgent):
    """
    Editor 视频制作师
    
    职责：
    1. 根据文案生成视频制作方案
    2. 调用 AI 生成真实视频（MiniMax/Runway/Pika/可灵）
    3. 管理视频素材和模板
    4. 输出视频发布配置
    
    工作流程：
    - 接收 BOSS 分配的视频制作任务
    - 获取 Writer 提供的文案
    - 生成视频方案 + 调用AI生成视频
    - 返回视频资源给 BOSS
    """
    """
    Editor 视频制作师
    
    职责：
    1. 根据文案生成视频制作方案
    2. 生成AI视频（调用视频生成API）
    3. 管理视频素材和模板
    4. 输出视频发布配置
    
    工作流程：
    - 接收 BOSS 分配的视频制作任务
    - 获取 Writer 提供的文案
    - 生成视频方案/调用AI生成视频
    - 返回视频资源给 BOSS
    """
    
    def __init__(self, db=None, ai_service=None, video_generator=None):
        super().__init__('editor', 'Editor 视频制作师', '负责视频生成与制作', db)
        self.ai_service = ai_service
        self.video_generator = video_generator  # 视频生成服务
        
        # 视频类型配置
        self.video_types = {
            '解说类': {
                'duration': '30-60秒',
                'elements': ['背景音乐', '字幕', '转场特效', '封面图', '配音'],
                'difficulty': '简单',
                'description': '适合干货分享、知识科普类内容'
            },
            'Vlog类': {
                'duration': '60-120秒',
                'elements': ['背景音乐', '字幕', '滤镜', '封面图', '贴纸', '转场'],
                'difficulty': '中等',
                'description': '适合日常生活、旅行记录类内容'
            },
            '教程类': {
                'duration': '60-180秒',
                'elements': ['背景音乐', '字幕', '重点标注', '封面图', '分屏', '步骤提示'],
                'difficulty': '中等',
                'description': '适合教程攻略、技能分享类内容'
            },
            '剧情类': {
                'duration': '60-180秒',
                'elements': ['背景音乐', '音效', '字幕', '转场', '滤镜', '封面图', '特效'],
                'difficulty': '复杂',
                'description': '适合剧情演绎、情感表达类内容'
            }
        }
        
        # 平台视频规格
        self.platform_specs = {
            '抖音': {
                'resolution': '1080x1920',
                'aspect_ratio': '9:16',
                'max_duration': 300,
                'format': 'MP4',
                'max_size': '500MB',
                'fps': 30
            },
            '快手': {
                'resolution': '1080x1920',
                'aspect_ratio': '9:16',
                'max_duration': 600,
                'format': 'MP4',
                'max_size': '1GB',
                'fps': 30
            },
            'B站': {
                'resolution': '1920x1080',
                'aspect_ratio': '16:9',
                'max_duration': 3600,
                'format': 'MP4',
                'max_size': '4GB',
                'fps': 60
            },
            '小红书': {
                'resolution': '1080x1440',
                'aspect_ratio': '3:4',
                'max_duration': 900,
                'format': 'MP4',
                'max_size': '500MB',
                'fps': 30
            },
            '微博': {
                'resolution': '1280x720',
                'aspect_ratio': '16:9',
                'max_duration': 300,
                'format': 'MP4',
                'max_size': '500MB',
                'fps': 30
            }
        }
        
        # 视频模板库
        self.templates = {
            '解说类': {
                'scenes': [
                    {'type': 'title', 'duration': 2, 'elements': ['标题动画', '背景']},
                    {'type': 'content', 'duration': 5, 'elements': ['画面', '字幕']},
                    {'type': 'content', 'duration': 5, 'elements': ['画面', '字幕']},
                    {'type': 'content', 'duration': 5, 'elements': ['画面', '字幕']},
                    {'type': 'ending', 'duration': 3, 'elements': ['结尾动画', '引导']}
                ]
            },
            'Vlog类': {
                'scenes': [
                    {'type': 'intro', 'duration': 3, 'elements': ['开场镜头', '标题']},
                    {'type': 'main', 'duration': 10, 'elements': ['主画面', '配乐']},
                    {'type': 'highlight', 'duration': 8, 'elements': ['精彩镜头', '特效']},
                    {'type': 'outro', 'duration': 5, 'elements': ['结尾', '互动']}
                ]
            }
        }
    
    def process(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理视频制作任务
        
        Args:
            message: 制作需求
            context: 上下文，包含:
                - task_id: 任务ID
                - script: 文案内容（来自Writer）
                - title: 标题
                - platform: 目标平台
                - account_info: 账号信息
        
        Returns:
            视频制作结果
        """
        self.log(f"开始视频制作: {message[:50]}...")
        
        task_id = context.get('task_id', f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}") if context else f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 提取文案信息
        script_data = context.get('script', {}) if context else {}
        if isinstance(script_data, str):
            script_data = {'content': script_data}
        
        script_content = script_data.get('content', message)
        script_type = script_data.get('type', '快节奏解说')
        title = context.get('title', '') if context else ''
        
        # 提取平台
        platform = self._detect_platform(message, context)
        
        # 确定视频类型
        video_type = self._determine_video_type(script_content, script_type)
        
        # 获取平台规格
        platform_spec = self.platform_specs.get(platform, self.platform_specs['抖音'])
        
        # 创建视频方案
        video_plan = self._create_video_plan(
            task_id=task_id,
            title=title,
            script=script_content,
            video_type=video_type,
            platform=platform,
            platform_spec=platform_spec
        )
        
        # 生成分镜脚本
        storyboard = self._create_storyboard(script_content, video_type, platform_spec)
        
        # 生成素材清单
        materials = self._generate_materials_list(video_plan, storyboard)
        
        # 生成AI视频方案（模拟）
        ai_video_result = self._generate_ai_video(task_id, title, script_content, video_type, platform)
        
        # 生成发布配置
        publish_config = self._create_publish_config(platform, title, script_data)
        
        result = {
            'task_id': task_id,
            'agent': 'editor',
            'timestamp': datetime.now().isoformat(),
            'status': 'completed',
            'video_type': video_type,
            'platform': platform,
            'platform_spec': platform_spec,
            'video_plan': video_plan,
            'storyboard': storyboard,
            'materials': materials,
            'ai_video': ai_video_result,
            'publish_config': publish_config
        }
        
        self.log(f"视频方案完成: 类型={video_type}, 平台={platform}, 分镜数={len(storyboard)}")
        self.save_result(task_id, result)
        
        return result
    
    def _detect_platform(self, message: str, context: Optional[Dict]) -> str:
        """检测目标平台"""
        for platform in self.platform_specs.keys():
            if platform in message:
                return platform
        
        if context and 'platform' in context:
            return context['platform']
        
        return '抖音'
    
    def _determine_video_type(self, script: str, script_type: str) -> str:
        """确定视频类型"""
        type_mapping = {
            '快节奏解说': '解说类',
            '故事叙述': 'Vlog类',
            '互动话题': '解说类',
            '教程攻略': '教程类',
            '剧情演绎': '剧情类'
        }
        
        if script_type in type_mapping:
            return type_mapping[script_type]
        
        # 根据内容推断
        script_lower = script.lower()
        if '教程' in script_lower or '步骤' in script_lower or '怎么' in script_lower:
            return '教程类'
        if '故事' in script_lower or '经历' in script_lower:
            return 'Vlog类'
        if '剧情' in script_lower or '演绎' in script_lower:
            return '剧情类'
        
        return '解说类'
    
    def _create_video_plan(self, task_id: str, title: str, script: str, 
                          video_type: str, platform: str, platform_spec: Dict) -> Dict:
        """创建视频制作方案"""
        type_config = self.video_types.get(video_type, {})
        
        # 计算预估时长
        word_count = len(script)
        estimated_duration = max(15, min(180, word_count // 3))  # 约3字/秒
        
        plan = {
            'task_id': task_id,
            'title': title,
            'video_type': video_type,
            'platform': platform,
            'resolution': platform_spec['resolution'],
            'aspect_ratio': platform_spec['aspect_ratio'],
            'estimated_duration': f"{estimated_duration}-{estimated_duration + 15}秒",
            'format': platform_spec['format'],
            'fps': platform_spec['fps'],
            'elements': type_config.get('elements', []),
            'difficulty': type_config.get('difficulty', '简单'),
            'estimated_edit_time': self._estimate_edit_time(estimated_duration, video_type),
            'output_path': f"videos/{task_id}/output.mp4"
        }
        
        return plan
    
    def _create_storyboard(self, script: str, video_type: str, platform_spec: Dict) -> List[Dict]:
        """创建分镜脚本"""
        # 按段落分割
        paragraphs = [p.strip() for p in script.split('\n\n') if p.strip()]
        
        if not paragraphs:
            paragraphs = [script]
        
        scenes = []
        current_time = 0
        
        for i, para in enumerate(paragraphs):
            # 计算该段落的时长
            duration = max(3, len(para) // 3)  # 至少3秒
            
            scene = {
                'scene_number': i + 1,
                'start_time': current_time,
                'end_time': current_time + duration,
                'duration': duration,
                'narration': para,
                'visual_suggestion': self._suggest_visual(para, video_type),
                'elements': self._suggest_scene_elements(para, video_type),
                'notes': ''
            }
            scenes.append(scene)
            current_time += duration
        
        # 添加开头场景
        if scenes:
            intro_scene = {
                'scene_number': 0,
                'start_time': 0,
                'end_time': 3,
                'duration': 3,
                'narration': '',
                'visual_suggestion': '标题动画/封面展示',
                'elements': ['标题动画', '背景音乐淡入'],
                'notes': '开场钩子，吸引注意力'
            }
            scenes.insert(0, intro_scene)
            
            # 调整后续场景的时间
            for i, scene in enumerate(scenes[1:], 1):
                scene['scene_number'] = i
                scene['start_time'] += 3
                scene['end_time'] += 3
        
        # 添加结尾场景
        outro_scene = {
            'scene_number': len(scenes) + 1,
            'start_time': current_time + 3,
            'end_time': current_time + 8,
            'duration': 5,
            'narration': '记得点赞关注哦！',
            'visual_suggestion': '引导动画/二维码',
            'elements': ['结尾动画', '引导关注', '背景音乐淡出'],
            'notes': '行动号召'
        }
        scenes.append(outro_scene)
        
        return scenes
    
    def _suggest_visual(self, text: str, video_type: str) -> str:
        """建议画面内容"""
        suggestions = {
            '解说类': '相关素材画面/图文混排/动画演示',
            'Vlog类': '实拍镜头/第一视角/空镜素材',
            '教程类': '屏幕录制/步骤演示/对比画面',
            '剧情类': '剧情画面/表情演绎/场景切换'
        }
        return suggestions.get(video_type, '相关素材画面')
    
    def _suggest_scene_elements(self, text: str, video_type: str) -> List[str]:
        """建议分镜元素"""
        elements = ['字幕']
        
        # 根据内容添加元素建议
        if any(w in text for w in ['重点', '关键', '核心', '注意']):
            elements.append('重点标注动画')
        
        if any(w in text for w in ['第一', '第二', '第三', '首先', '其次']):
            elements.append('数字标签')
        
        if '?' in text or '？' in text:
            elements.append('疑问特效/问号动画')
        
        if any(w in text for w in ['点赞', '关注', '收藏', '转发']):
            elements.append('引导动画')
        
        # 根据视频类型添加
        type_elements = {
            '解说类': ['背景音乐', '转场特效'],
            'Vlog类': ['滤镜', '贴纸', '转场'],
            '教程类': ['重点标注', '步骤提示'],
            '剧情类': ['音效', '特效', '滤镜']
        }
        elements.extend(type_elements.get(video_type, []))
        
        return list(set(elements))
    
    def _estimate_edit_time(self, duration: int, video_type: str) -> str:
        """估算剪辑时间"""
        base_minutes = {
            '解说类': 10,
            'Vlog类': 20,
            '教程类': 25,
            '剧情类': 35
        }
        
        base = base_minutes.get(video_type, 15)
        total_minutes = base + duration // 10
        
        return f"{total_minutes}-{total_minutes + 10}分钟"
    
    def _generate_materials_list(self, video_plan: Dict, storyboard: List[Dict]) -> List[Dict]:
        """生成素材清单"""
        materials = []
        
        # 基础素材
        materials.append({
            'type': '视频素材',
            'description': '主画面素材',
            'source': '素材库/实拍/AI生成',
            'status': '待准备',
            'priority': '高'
        })
        
        materials.append({
            'type': '背景音乐',
            'description': '符合视频风格的BGM',
            'source': '音乐库',
            'status': '待选择',
            'priority': '高'
        })
        
        materials.append({
            'type': '字幕文件',
            'description': 'SRT字幕文件',
            'source': '根据文案生成',
            'status': '待制作',
            'priority': '高'
        })
        
        materials.append({
            'type': '封面图',
            'description': f"{video_plan['aspect_ratio']}比例封面",
            'source': '设计制作',
            'status': '待设计',
            'priority': '高'
        })
        
        # 根据分镜添加
        for scene in storyboard:
            for element in scene.get('elements', []):
                if element not in ['字幕', '背景音乐'] and not any(m['type'] == element for m in materials):
                    materials.append({
                        'type': element,
                        'description': f"场景{scene['scene_number']}使用",
                        'source': '特效库/素材库',
                        'status': '待选择',
                        'priority': '中'
                    })
        
        return materials
    
    def _generate_ai_video(self, task_id: str, title: str, script: str, 
                           video_type: str, platform: str) -> Dict[str, Any]:
        """生成AI视频"""
        output_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'videos',
            task_id
        )
        os.makedirs(output_dir, exist_ok=True)
        
        # 构建视频提示词
        video_prompt = self._build_video_prompt(title, script, video_type, platform)
        
        # 获取画面比例
        platform_spec = self.platform_specs.get(platform, {})
        aspect_ratio = platform_spec.get('aspect_ratio', '9:16')
        
        # 获取视频生成时长（豆包最多15秒）
        video_duration = VIDEO_GENERATION_MAX_DURATION
        
        # 尝试使用真实的视频生成服务
        video_result = None
        if self.video_generator and self.video_generator.is_configured():
            self.log(f"调用 {self.video_generator.current_provider} 生成视频...")
            self.log(f"提示词: {video_prompt[:100]}...")
            self.log(f"时长: {video_duration}秒")
            
            try:
                video_result = self.video_generator.generate_video(
                    prompt=video_prompt,
                    task_id=task_id,
                    aspect_ratio=aspect_ratio,
                    style=self._get_video_style(video_type),
                    duration=video_duration
                )
                
                if video_result.get('success'):
                    self.log(f"视频生成成功: {video_result.get('video_path', '')}")
                else:
                    self.log(f"视频生成失败: {video_result.get('error', '')}", 'warning')
            except Exception as e:
                self.log(f"视频生成异常: {str(e)}", 'error')
                video_result = {
                    'success': False,
                    'error': str(e)
                }
        else:
            # 检查配置状态
            if not self.video_generator:
                self.log("video_generator 未初始化", 'warning')
            elif not self.video_generator.is_configured():
                self.log(f"视频生成服务未配置，当前提供商: {self.video_generator.current_provider}", 'warning')
        
        # 保存项目配置
        project_config = {
            'task_id': task_id,
            'title': title,
            'script': script,
            'video_prompt': video_prompt,
            'video_type': video_type,
            'platform': platform,
            'aspect_ratio': aspect_ratio,
            'created_at': datetime.now().isoformat(),
            'status': 'completed' if video_result and video_result.get('success') else 'video_pending',
            'video_generation': video_result,
            'generation_params': {
                'style': self._get_video_style(video_type),
                'duration': video_duration,
                'aspect_ratio': aspect_ratio
            }
        }
        
        config_file = os.path.join(output_dir, 'project.json')
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(project_config, f, ensure_ascii=False, indent=2)
        
        # 如果视频生成成功
        if video_result and video_result.get('success'):
            return {
                'status': 'completed',
                'message': '视频生成成功！',
                'video_path': video_result.get('video_path'),
                'video_url': video_result.get('video_url'),
                'output_dir': output_dir,
                'config_file': config_file,
                'provider': video_result.get('provider'),
                'prompt': video_prompt,
                'duration': video_duration
            }
        
        # 返回配置信息（视频待生成）
        return {
            'status': 'configured',
            'message': '视频项目已配置，等待生成',
            'prompt': video_prompt,
            'output_dir': output_dir,
            'config_file': config_file,
            'estimated_time': f"{len(script) // 10}分钟",
            'video_generation': video_result,
            'duration': video_duration,
            'provider_options': [
                {'name': '豆包视频', 'description': '火山引擎AI视频生成，支持中文', 'pricing': '按秒计费', 'setup': '设置 DOUBAO_VIDEO_API_KEY'},
                {'name': 'MiniMax', 'description': '国产AI视频生成，支持中文提示词', 'pricing': '按秒计费', 'setup': '设置 MINIMAX_API_KEY'},
                {'name': '可灵', 'description': '快手旗下，效果优秀', 'pricing': '按次计费', 'setup': '设置 KLING_API_KEY'},
                {'name': 'Runway', 'description': '国际顶级AI视频生成', 'pricing': '按秒计费', 'setup': '设置 RUNWAY_API_KEY'}
            ]
        }
    
    def _get_video_style(self, video_type: str) -> str:
        """获取视频风格"""
        styles = {
            '解说类': 'professional, clean, informative, educational',
            'Vlog类': 'casual, warm, lifestyle, cinematic',
            '教程类': 'clear, step-by-step, educational, instructional',
            '剧情类': 'cinematic, dramatic, storytelling, emotional'
        }
        return styles.get(video_type, 'professional, cinematic')
    
    def _build_video_prompt(self, title: str, script: str, video_type: str, platform: str) -> str:
        """
        构建视频生成提示词
        
        根据标题、脚本、视频类型生成适合 AI 视频生成的提示词
        """
        # 提取关键内容
        style_desc = {
            '解说类': '新闻播报风格，专业背景，简洁画面',
            'Vlog类': '生活记录风格，自然光线，日常场景',
            '教程类': '教学演示风格，清晰步骤，重点标注',
            '剧情类': '电影叙事风格，情感表达，场景切换'
        }
        
        # 构建提示词
        prompt_parts = [
            f"视频类型：{video_type}",
            f"标题：{title}",
            f"风格要求：{style_desc.get(video_type, '自然流畅')}",
            f"平台：{platform}",
            f"内容概述：{script[:200]}..."
        ]
        
        return '\n'.join(prompt_parts)
    
    def _create_publish_config(self, platform: str, title: str, script_data: Dict) -> Dict:
        """创建发布配置"""
        # 最佳发布时间
        best_times = {
            '抖音': ['12:00-13:00', '18:00-20:00', '22:00-23:00'],
            '快手': ['12:00-13:00', '19:00-21:00', '22:00-23:00'],
            'B站': ['18:00-22:00', '周末12:00-14:00'],
            '小红书': ['7:00-9:00', '12:00-14:00', '20:00-22:00'],
            '微博': ['8:00-10:00', '12:00-14:00', '21:00-23:00']
        }
        
        # 标题长度限制
        title_limits = {
            '抖音': 30,
            '快手': 25,
            'B站': 80,
            '小红书': 20,
            '微博': 30
        }
        
        # 生成发布标题
        limit = title_limits.get(platform, 30)
        publish_title = title[:limit] if len(title) > limit else title
        
        return {
            'platform': platform,
            'title': publish_title,
            'description': script_data.get('content', '')[:200] if isinstance(script_data, dict) else '',
            'hashtags': script_data.get('hashtags', []) if isinstance(script_data, dict) else [],
            'best_publish_times': best_times.get(platform, ['12:00-14:00', '18:00-20:00']),
            'checklist': [
                {'item': '检查视频清晰度', 'done': False},
                {'item': '确认字幕无误', 'done': False},
                {'item': '添加话题标签', 'done': False},
                {'item': '设置封面图', 'done': False},
                {'item': '填写视频描述', 'done': False},
                {'item': '选择发布时间', 'done': False},
                {'item': '设置互动引导', 'done': False}
            ],
            'interactions': {
                'enable_comment': True,
                'enable_danmu': platform == 'B站',
                'enable_share': True,
                'auto_reply': '感谢观看，更多内容请关注！'
            }
        }
    
    def create_video(self, title: str, script: str, platform: str = '抖音') -> Dict:
        """供其他 Agent 调用的简化接口"""
        context = {
            'title': title,
            'script': {'content': script},
            'platform': platform
        }
        result = self.process(f"为 {title} 制作视频", context)
        
        return {
            'video_plan': result['video_plan'],
            'storyboard': result['storyboard'],
            'materials': result['materials'],
            'publish_config': result['publish_config']
        }
