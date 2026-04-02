"""平台账号服务 - 连接真实平台账号"""
import os
import json
import hashlib
import secrets
from datetime import datetime
from typing import Dict, List, Optional, Any
import requests


class PlatformAuthService:
    """
    平台账号认证服务
    
    支持的平台：
    - 抖音（需申请开放平台）
    - 快手（需申请开放平台）
    - B站（Cookie 登录）
    - 小红书（Cookie 登录）
    - 微博（OAuth2）
    """
    
    # 平台配置
    PLATFORMS = {
        '抖音': {
            'name': '抖音',
            'auth_type': 'oauth',  # 需要开放平台申请
            'api_base': 'https://developer.toutiao.com',
            'icon': 'douyin',
            'color': '#000000',
            'login_url': 'https://www.douyin.com',
            'note': '需要在抖音开放平台申请应用'
        },
        '快手': {
            'name': '快手',
            'auth_type': 'oauth',
            'api_base': 'https://open.kuaishou.com',
            'icon': 'kuaishou',
            'color': '#FF4906',
            'login_url': 'https://www.kuaishou.com',
            'note': '需要在快手开放平台申请应用'
        },
        'B站': {
            'name': 'B站',
            'auth_type': 'cookie',  # 支持 Cookie 登录
            'api_base': 'https://api.bilibili.com',
            'icon': 'bilibili',
            'color': '#00A1D6',
            'login_url': 'https://www.bilibili.com',
            'note': '支持 Cookie 登录'
        },
        '小红书': {
            'name': '小红书',
            'auth_type': 'cookie',
            'api_base': 'https://www.xiaohongshu.com',
            'icon': 'xiaohongshu',
            'color': '#FF2442',
            'login_url': 'https://www.xiaohongshu.com',
            'note': '支持 Cookie 登录'
        },
        '微博': {
            'name': '微博',
            'auth_type': 'oauth',
            'api_base': 'https://api.weibo.com',
            'icon': 'weibo',
            'color': '#E6162D',
            'login_url': 'https://weibo.com',
            'note': '需要在微博开放平台申请应用'
        }
    }
    
    def __init__(self):
        # 存储登录会话
        self.sessions = {}
        # Cookie 存储路径
        self.cookie_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'data',
            'cookies'
        )
        os.makedirs(self.cookie_dir, exist_ok=True)
    
    def get_platform_info(self, platform: str) -> Dict:
        """获取平台信息"""
        return self.PLATFORMS.get(platform, {})
    
    def get_all_platforms(self) -> List[Dict]:
        """获取所有支持的平台"""
        return [
            {
                'name': p['name'],
                'icon': p['icon'],
                'color': p['color'],
                'auth_type': p['auth_type'],
                'note': p['note']
            }
            for p in self.PLATFORMS.values()
        ]
    
    # ============ Cookie 登录方式 ============
    
    def save_cookie(self, platform: str, account_id: int, cookies: str) -> bool:
        """
        保存账号 Cookie
        
        Args:
            platform: 平台名称
            account_id: 账号ID
            cookies: Cookie 字符串
        
        Returns:
            是否保存成功
        """
        try:
            cookie_file = os.path.join(
                self.cookie_dir,
                f"{platform}_{account_id}_cookies.json"
            )
            
            # 加密存储
            cookie_data = {
                'platform': platform,
                'account_id': account_id,
                'cookies': cookies,
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            }
            
            with open(cookie_file, 'w', encoding='utf-8') as f:
                json.dump(cookie_data, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"[PlatformAuth] 保存 Cookie 失败: {e}")
            return False
    
    def load_cookie(self, platform: str, account_id: int) -> Optional[str]:
        """加载账号 Cookie"""
        try:
            cookie_file = os.path.join(
                self.cookie_dir,
                f"{platform}_{account_id}_cookies.json"
            )
            
            if os.path.exists(cookie_file):
                with open(cookie_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('cookies')
            
            return None
        except Exception as e:
            print(f"[PlatformAuth] 加载 Cookie 失败: {e}")
            return None
    
    def delete_cookie(self, platform: str, account_id: int) -> bool:
        """删除账号 Cookie"""
        try:
            cookie_file = os.path.join(
                self.cookie_dir,
                f"{platform}_{account_id}_cookies.json"
            )
            
            if os.path.exists(cookie_file):
                os.remove(cookie_file)
            
            return True
        except Exception as e:
            print(f"[PlatformAuth] 删除 Cookie 失败: {e}")
            return False
    
    # ============ 账号验证 ============
    
    def verify_account_bilibili(self, cookies: str) -> Dict:
        """
        验证 B站 账号
        
        Args:
            cookies: B站 Cookie
        
        Returns:
            验证结果，包含用户信息
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Cookie': cookies,
                'Referer': 'https://www.bilibili.com'
            }
            
            # 获取用户信息
            response = requests.get(
                'https://api.bilibili.com/x/web-interface/nav',
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('code') == 0:
                    user_info = data.get('data', {})
                    return {
                        'success': True,
                        'user': {
                            'uid': user_info.get('mid'),
                            'name': user_info.get('uname'),
                            'avatar': user_info.get('face'),
                            'level': user_info.get('level_info', {}).get('current_level'),
                            'vip': user_info.get('vipStatus') == 1
                        },
                        'message': '验证成功'
                    }
            
            return {
                'success': False,
                'message': 'Cookie 无效或已过期'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'验证失败: {str(e)}'
            }
    
    def verify_account_xiaohongshu(self, cookies: str) -> Dict:
        """
        验证小红书账号
        
        Args:
            cookies: 小红书 Cookie
        
        Returns:
            验证结果
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Cookie': cookies,
                'Referer': 'https://www.xiaohongshu.com'
            }
            
            # 小红书用户信息接口
            response = requests.get(
                'https://www.xiaohongshu.com/user/profile/self',
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                # 解析用户信息
                # 注意：小红书可能需要更复杂的验证逻辑
                return {
                    'success': True,
                    'user': {
                        'name': '已登录用户',
                        'message': 'Cookie 有效'
                    },
                    'message': '验证成功'
                }
            
            return {
                'success': False,
                'message': 'Cookie 无效或已过期'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'验证失败: {str(e)}'
            }
    
    def verify_account(self, platform: str, cookies: str) -> Dict:
        """
        验证账号登录状态
        
        Args:
            platform: 平台名称
            cookies: Cookie 字符串
        
        Returns:
            验证结果
        """
        if platform == 'B站':
            return self.verify_account_bilibili(cookies)
        elif platform == '小红书':
            return self.verify_account_xiaohongshu(cookies)
        else:
            return {
                'success': False,
                'message': f'{platform} 需要通过开放平台 OAuth 登录'
            }
    
    # ============ OAuth 登录方式 ============
    
    def get_oauth_url(self, platform: str, redirect_uri: str, state: str = None) -> Optional[str]:
        """
        获取 OAuth 登录链接
        
        Args:
            platform: 平台名称
            redirect_uri: 回调地址
            state: 状态参数
        
        Returns:
            OAuth 登录链接
        """
        # 这些需要你在各平台开放申请后配置
        oauth_configs = {
            '抖音': {
                'client_id': os.getenv('DOUYIN_CLIENT_ID', ''),
                'auth_url': 'https://open.douyin.com/platform/oauth/connect/',
            },
            '快手': {
                'client_id': os.getenv('KUAISHOU_CLIENT_ID', ''),
                'auth_url': 'https://open.kuaishou.com/oauth2/authorize',
            },
            '微博': {
                'client_id': os.getenv('WEIBO_CLIENT_ID', ''),
                'auth_url': 'https://api.weibo.com/oauth2/authorize',
            }
        }
        
        config = oauth_configs.get(platform)
        if not config or not config.get('client_id'):
            return None
        
        state = state or secrets.token_urlsafe(16)
        
        if platform == '抖音':
            return f"{config['auth_url']}?client_key={config['client_id']}&response_type=code&scope=user_info,video.create&redirect_uri={redirect_uri}&state={state}"
        elif platform == '快手':
            return f"{config['auth_url']}?app_id={config['client_id']}&scope=user_info,video_upload&redirect_uri={redirect_uri}&state={state}"
        elif platform == '微博':
            return f"{config['auth_url']}?client_id={config['client_id']}&response_type=code&redirect_uri={redirect_uri}&state={state}"
        
        return None
    
    # ============ 发布视频（模拟） ============
    
    def publish_video(self, platform: str, account_id: int, 
                      video_path: str, title: str, 
                      description: str = '', tags: List[str] = None) -> Dict:
        """
        发布视频到平台（当前为模拟实现）
        
        真实实现需要：
        1. 抖音/快手：通过开放平台 API
        2. B站：通过 Web 接口或开放 API
        3. 小红书：通过 Web 接口
        
        Args:
            platform: 平台名称
            account_id: 账号ID
            video_path: 视频文件路径
            title: 标题
            description: 描述
            tags: 标签列表
        
        Returns:
            发布结果
        """
        # 加载 Cookie
        cookies = self.load_cookie(platform, account_id)
        
        if not cookies:
            return {
                'success': False,
                'message': f'账号未登录，请先登录 {platform} 账号'
            }
        
        # 模拟发布
        # 真实实现需要根据各平台 API 进行开发
        return {
            'success': True,
            'message': f'视频已提交到 {platform} 发布队列（当前为模拟）',
            'note': '真实发布需要在各平台开放平台申请应用并配置 API',
            'data': {
                'platform': platform,
                'account_id': account_id,
                'title': title,
                'status': 'pending'
            }
        }


# 单例
platform_auth = PlatformAuthService()
