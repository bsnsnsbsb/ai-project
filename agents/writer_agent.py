"""Writer 文案创作者 - 文案生成Agent"""
import json
from datetime import datetime
from typing import Dict, Any, Optional, List

from .base_agent import BaseAgent


class WriterAgent(BaseAgent):
    """
    Writer 文案创作者
    
    职责：
    1. 根据热点生成视频文案/脚本
    2. 生成多个标题方案供选择
    3. 适配不同平台的文案风格
    4. 优化文案效果
    
    工作流程：
    - 接收 BOSS 分配的文案任务
    - 获取 Hotbot 提供的热点信息
    - 调用 AI 服务生成文案
    - 返回文案方案给 BOSS
    """
    
    def __init__(self, db=None, ai_service=None):
        super().__init__('writer', 'Writer 文案创作者', '负责文案创作与优化', db)
        self.ai_service = ai_service
        
        # 平台文案风格配置
        self.platform_styles = {
            '抖音': {
                'max_title_length': 30,
                'max_content_length': 150,
                'style': '轻松活泼，节奏快，多用网络流行语',
                'emoji_usage': 'high',
                'hashtag_count': 3,
                'duration': '30-60秒',
                'features': ['开头钩子', '节奏快', '互动引导']
            },
            '快手': {
                'max_title_length': 25,
                'max_content_length': 200,
                'style': '接地气，真实感强，情感共鸣',
                'emoji_usage': 'medium',
                'hashtag_count': 3,
                'duration': '45-90秒',
                'features': ['真实感', '情感共鸣', '生活化']
            },
            'B站': {
                'max_title_length': 40,
                'max_content_length': 500,
                'style': '知识性强，有深度，信息量大',
                'emoji_usage': 'low',
                'hashtag_count': 5,
                'duration': '60-300秒',
                'features': ['深度解析', '干货满满', '梗文化']
            },
            '小红书': {
                'max_title_length': 20,
                'max_content_length': 500,
                'style': '精致感，种草向，详细分享',
                'emoji_usage': 'high',
                'hashtag_count': 10,
                'duration': '60-180秒',
                'features': ['种草安利', '详细攻略', '精致图片']
            },
            '微博': {
                'max_title_length': 20,
                'max_content_length': 140,
                'style': '简洁有力，话题性强',
                'emoji_usage': 'low',
                'hashtag_count': 2,
                'duration': '15-60秒',
                'features': ['话题性', '转发传播', '热点追踪']
            }
        }
        
        # 文案模板
        self.templates = {
            'hook': [
                '今天给大家分享一个{topic}',
                '你们知道吗？{topic}',
                '最近{topic}火了，我来说说',
                '关于{topic}，90%的人都不知道',
                '{topic}，做对和做错差别太大了',
            ],
            'transition': [
                '但是，真相是什么呢？',
                '其实，背后另有隐情',
                '重点来了！',
                '接下来才是关键！',
                '很多人第一步就错了',
            ],
            'cta': [
                '觉得有用记得点赞收藏',
                '关注我，了解更多干货',
                '评论区说说你的看法',
                '转发给需要的朋友',
                '下期我们来聊聊{next_topic}',
            ]
        }
    
    def process(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理文案创作任务
        
        Args:
            message: 创作需求描述
            context: 上下文，包含:
                - task_id: 任务ID
                - hotspot: 热点信息（来自Hotbot）
                - platform: 目标平台
                - style: 文案风格
                - length: 内容长度
                - account_info: 账号信息
        
        Returns:
            文案创作结果
        """
        self.log(f"开始文案创作: {message[:50]}...")
        
        task_id = context.get('task_id', f"copy_{datetime.now().strftime('%Y%m%d_%H%M%S')}") if context else f"copy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 优先从 context 取主题（boss 传过来的最准确）
        hotspot = context.get('hotspot', {}) if context else {}
        if not hotspot and context and 'recommendations' in context:
            recs = context.get('recommendations', [])
            if recs:
                hotspot = recs[0]
        
        if hotspot and hotspot.get('title'):
            topic = hotspot['title']
            self.log(f"使用热点/用户主题: {topic}")
        else:
            # 兜底：从 message 里提取
            user_topic = self._extract_user_topic(message)
            topic = user_topic if user_topic else message[:50]
            self.log(f"从消息提取主题: {topic}")
        
        # 提取平台和风格
        platform = self._detect_platform(message, context)
        style = context.get('style', '轻松幽默') if context else '轻松幽默'
        length = context.get('length', '中等') if context else '中等'
        
        # 生成标题方案（使用提取的主题）
        titles = self._generate_titles({'title': topic}, platform, message)
        
        # 生成文案方案（使用提取的主题）
        scripts = self._generate_scripts({'title': topic}, platform, style, length, message)
        
        # 生成标签
        hashtags = self._generate_hashtags({'title': topic}, platform)
        
        # 生成封面文案
        cover_text = self._generate_cover_text({'title': topic}, platform)
        
        # 选择最佳方案
        best_title = titles[0] if titles else None
        best_script = scripts[0] if scripts else None
        
        result = {
            'task_id': task_id,
            'agent': 'writer',
            'timestamp': datetime.now().isoformat(),
            'status': 'completed',
            'hotspot': hotspot,
            'platform': platform,
            'style': style,
            'titles': titles,
            'scripts': scripts,
            'hashtags': hashtags,
            'cover_text': cover_text,
            'recommendation': {
                'title': best_title['content'] if best_title else '',
                'script_type': best_script['type'] if best_script else '',
                'estimated_duration': best_script['estimated_duration'] if best_script else '',
                'reason': f"标题采用{best_title['style']}风格，评分{best_title['score']}分；脚本采用{best_script['type']}风格" if best_title and best_script else ''
            }
        }
        
        self.log(f"文案创作完成: 生成 {len(titles)} 个标题，{len(scripts)} 个脚本")
        self.save_result(task_id, result)
        
        return result
    
    def _extract_user_topic(self, message: str) -> Optional[str]:
        """
        从用户消息中提取真正的主题
        
        例如：
        - "生成一个狗打恐龙的视频" -> "狗打恐龙"
        - "帮我制作一个猫咪跳舞的短视频" -> "猫咪跳舞"
        """
        import re
        
        # 常见的指令词和停用词
        stop_words = [
            '帮我', '帮我生成', '帮我制作', '帮我创建',
            '生成', '制作', '创建', '做一个', '一段',
            '短视频', '视频', '抖音', '快手', 'B站', '小红书',
            '轻松幽默', '专业严谨', '风格', '的', '一个'
        ]
        
        topic = message
        for word in stop_words:
            topic = topic.replace(word, '')
        
        # 清理多余空格和标点
        topic = re.sub(r'[，。！？、：；\u201c\u201d\u2018\u2019（）\s]+', ' ', topic).strip()
        
        # 如果提取后太短或为空，返回 None
        if len(topic) < 2:
            return None
        
        # 如果提取后的主题和原消息差不多长，说明没提取到有效主题
        if len(topic) > len(message) * 0.9:
            # 尝试提取关键内容（如"XX打XX"）
            match = re.search(r'([猫狗虎狮熊龙].{0,3}[打追跑跳玩吃])', message)
            if match:
                return match.group(1)
            return None
        
        return topic.strip()
    
    def _detect_platform(self, message: str, context: Optional[Dict]) -> str:
        """检测目标平台"""
        for platform in self.platform_styles.keys():
            if platform in message:
                return platform
        
        if context and 'platform' in context:
            return context['platform']
        
        return '抖音'  # 默认
    
    def _generate_titles(self, hotspot: Dict, platform: str, message: str) -> List[Dict]:
        """生成标题方案"""
        topic = hotspot.get('title', message[:30]) if hotspot else message[:30]
        style_config = self.platform_styles.get(platform, {})
        max_length = style_config.get('max_title_length', 30)
        
        titles = []
        
        # 不同风格的标题模板
        title_styles = [
            ('疑问式', ['{topic}？你真的了解吗？', '为什么{topic}？真相是什么？', '{topic}，有多少人做错了？']),
            ('数字式', ['关于{topic}，这3点你必须知道', '{topic}的5个秘诀，第3个最重要', '3分钟了解{topic}']),
            ('反转式', ['{topic}，很多人第一步就错了', '{topic}，做对和做错差别太大了', '你以为{topic}？其实不然']),
            ('干货式', ['{topic}完整攻略，建议收藏', '{topic}保姆级教程', '{topic}，一文讲透']),
            ('热点式', ['为什么{topic}突然火了？', '{topic}刷屏，我来解读', '{topic}背后，藏着什么？']),
            ('对比式', ['{topic}，做对和做错差别太大', '{topic}前后对比，差距惊人', '别人{topic}vs你{topic}']),
        ]
        
        for style, templates in title_styles:
            for template in templates:
                title = template.format(topic=topic[:20])
                
                # 检查长度
                if len(title) > max_length:
                    title = title[:max_length-3] + '...'
                
                # 评分
                score = self._score_title(title, platform)
                
                titles.append({
                    'style': style,
                    'content': title,
                    'char_count': len(title),
                    'score': score,
                    'highlight': '推荐' if score >= 80 else ''
                })
        
        # 去重并排序
        seen = set()
        unique_titles = []
        for t in titles:
            if t['content'] not in seen:
                seen.add(t['content'])
                unique_titles.append(t)
        
        unique_titles.sort(key=lambda x: x['score'], reverse=True)
        return unique_titles[:6]
    
    def _score_title(self, title: str, platform: str) -> int:
        """评分标题质量"""
        score = 60
        
        # 长度评估
        style_config = self.platform_styles.get(platform, {})
        max_length = style_config.get('max_title_length', 30)
        
        if len(title) <= max_length * 0.7:
            score += 10
        elif len(title) > max_length:
            score -= 15
        
        # 包含数字
        if any(c.isdigit() for c in title):
            score += 10
        
        # 包含疑问词
        if any(w in title for w in ['吗', '呢', '怎么', '为什么', '什么', '？']):
            score += 8
        
        # 包含吸引词
        attract_words = ['必须', '竟然', '原来', '真相', '秘密', '关键', '刷屏', '火了']
        if any(w in title for w in attract_words):
            score += 12
        
        # 包含行动词
        action_words = ['收藏', '关注', '点赞', '分享']
        if any(w in title for w in action_words):
            score += 5
        
        return min(100, max(0, score))
    
    def _generate_scripts(self, hotspot: Dict, platform: str, style: str, length: str, message: str) -> List[Dict]:
        """生成脚本方案"""
        topic = hotspot.get('title', message[:50]) if hotspot else message[:50]
        category = hotspot.get('category', '综合') if hotspot else '综合'
        
        style_config = self.platform_styles.get(platform, {})
        platform_duration = style_config.get('duration', '30-60秒')
        
        # 根据长度调整
        length_multiplier = {'短': 0.5, '中等': 1.0, '长': 1.5}.get(length, 1.0)
        
        scripts = []
        
        # 不同类型的脚本
        script_types = [
            {
                'type': '快节奏解说',
                'description': '节奏快，信息密度高，适合干货分享',
                'structure': ['钩子开头', '核心内容', '总结升华', '互动引导']
            },
            {
                'type': '故事叙述',
                'description': '故事化表达，情感共鸣强',
                'structure': ['场景引入', '冲突展示', '解决方案', '情感升华']
            },
            {
                'type': '互动话题',
                'description': '引导观众参与，评论区活跃',
                'structure': ['话题引入', '观点阐述', '互动提问', '号召行动']
            }
        ]
        
        for script_info in script_types:
            # 使用 AI 生成或模板生成
            if self.ai_service:
                content = self._generate_with_ai(topic, platform, style, script_info['type'])
            else:
                content = self._generate_with_template(topic, category, script_info['type'], platform)
            
            # 计算预估时长
            word_count = len(content)
            estimated_seconds = int(word_count / 3 * length_multiplier)  # 约3字/秒
            estimated_duration = f"{estimated_seconds}-{estimated_seconds + 15}秒"
            
            scripts.append({
                'type': script_info['type'],
                'description': script_info['description'],
                'structure': script_info['structure'],
                'content': content,
                'word_count': word_count,
                'estimated_duration': estimated_duration,
                'suitable_for': self._get_suitable_platforms(script_info['type'])
            })
        
        return scripts
    
    def _generate_with_ai(self, topic: str, platform: str, style: str, script_type: str) -> str:
        """使用 AI 服务生成文案"""
        try:
            self.log(f"调用 AI 生成文案: topic={topic}, platform={platform}, style={style}, type={script_type}")
            
            # 直接调用 AI 服务生成文案
            result = self.ai_service.generate_copy(topic, platform, style)
            
            self.log(f"AI 返回结果类型: {type(result)}")
            self.log(f"AI 返回结果键: {result.keys() if isinstance(result, dict) else 'N/A'}")
            
            # 获取脚本内容
            script = result.get('script', '')
            
            if script and not script.startswith('【请在'):
                self.log(f"AI 生成成功，文案长度: {len(script)}")
                return script
            else:
                self.log(f"AI 返回空内容或降级内容，使用模板生成", 'warning')
                return self._generate_with_template(topic, '综合', script_type, platform)
                
        except Exception as e:
            self.log(f"AI 生成失败: {e}", 'error')
            import traceback
            traceback.print_exc()
            return self._generate_with_template(topic, '综合', script_type, platform)
    
    def _generate_with_template(self, topic: str, category: str, script_type: str, platform: str) -> str:
        """使用模板生成文案"""
        import random
        
        hook = random.choice(self.templates['hook']).format(topic=topic[:30])
        transition = random.choice(self.templates['transition'])
        cta = random.choice(self.templates['cta'])
        
        if script_type == '快节奏解说':
            content = f"""{hook}

{topic}，我来快速给大家捋一捋：

第一点，这是近期最值得关注的变化，直接影响到我们的日常生活。

第二点，背后的原因其实很简单，就是需求升级带来的新趋势。

第三点，普通人怎么抓住这个机会？核心就是：行动、坚持、复盘。

{transition}

{cta}。"""
        
        elif script_type == '故事叙述':
            content = f"""{hook}

说一个真实的故事。

有个朋友，之前对{topic}完全不了解。后来他决定试一试，一开始也是一头雾水。

但是他没有放弃，慢慢摸索，终于找到了门道。

现在呢？他已经成为这方面的达人了。

{transition}

所以，{topic}这个事情，关键在于迈出第一步。

{cta}。"""
        
        else:  # 互动话题
            content = f"""{hook}

关于{topic}，大家怎么看？

我先说说我的观点。这个话题最近真的很火，背后反映的是大家对美好生活的追求。

你们有没有遇到过类似的情况？欢迎在评论区分享你的故事。

我看到好多朋友的评论都很有见地，说明大家对这个话题真的很关注。

{transition}

{cta}。"""
        
        return content.strip()
    
    def _generate_hashtags(self, hotspot: Dict, platform: str) -> List[str]:
        """生成话题标签"""
        hashtags = []
        
        category = hotspot.get('category', '综合') if hotspot else '综合'
        topic_title = hotspot.get('title', '') if hotspot else ''
        
        # 分类标签
        category_tags = {
            '娱乐': ['#娱乐热点', '#明星八卦', '#综艺'],
            '科技': ['#科技资讯', '#数码测评', '#AI'],
            '生活': ['#生活小妙招', '#日常分享', '#生活技巧'],
            '美食': ['#美食分享', '#探店', '#吃货日常'],
            '旅行': ['#旅行推荐', '#旅游攻略', '#景点打卡'],
            '知识': ['#知识分享', '#科普', '#干货'],
            '社会': ['#社会热点', '#话题讨论'],
            '游戏': ['#游戏', '#电竞', '#玩家日常']
        }
        
        # 获取分类标签
        tags = category_tags.get(category, ['#热门', '#推荐'])
        hashtags.extend(tags[:2])
        
        # 添加热门标签
        hashtags.extend(['#热门', '#推荐', '#短视频'])
        
        # 根据平台调整数量
        style_config = self.platform_styles.get(platform, {})
        max_tags = style_config.get('hashtag_count', 5)
        
        return hashtags[:max_tags]
    
    def _generate_cover_text(self, hotspot: Dict, platform: str) -> Dict[str, str]:
        """生成封面文案"""
        topic = hotspot.get('title', '') if hotspot else ''
        
        return {
            'main_text': topic[:15] if len(topic) > 15 else topic,
            'sub_text': '点击查看详情',
            'tag': '热门推荐'
        }
    
    def _get_suitable_platforms(self, script_type: str) -> List[str]:
        """获取适合的平台"""
        suitability = {
            '快节奏解说': ['抖音', '快手', '微博'],
            '故事叙述': ['抖音', '快手', 'B站', '小红书'],
            '互动话题': ['抖音', '快手', '小红书', '微博']
        }
        return suitability.get(script_type, list(self.platform_styles.keys()))
    
    def create_copy(self, topic: str, platform: str = '抖音', style: str = '轻松幽默') -> Dict:
        """供其他 Agent 调用的简化接口"""
        context = {
            'hotspot': {'title': topic},
            'platform': platform,
            'style': style
        }
        result = self.process(f"为 {topic} 创作文案", context)
        
        return {
            'title': result['recommendation']['title'],
            'script': result['scripts'][0]['content'] if result['scripts'] else '',
            'hashtags': result['hashtags'],
            'platform': platform
        }
