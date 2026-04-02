"""Hotbot 热点猎手 - 热点挖掘Agent"""
import json
from datetime import datetime
from typing import Dict, Any, Optional, List

from .base_agent import BaseAgent


class HotbotAgent(BaseAgent):
    """
    Hotbot 热点猎手
    
    职责：
    1. 抓取多平台热点数据（微博、抖音、知乎、B站等）
    2. 分析热点趋势和潜力
    3. 筛选适合短视频创作的选题
    4. 生成热点报告推荐给 BOSS
    
    工作流程：
    - 接收 BOSS 的抓取指令
    - 调用热点服务获取各平台数据
    - 分析数据，计算潜力分数
    - 返回推荐热点给 BOSS
    """
    
    def __init__(self, db=None, hotspot_service=None):
        super().__init__('hotbot', 'Hotbot 热点猎手', '负责热点挖掘与分析', db)
        self.hotspot_service = hotspot_service
        
        # 平台配置
        self.platforms = {
            '微博': {'priority': 1, 'category_weight': {'娱乐': 1.5, '社会': 1.3, '科技': 1.0}},
            '抖音': {'priority': 1, 'category_weight': {'娱乐': 1.5, '生活': 1.3, '美食': 1.2}},
            'B站': {'priority': 2, 'category_weight': {'科技': 1.5, '游戏': 1.4, '知识': 1.3}},
            '知乎': {'priority': 2, 'category_weight': {'知识': 1.5, '社会': 1.2, '科技': 1.2}},
            '小红书': {'priority': 2, 'category_weight': {'生活': 1.5, '美食': 1.4, '旅行': 1.3}}
        }
        
        # 分类关键词
        self.category_keywords = {
            '娱乐': ['明星', '电影', '电视剧', '综艺', '演员', '歌手', '官宣', '恋情', '分手'],
            '科技': ['AI', '手机', '电脑', '科技', '数码', '互联网', '软件', 'App', '新品'],
            '生活': ['生活', '日常', '家居', '穿搭', '护肤', '美妆', '健身'],
            '美食': ['美食', '餐厅', '菜谱', '做饭', '探店', '吃货', '网红店'],
            '旅行': ['旅行', '旅游', '景点', '攻略', '打卡', '网红地'],
            '知识': ['科普', '知识', '学习', '技巧', '教程', '干货', '方法'],
            '社会': ['热搜', '新闻', '事件', '社会', '争议', '话题'],
            '游戏': ['游戏', '电竞', '玩家', '手游', '网游', '直播']
        }
    
    def process(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理热点挖掘任务
        
        Args:
            message: 指令消息
            context: 上下文，包含:
                - task_id: 任务ID
                - platforms: 指定平台列表（可选）
                - keywords: 关键词过滤（可选）
                - limit: 返回数量限制（可选）
        
        Returns:
            热点挖掘结果，包含:
                - hotspots: 热点列表
                - recommendations: 推荐选题
                - analysis: 趋势分析
        """
        self.log(f"开始热点挖掘任务: {message[:50]}...")
        
        task_id = context.get('task_id', f"hotspot_{datetime.now().strftime('%Y%m%d_%H%M%S')}") if context else f"hotspot_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        platforms = context.get('platforms', []) if context else []
        keywords = context.get('keywords', []) if context else []
        limit = context.get('limit', 20) if context else 20
        
        # 解析指令中的平台和关键词
        parsed_platforms = self._parse_platforms(message) if not platforms else platforms
        parsed_keywords = self._parse_keywords(message) if not keywords else keywords
        
        # 抓取热点
        all_hotspots = self._fetch_hotspots(parsed_platforms)
        
        # 过滤和排序
        filtered_hotspots = self._filter_hotspots(all_hotspots, parsed_keywords)
        scored_hotspots = self._score_hotspots(filtered_hotspots)
        top_hotspots = scored_hotspots[:limit]
        
        # 分析趋势
        trend_analysis = self._analyze_trends(scored_hotspots)
        
        # 生成推荐
        recommendations = self._generate_recommendations(top_hotspots)
        
        result = {
            'task_id': task_id,
            'agent': 'hotbot',
            'timestamp': datetime.now().isoformat(),
            'status': 'completed',
            'summary': {
                'total_fetched': len(all_hotspots),
                'after_filter': len(filtered_hotspots),
                'returned': len(top_hotspots)
            },
            'platforms': parsed_platforms,
            'keywords': parsed_keywords,
            'hotspots': top_hotspots,
            'trend_analysis': trend_analysis,
            'recommendations': recommendations
        }
        
        self.log(f"热点挖掘完成: 获取 {len(all_hotspots)} 条，筛选后 {len(top_hotspots)} 条推荐")
        self.save_result(task_id, result)
        
        return result
    
    def _parse_platforms(self, message: str) -> List[str]:
        """从消息中解析平台"""
        found = []
        for platform in self.platforms.keys():
            if platform in message:
                found.append(platform)
        return found if found else list(self.platforms.keys())[:3]  # 默认前3个
    
    def _parse_keywords(self, message: str) -> List[str]:
        """从消息中解析关键词"""
        # 简单实现：提取引号内的关键词
        import re
        keywords = re.findall(r'["\']([^"\']+)["\']', message)
        return keywords
    
    def _fetch_hotspots(self, platforms: List[str]) -> List[Dict[str, Any]]:
        """抓取各平台热点"""
        all_hotspots = []
        
        if self.hotspot_service:
            # 使用真实热点服务
            try:
                hotspot_data = self.hotspot_service.get_all_hot(platforms)
                for platform, hotspots in hotspot_data.items():
                    for hp in hotspots:
                        hp['category'] = self._categorize_hotspot(hp.get('title', ''))
                        all_hotspots.append(hp)
            except Exception as e:
                self.log(f"热点服务调用失败: {e}", 'error')
                all_hotspots = self._get_mock_hotspots(platforms)
        else:
            # 使用模拟数据
            all_hotspots = self._get_mock_hotspots(platforms)
        
        return all_hotspots
    
    def _get_mock_hotspots(self, platforms: List[str]) -> List[Dict[str, Any]]:
        """生成模拟热点数据"""
        import random
        
        mock_data = {
            '微博': [
                {'title': 'AI技术突破引发行业变革', 'hot_value': 9800000, 'trend': 'rising'},
                {'title': '某明星官宣新剧定档', 'hot_value': 8500000, 'trend': 'hot'},
                {'title': '春季养生食谱推荐', 'hot_value': 3200000, 'trend': 'stable'},
                {'title': '新款手机发布会直播', 'hot_value': 5600000, 'trend': 'rising'},
                {'title': '职场生存技巧分享', 'hot_value': 2100000, 'trend': 'stable'},
            ],
            '抖音': [
                {'title': '网红美食探店挑战', 'hot_value': 7500000, 'trend': 'hot'},
                {'title': '健身打卡21天计划', 'hot_value': 4500000, 'trend': 'rising'},
                {'title': '生活小妙招合集', 'hot_value': 6200000, 'trend': 'stable'},
                {'title': '旅行Vlog拍摄技巧', 'hot_value': 3800000, 'trend': 'rising'},
                {'title': '美妆教程春季新品', 'hot_value': 5100000, 'trend': 'hot'},
            ],
            'B站': [
                {'title': '科技测评对比视频', 'hot_value': 4200000, 'trend': 'stable'},
                {'title': '游戏新版本攻略', 'hot_value': 6800000, 'trend': 'rising'},
                {'title': '知识科普深度解析', 'hot_value': 3500000, 'trend': 'stable'},
                {'title': '动漫新番推荐', 'hot_value': 5900000, 'trend': 'hot'},
                {'title': '编程入门教程', 'hot_value': 2800000, 'trend': 'stable'},
            ],
            '知乎': [
                {'title': '职场新人如何快速成长', 'hot_value': 2800000, 'trend': 'stable'},
                {'title': 'AI对未来就业的影响', 'hot_value': 4500000, 'trend': 'rising'},
                {'title': '考研备考经验分享', 'hot_value': 3200000, 'trend': 'stable'},
                {'title': '投资理财入门指南', 'hot_value': 3600000, 'trend': 'rising'},
            ],
            '小红书': [
                {'title': '春季穿搭灵感分享', 'hot_value': 5500000, 'trend': 'hot'},
                {'title': '网红打卡地推荐', 'hot_value': 4200000, 'trend': 'rising'},
                {'title': '居家好物开箱测评', 'hot_value': 3800000, 'trend': 'stable'},
                {'title': '减肥餐食谱分享', 'hot_value': 6100000, 'trend': 'hot'},
            ]
        }
        
        hotspots = []
        for i, platform in enumerate(platforms):
            if platform in mock_data:
                for hp in mock_data[platform]:
                    hotspots.append({
                        **hp,
                        'platform': platform,
                        'rank': len(hotspots) + 1,
                        'category': self._categorize_hotspot(hp['title']),
                        'fetched_at': datetime.now().isoformat()
                    })
        
        return hotspots
    
    def _categorize_hotspot(self, title: str) -> str:
        """根据标题分类热点"""
        for category, keywords in self.category_keywords.items():
            if any(kw in title for kw in keywords):
                return category
        return '综合'
    
    def _filter_hotspots(self, hotspots: List[Dict], keywords: List[str]) -> List[Dict]:
        """根据关键词过滤热点"""
        if not keywords:
            return hotspots
        
        filtered = []
        for hp in hotspots:
            title = hp.get('title', '')
            if any(kw.lower() in title.lower() for kw in keywords):
                filtered.append(hp)
        
        return filtered if filtered else hotspots  # 如果过滤后为空，返回原列表
    
    def _score_hotspots(self, hotspots: List[Dict]) -> List[Dict]:
        """计算热点潜力分数"""
        scored = []
        
        for hp in hotspots:
            # 基础分数（热度值归一化）
            base_score = min(100, hp.get('hot_value', 0) / 100000)
            
            # 趋势加分
            trend_bonus = {'rising': 15, 'hot': 20, 'new': 10, 'stable': 0, 'down': -10}
            trend_score = trend_bonus.get(hp.get('trend', 'stable'), 0)
            
            # 平台权重
            platform = hp.get('platform', '抖音')
            platform_config = self.platforms.get(platform, {'priority': 2})
            platform_score = (3 - platform_config.get('priority', 2)) * 5
            
            # 分类权重
            category = hp.get('category', '综合')
            category_weight = platform_config.get('category_weight', {}).get(category, 1.0)
            
            # 综合分数
            final_score = round((base_score + trend_score + platform_score) * category_weight, 1)
            
            hp['potential_score'] = final_score
            scored.append(hp)
        
        # 按分数排序
        scored.sort(key=lambda x: x['potential_score'], reverse=True)
        return scored
    
    def _analyze_trends(self, hotspots: List[Dict]) -> Dict[str, Any]:
        """分析热点趋势"""
        if not hotspots:
            return {'summary': '暂无数据', 'trending_categories': [], 'platforms': []}
        
        # 统计分类
        category_count = {}
        platform_count = {}
        trend_count = {'rising': 0, 'hot': 0, 'stable': 0, 'new': 0}
        
        for hp in hotspots:
            cat = hp.get('category', '综合')
            plat = hp.get('platform', '未知')
            trend = hp.get('trend', 'stable')
            
            category_count[cat] = category_count.get(cat, 0) + 1
            platform_count[plat] = platform_count.get(plat, 0) + 1
            trend_count[trend] = trend_count.get(trend, 0) + 1
        
        # 排序
        top_categories = sorted(category_count.items(), key=lambda x: x[1], reverse=True)[:5]
        top_platforms = sorted(platform_count.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'summary': f"共 {len(hotspots)} 个热点，{trend_count['rising'] + trend_count['hot']} 个上升趋势",
            'trending_categories': [{'category': c, 'count': n} for c, n in top_categories],
            'platforms': [{'platform': p, 'count': n} for p, n in top_platforms],
            'trend_distribution': trend_count
        }
    
    def _generate_recommendations(self, hotspots: List[Dict]) -> List[Dict[str, Any]]:
        """生成选题推荐"""
        recommendations = []
        
        for i, hp in enumerate(hotspots[:10]):
            rec = {
                'rank': i + 1,
                'title': hp.get('title', ''),
                'platform': hp.get('platform', ''),
                'category': hp.get('category', '综合'),
                'potential_score': hp.get('potential_score', 0),
                'hot_value': hp.get('hot_value', 0),
                'trend': hp.get('trend', 'stable'),
                'reason': self._generate_reason(hp),
                'suggested_angle': self._suggest_angle(hp),
                'url': hp.get('url', '')
            }
            recommendations.append(rec)
        
        return recommendations
    
    def _generate_reason(self, hotspot: Dict) -> str:
        """生成推荐理由"""
        trend = hotspot.get('trend', 'stable')
        score = hotspot.get('potential_score', 0)
        category = hotspot.get('category', '综合')
        
        reasons = []
        
        if trend in ['rising', 'hot']:
            reasons.append("热度上升趋势明显")
        elif trend == 'new':
            reasons.append("新晋热点，竞争较小")
        
        if score >= 80:
            reasons.append("综合评分优秀")
        elif score >= 60:
            reasons.append("综合评分良好")
        
        if category in ['娱乐', '生活', '科技']:
            reasons.append(f"{category}类内容受众广泛")
        
        return "，".join(reasons) if reasons else "适合创作"
    
    def _suggest_angle(self, hotspot: Dict) -> str:
        """建议创作角度"""
        category = hotspot.get('category', '综合')
        title = hotspot.get('title', '')
        
        angles = {
            '娱乐': '可以从事件解读、个人观点、对比分析角度切入',
            '科技': '建议从功能演示、使用体验、对比测评角度切入',
            '生活': '可以做成实用教程、经验分享、对比测评',
            '美食': '建议制作探店Vlog、教程分享、美食制作过程',
            '旅行': '可以制作攻略指南、Vlog记录、景点打卡',
            '知识': '建议从科普讲解、深度分析、实用技巧角度切入',
            '社会': '可以从多角度分析、观点讨论、延伸思考角度切入',
            '游戏': '建议制作攻略教程、精彩集锦、对比分析'
        }
        
        return angles.get(category, '可以从个人视角、经验分享、观点表达角度切入')
    
    def find_hotspots(self, keywords: List[str] = None, platform: str = None) -> List[Dict]:
        """供其他 Agent 调用的简化接口"""
        context = {
            'keywords': keywords or [],
            'platforms': [platform] if platform else []
        }
        result = self.process("查找热点", context)
        return result.get('recommendations', [])
