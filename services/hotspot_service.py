"""热点服务 - 直接爬取各平台热榜"""
import requests
import json
from datetime import datetime
from typing import List, Dict
from urllib.parse import unquote


class HotspotService:

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Referer': 'https://www.baidu.com/',
        }

    # ------------------------------------------------------------------
    # 百度热搜（稳定可用）
    # ------------------------------------------------------------------
    def get_baidu_hot(self, limit: int = 50) -> List[Dict]:
        try:
            url = 'https://top.baidu.com/api/board?platform=wise&tab=realtime'
            r = requests.get(url, headers=self.headers, timeout=10)
            cards = r.json().get('data', {}).get('cards', [{}])[0].get('content', [])
            result = []
            rank = 1
            for item in cards:
                for entry in (item.get('content') or [item]):
                    word = entry.get('word', '')
                    if not word:
                        continue
                    hot_tag = entry.get('hotTag', '0')
                    trend = 'up' if hot_tag == '1' else ('stable' if hot_tag == '0' else 'up')
                    result.append({
                        'title': word,
                        'hot_value': (50 - rank) * 10000,
                        'rank': rank,
                        'trend': trend,
                        'platform': '百度',
                        'url': entry.get('url', f'https://www.baidu.com/s?wd={word}'),
                        'fetched_at': datetime.now().isoformat(),
                    })
                    rank += 1
                    if rank > limit:
                        break
                if rank > limit:
                    break
            print(f'[HotspotService] 百度热搜获取 {len(result)} 条')
            return result
        except Exception as e:
            print(f'[HotspotService] 百度热搜失败: {e}')
            return []

    # ------------------------------------------------------------------
    # B站热门（稳定可用）
    # ------------------------------------------------------------------
    def get_bilibili_hot(self, limit: int = 50) -> List[Dict]:
        try:
            url = f'https://api.bilibili.com/x/web-interface/popular?ps={min(limit, 50)}&pn=1'
            r = requests.get(url, headers={**self.headers, 'Referer': 'https://www.bilibili.com/'}, timeout=10)
            items = r.json().get('data', {}).get('list', [])
            result = []
            for i, item in enumerate(items[:limit]):
                stat = item.get('stat', {})
                result.append({
                    'title': item.get('title', ''),
                    'hot_value': stat.get('view', 0),
                    'rank': i + 1,
                    'trend': 'stable',
                    'platform': 'B站',
                    'url': f"https://www.bilibili.com/video/{item.get('bvid', '')}",
                    'fetched_at': datetime.now().isoformat(),
                })
            print(f'[HotspotService] B站热门获取 {len(result)} 条')
            return result
        except Exception as e:
            print(f'[HotspotService] B站热门失败: {e}')
            return []

    # ------------------------------------------------------------------
    # 微博热搜（需要 cookie，失败则跳过）
    # ------------------------------------------------------------------
    def get_weibo_hot(self, limit: int = 50) -> List[Dict]:
        try:
            url = 'https://weibo.com/ajax/side/hotSearch'
            r = requests.get(url, headers={**self.headers, 'Referer': 'https://weibo.com/'}, timeout=10)
            if r.status_code != 200:
                raise Exception(f'HTTP {r.status_code}')
            data = r.json().get('data', {}).get('realtime', [])
            result = []
            for i, item in enumerate(data[:limit]):
                word = item.get('word', '')
                if not word:
                    continue
                result.append({
                    'title': word,
                    'hot_value': item.get('num', 0),
                    'rank': i + 1,
                    'trend': 'up' if item.get('is_new') else 'stable',
                    'platform': '微博',
                    'url': f'https://s.weibo.com/weibo?q=%23{word}%23',
                    'fetched_at': datetime.now().isoformat(),
                })
            print(f'[HotspotService] 微博热搜获取 {len(result)} 条')
            return result
        except Exception as e:
            print(f'[HotspotService] 微博热搜失败: {e}，改用百度热搜替代')
            return self.get_baidu_hot(limit)

    # ------------------------------------------------------------------
    # 知乎热榜（需要 cookie，失败则用百度替代）
    # ------------------------------------------------------------------
    def get_zhihu_hot(self, limit: int = 50) -> List[Dict]:
        try:
            url = f'https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit={limit}'
            r = requests.get(url, headers={**self.headers, 'Referer': 'https://www.zhihu.com/'}, timeout=10)
            if r.status_code != 200:
                raise Exception(f'HTTP {r.status_code}')
            items = r.json().get('data', [])
            result = []
            for i, item in enumerate(items[:limit]):
                target = item.get('target', {})
                title = target.get('title', '')
                if not title:
                    continue
                result.append({
                    'title': title,
                    'hot_value': item.get('detail_text', '0').replace(' 万热度', '0000').replace(' 热度', ''),
                    'rank': i + 1,
                    'trend': 'stable',
                    'platform': '知乎',
                    'url': f"https://www.zhihu.com/question/{target.get('id', '')}",
                    'fetched_at': datetime.now().isoformat(),
                })
            print(f'[HotspotService] 知乎热榜获取 {len(result)} 条')
            return result
        except Exception as e:
            print(f'[HotspotService] 知乎热榜失败: {e}，改用百度热搜替代')
            return self.get_baidu_hot(limit)

    # ------------------------------------------------------------------
    # 抖音热榜（需要登录，失败则用百度替代）
    # ------------------------------------------------------------------
    def get_douyin_hot(self, limit: int = 50) -> List[Dict]:
        try:
            url = 'https://www.douyin.com/aweme/v1/web/hot/search/list/'
            r = requests.get(url, headers={**self.headers, 'Referer': 'https://www.douyin.com/'}, timeout=10)
            if r.status_code != 200 or not r.text.strip():
                raise Exception(f'HTTP {r.status_code} 空响应')
            items = r.json().get('data', {}).get('word_list', [])
            result = []
            for i, item in enumerate(items[:limit]):
                result.append({
                    'title': item.get('word', ''),
                    'hot_value': item.get('hot_value', 0),
                    'rank': i + 1,
                    'trend': 'up' if item.get('event_type') == 1 else 'stable',
                    'platform': '抖音',
                    'url': f"https://www.douyin.com/search/{item.get('word', '')}",
                    'fetched_at': datetime.now().isoformat(),
                })
            if result:
                print(f'[HotspotService] 抖音热榜获取 {len(result)} 条')
                return result
            raise Exception('返回数据为空')
        except Exception as e:
            print(f'[HotspotService] 抖音热榜失败: {e}，改用百度热搜替代')
            return self.get_baidu_hot(limit)

    # ------------------------------------------------------------------
    # 获取所有平台
    # ------------------------------------------------------------------
    def get_all_hot(self, platforms: List[str] = None) -> Dict[str, List[Dict]]:
        if platforms is None:
            platforms = ['百度', 'B站', '微博', '知乎']
        result = {}
        fetchers = {
            '百度': self.get_baidu_hot,
            'B站': self.get_bilibili_hot,
            '微博': self.get_weibo_hot,
            '知乎': self.get_zhihu_hot,
            '抖音': self.get_douyin_hot,
        }
        for p in platforms:
            if p in fetchers:
                result[p] = fetchers[p]()
        return result

    def search_hotspots(self, keyword: str, platforms: List[str] = None) -> List[Dict]:
        all_hot = self.get_all_hot(platforms)
        results = []
        for platform, hotspots in all_hot.items():
            for spot in hotspots:
                if keyword.lower() in spot.get('title', '').lower():
                    results.append(spot)
        return results


hotspot_service = HotspotService()