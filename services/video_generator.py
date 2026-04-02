"""视频生成服务 - 支持多种 AI 视频生成 API"""
import os
import json
import time
import requests
from typing import Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class VideoGenerator:
    """
    AI 视频生成服务
    
    支持的平台：
    - 豆包视频生成 (doubao-seedance) - 推荐，火山引擎
    - MiniMax (video-01) - 国产
    - Runway (Gen-3)
    - Pika
    - 可灵 (Kling)
    """
    
    def __init__(self):
        # API 配置
        self.providers = {
            'doubao': {
                'api_key': os.getenv('DOUBAO_VIDEO_API_KEY', ''),
                'base_url': os.getenv('DOUBAO_VIDEO_BASE_URL', 'https://ark.cn-beijing.volces.com/api/v3'),
                'model': os.getenv('DOUBAO_VIDEO_MODEL', 'doubao-seedance-1-5-pro-251215')
            },
            'minimax': {
                'api_key': os.getenv('MINIMAX_API_KEY', ''),
                'group_id': os.getenv('MINIMAX_GROUP_ID', ''),
                'base_url': 'https://api.minimax.chat/v1',
                'model': 'video-01'
            },
            'runway': {
                'api_key': os.getenv('RUNWAY_API_KEY', ''),
                'base_url': 'https://api.runwayml.com/v1',
                'model': 'gen3'
            },
            'pika': {
                'api_key': os.getenv('PIKA_API_KEY', ''),
                'base_url': 'https://api.pika.art',
                'model': 'pika'
            },
            'kling': {
                'api_key': os.getenv('KLING_API_KEY', ''),
                'base_url': 'https://api.klingai.com/v1',
                'model': 'kling-v1'
            }
        }
        # 默认使用豆包（如果已配置）
        if self.providers['doubao'].get('api_key'):
            self.current_provider = 'doubao'
        elif self.providers['pika'].get('api_key'):
            self.current_provider = 'pika'
        elif self.providers['minimax'].get('api_key'):
            self.current_provider = 'minimax'
        elif self.providers['kling'].get('api_key'):
            self.current_provider = 'kling'
        elif self.providers['runway'].get('api_key'):
            self.current_provider = 'runway'
        else:
            self.current_provider = 'doubao'  # 默认
        
        self.output_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'videos'
        )
        os.makedirs(self.output_dir, exist_ok=True)
    
    def set_provider(self, provider: str):
        """设置视频生成服务提供商"""
        if provider in self.providers:
            self.current_provider = provider
    
    def is_configured(self) -> bool:
        """检查当前提供商是否已配置"""
        config = self.providers.get(self.current_provider, {})
        return bool(config.get('api_key'))
    
    # ============ 豆包视频生成（火山引擎）============
    
    def generate_video_doubao(self, prompt: str, task_id: str,
                               image_url: str = None,
                               duration: int = 5,
                               camera_fixed: bool = False,
                               watermark: bool = True) -> Dict:
        """
        使用豆包视频生成模型（火山引擎）
        
        Args:
            prompt: 视频描述/提示词
            task_id: 任务ID
            image_url: 图片URL（可选，用于图生视频）
            duration: 视频时长（秒）
            camera_fixed: 是否固定镜头
            watermark: 是否添加水印
        
        Returns:
            生成结果，包含视频URL或任务状态
        
        API文档: https://www.volcengine.com/docs/6791/1347773
        """
        config = self.providers['doubao']
        api_key = config.get('api_key')
        
        if not api_key:
            return {
                'success': False,
                'error': '豆包视频 API Key 未配置，请在 .env 中设置 DOUBAO_VIDEO_API_KEY',
                'hint': '获取 API Key: https://console.volcengine.com/ark'
            }
        
        try:
            url = f"{config['base_url']}/contents/generations/tasks"
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # 构建提示词，包含参数
            full_prompt = f"{prompt} --duration {duration} --camerafixed {str(camera_fixed).lower()} --watermark {str(watermark).lower()}"
            
            # 构建内容数组
            content = [
                {
                    "type": "text",
                    "text": full_prompt
                }
            ]
            
            # 如果有图片，添加图生视频支持
            if image_url:
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": image_url
                    }
                })
            
            payload = {
                "model": config['model'],
                "content": content
            }
            
            print(f"[豆包视频] 请求URL: {url}")
            print(f"[豆包视频] Model: {config['model']}")
            print(f"[豆包视频] Prompt: {prompt[:100]}...")
            
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            
            print(f"[豆包视频] 响应状态: {response.status_code}")
            
            if response.status_code in [200, 201]:
                result = response.json()
                print(f"[豆包视频] 响应内容: {json.dumps(result, ensure_ascii=False)[:500]}...")
                
                # 获取任务ID
                video_task_id = result.get('id') or result.get('task_id') or \
                               result.get('data', {}).get('id') or \
                               result.get('data', {}).get('task_id')
                
                # 检查是否直接返回视频
                video_url = result.get('video_url') or \
                           result.get('output_url') or \
                           result.get('data', {}).get('video_url') or \
                           result.get('result', {}).get('video_url')
                
                if video_url:
                    return self._download_and_save(video_url, task_id, 'doubao')
                
                if video_task_id:
                    # 保存任务信息
                    task_file = os.path.join(self.output_dir, task_id, 'video_task.json')
                    os.makedirs(os.path.dirname(task_file), exist_ok=True)
                    
                    with open(task_file, 'w', encoding='utf-8') as f:
                        json.dump({
                            'provider': 'doubao',
                            'task_id': video_task_id,
                            'prompt': prompt,
                            'image_url': image_url,
                            'status': 'processing',
                            'created_at': datetime.now().isoformat()
                        }, f, ensure_ascii=False, indent=2)
                    
                    # 轮询获取结果
                    return self._poll_doubao_task(video_task_id, task_id, api_key)
                
                return {
                    'success': True,
                    'status': 'submitted',
                    'raw_response': result,
                    'message': '请求已提交'
                }
            
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('error', {}).get('message', str(error_json))
                except:
                    pass
                
                return {
                    'success': False,
                    'error': f'豆包视频 API 错误 ({response.status_code})',
                    'detail': error_detail
                }
                
        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': '请求超时',
                'hint': '视频生成需要较长时间，请稍后重试'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    def _poll_doubao_task(self, video_task_id: str, task_id: str, 
                          api_key: str, max_wait: int = 600) -> Dict:
        """
        轮询豆包视频生成任务状态
        
        Args:
            video_task_id: 豆包返回的任务ID
            task_id: 本地任务ID
            api_key: API密钥
            max_wait: 最大等待时间（秒），默认10分钟
        """
        config = self.providers['doubao']
        url = f"{config['base_url']}/contents/generations/tasks/{video_task_id}"
        
        headers = {
            'Authorization': f'Bearer {api_key}'
        }
        
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    result = response.json()
                    status = result.get('status') or result.get('task_status')
                    
                    print(f"[豆包视频] 任务状态: {status}")
                    
                    if status in ['SUCCESS', 'completed', 'succeeded', 'done']:
                        video_url = result.get('video_url') or \
                                   result.get('output_url') or \
                                   result.get('data', {}).get('video_url') or \
                                   result.get('result', {}).get('video_url')
                        
                        if video_url:
                            return self._download_and_save(video_url, task_id, 'doubao')
                    
                    elif status in ['FAILED', 'failed', 'error']:
                        error_msg = result.get('error') or result.get('message') or '未知错误'
                        return {
                            'success': False,
                            'error': f'视频生成失败: {error_msg}',
                            'detail': result
                        }
                    
                    # 继续等待
                    time.sleep(5)
                
            except Exception as e:
                print(f"[豆包视频] 轮询出错: {e}")
                time.sleep(5)
        
        return {
            'success': False,
            'error': '视频生成超时',
            'task_id': video_task_id,
            'hint': '请稍后在任务列表中查看结果'
        }
    
    def generate_video_minimax(self, prompt: str, task_id: str, 
                                aspect_ratio: str = '9:16',
                                style: str = None) -> Dict:
        """
        使用 MiniMax Video-01 生成视频
        
        Args:
            prompt: 视频描述/提示词
            task_id: 任务ID
            aspect_ratio: 画面比例 (9:16 竖屏, 16:9 横屏, 1:1 方形)
            style: 风格（可选）
        
        Returns:
            生成结果，包含视频URL或任务状态
        """
        config = self.providers['minimax']
        api_key = config.get('api_key')
        group_id = config.get('group_id')
        
        if not api_key:
            return {
                'success': False,
                'error': 'MiniMax API Key 未配置，请在 .env 中设置 MINIMAX_API_KEY',
                'hint': '获取 API Key: https://www.minimaxi.com/'
            }
        
        try:
            # 构建请求
            url = f"{config['base_url']}/video_generation"
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # 如果有 group_id，使用 group_id 方式
            if group_id:
                url = f"https://api.minimax.chat/v1/video_generation?GroupId={group_id}"
            
            payload = {
                'model': config['model'],
                'prompt': prompt,
                'aspect_ratio': aspect_ratio,
                'output_format': 'mp4'
            }
            
            if style:
                payload['style'] = style
            
            # 发送生成请求
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                
                # MiniMax 返回任务ID，需要轮询获取结果
                task_id_resp = result.get('task_id') or result.get('id')
                
                if task_id_resp:
                    # 保存任务信息
                    task_file = os.path.join(self.output_dir, task_id, 'video_task.json')
                    os.makedirs(os.path.dirname(task_file), exist_ok=True)
                    
                    with open(task_file, 'w', encoding='utf-8') as f:
                        json.dump({
                            'provider': 'minimax',
                            'task_id': task_id_resp,
                            'prompt': prompt,
                            'status': 'processing',
                            'created_at': datetime.now().isoformat()
                        }, f, ensure_ascii=False, indent=2)
                    
                    # 等待并轮询结果
                    return self._poll_minimax_task(task_id_resp, task_id, api_key, group_id)
                
                # 如果直接返回了视频URL
                video_url = result.get('video_url') or result.get('data', {}).get('video_url')
                if video_url:
                    return self._download_and_save(video_url, task_id, 'minimax')
                
                return {
                    'success': True,
                    'status': 'processing',
                    'message': '视频生成任务已提交',
                    'task_id': task_id_resp,
                    'provider': 'minimax'
                }
            
            else:
                error_msg = response.text
                return {
                    'success': False,
                    'error': f'MiniMax API 错误: {response.status_code}',
                    'detail': error_msg
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    def _poll_minimax_task(self, video_task_id: str, task_id: str, 
                           api_key: str, group_id: str = None,
                           max_wait: int = 300) -> Dict:
        """
        轮询 MiniMax 视频生成任务
        
        Args:
            video_task_id: MiniMax 返回的任务ID
            task_id: 本地任务ID
            api_key: API密钥
            group_id: Group ID（可选）
            max_wait: 最大等待时间（秒）
        """
        url = f"https://api.minimax.chat/v1/video_generation/{video_task_id}"
        if group_id:
            url += f"?GroupId={group_id}"
        
        headers = {
            'Authorization': f'Bearer {api_key}'
        }
        
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    result = response.json()
                    status = result.get('status') or result.get('task_status')
                    
                    if status in ['SUCCESS', 'completed', 'succeeded']:
                        video_url = result.get('video_url') or \
                                   result.get('data', {}).get('video_url') or \
                                   result.get('result', {}).get('video_url')
                        
                        if video_url:
                            return self._download_and_save(video_url, task_id, 'minimax')
                    
                    elif status in ['FAILED', 'failed', 'error']:
                        return {
                            'success': False,
                            'error': '视频生成失败',
                            'detail': result
                        }
                    
                    # 继续等待
                    time.sleep(5)
                
            except Exception as e:
                print(f"[VideoGenerator] 轮询出错: {e}")
                time.sleep(5)
        
        return {
            'success': False,
            'error': '视频生成超时',
            'task_id': video_task_id,
            'hint': '请稍后在任务列表中查看结果'
        }
    
    def _download_and_save(self, video_url: str, task_id: str, provider: str) -> Dict:
        """下载并保存视频"""
        try:
            output_path = os.path.join(self.output_dir, task_id)
            os.makedirs(output_path, exist_ok=True)
            
            video_file = os.path.join(output_path, f'video_{provider}.mp4')
            
            # 下载视频
            response = requests.get(video_url, timeout=120, stream=True)
            
            if response.status_code == 200:
                with open(video_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                # 更新任务状态
                task_file = os.path.join(output_path, 'video_task.json')
                if os.path.exists(task_file):
                    with open(task_file, 'r', encoding='utf-8') as f:
                        task_data = json.load(f)
                    task_data['status'] = 'completed'
                    task_data['video_path'] = video_file
                    task_data['completed_at'] = datetime.now().isoformat()
                    with open(task_file, 'w', encoding='utf-8') as f:
                        json.dump(task_data, f, ensure_ascii=False, indent=2)
                
                return {
                    'success': True,
                    'status': 'completed',
                    'video_path': video_file,
                    'video_url': video_url,
                    'provider': provider,
                    'message': '视频生成成功！'
                }
            else:
                return {
                    'success': False,
                    'error': f'下载视频失败: {response.status_code}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'保存视频失败: {str(e)}'
            }
    
    # ============ 可灵视频生成 ============
    
    def generate_video_kling(self, prompt: str, task_id: str,
                              aspect_ratio: str = '9:16') -> Dict:
        """
        使用可灵 AI 生成视频
        
        Docs: https://klingai.kuaishou.com/
        """
        config = self.providers['kling']
        api_key = config.get('api_key')
        
        if not api_key:
            return {
                'success': False,
                'error': '可灵 API Key 未配置，请在 .env 中设置 KLING_API_KEY',
                'hint': '获取 API Key: https://klingai.kuaishou.com/'
            }
        
        try:
            url = f"{config['base_url']}/videos/text2video"
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'model': config['model'],
                'prompt': prompt,
                'aspect_ratio': aspect_ratio,
                'duration': 5  # 默认5秒
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                result = response.json()
                task_id_resp = result.get('task_id') or result.get('data', {}).get('task_id')
                
                if task_id_resp:
                    return {
                        'success': True,
                        'status': 'processing',
                        'task_id': task_id_resp,
                        'provider': 'kling',
                        'message': '视频生成任务已提交'
                    }
                
                return result
            else:
                return {
                    'success': False,
                    'error': f'可灵 API 错误: {response.status_code}',
                    'detail': response.text
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    # ============ Runway 视频生成 ============
    
    def generate_video_runway(self, prompt: str, task_id: str,
                               aspect_ratio: str = '9:16') -> Dict:
        """
        使用 Runway Gen-3 生成视频
        
        Docs: https://docs.runwayml.com/
        """
        config = self.providers['runway']
        api_key = config.get('api_key')
        
        if not api_key:
            return {
                'success': False,
                'error': 'Runway API Key 未配置，请在 .env 中设置 RUNWAY_API_KEY',
                'hint': '获取 API Key: https://runwayml.com/'
            }
        
        try:
            url = f"{config['base_url']}/generate"
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # Runway 尺寸映射
            size_map = {
                '9:16': '1080x1920',
                '16:9': '1920x1080',
                '1:1': '1080x1080'
            }
            
            payload = {
                'model': config['model'],
                'prompt': prompt,
                'size': size_map.get(aspect_ratio, '1080x1920'),
                'seconds': 5
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                result = response.json()
                return {
                    'success': True,
                    'status': 'processing',
                    'task_id': result.get('id'),
                    'provider': 'runway',
                    'message': '视频生成任务已提交'
                }
            else:
                return {
                    'success': False,
                    'error': f'Runway API 错误: {response.status_code}',
                    'detail': response.text
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    # ============ Pika 视频生成 ============
    
    def generate_video_pika(self, prompt: str, task_id: str,
                            aspect_ratio: str = '9:16') -> Dict:
        """
        使用 Pika 生成视频
        
        Pika API 使用说明：
        - 端点: POST https://api.pika.art/generations
        - 认证: Bearer Token
        - 请求体: prompt, size, duration
        """
        config = self.providers['pika']
        api_key = config.get('api_key')
        
        if not api_key:
            return {
                'success': False,
                'error': 'Pika API Key 未配置，请在 .env 中设置 PIKA_API_KEY',
                'hint': '获取 API Key: https://pika.art/'
            }
        
        try:
            # Pika API 端点
            url = f"{config['base_url']}/generations"
            
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # 尺寸映射
            size_map = {
                '9:16': '1080x1920',
                '16:9': '1920x1080',
                '1:1': '1080x1080'
            }
            
            payload = {
                'prompt': prompt,
                'size': size_map.get(aspect_ratio, '1080x1920'),
                'duration': 5,
                'aspect_ratio': aspect_ratio
            }
            
            print(f"[Pika] 请求URL: {url}")
            print(f"[Pika] Prompt: {prompt[:100]}...")
            
            response = requests.post(url, headers=headers, json=payload, timeout=120)
            
            print(f"[Pika] 响应状态: {response.status_code}")
            print(f"[Pika] 响应内容: {response.text[:500]}...")
            
            if response.status_code in [200, 201, 202]:
                result = response.json()
                
                # 检查返回的视频URL
                video_url = None
                task_id_resp = None
                
                # 可能的返回格式
                if isinstance(result, dict):
                    video_url = result.get('video_url') or \
                               result.get('url') or \
                               result.get('output_url') or \
                               result.get('data', {}).get('video_url') or \
                               result.get('result', {}).get('video_url')
                    task_id_resp = result.get('id') or \
                                  result.get('task_id') or \
                                  result.get('data', {}).get('id')
                
                if video_url:
                    return self._download_and_save(video_url, task_id, 'pika')
                
                if task_id_resp:
                    # 保存任务信息，用于后续轮询
                    task_file = os.path.join(self.output_dir, task_id, 'video_task.json')
                    os.makedirs(os.path.dirname(task_file), exist_ok=True)
                    
                    with open(task_file, 'w', encoding='utf-8') as f:
                        json.dump({
                            'provider': 'pika',
                            'task_id': task_id_resp,
                            'prompt': prompt,
                            'status': 'processing',
                            'created_at': datetime.now().isoformat()
                        }, f, ensure_ascii=False, indent=2)
                    
                    return {
                        'success': True,
                        'status': 'processing',
                        'task_id': task_id_resp,
                        'provider': 'pika',
                        'message': '视频生成任务已提交，请稍后查询状态',
                        'poll_url': f"{config['base_url']}/generations/{task_id_resp}"
                    }
                
                return {
                    'success': True,
                    'status': 'submitted',
                    'raw_response': result,
                    'message': '请求已提交，请查看返回数据'
                }
            
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('error', {}).get('message', str(error_json))
                except:
                    pass
                
                return {
                    'success': False,
                    'error': f'Pika API 错误 ({response.status_code})',
                    'detail': error_detail,
                    'hint': '请检查 API Key 是否有效，或是否需要充值'
                }
                
        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': '请求超时',
                'hint': '视频生成需要较长时间，请稍后重试'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    # ============ 统一接口 ============
    
    def generate_video(self, prompt: str, task_id: str,
                       aspect_ratio: str = '9:16',
                       style: str = None,
                       provider: str = None,
                       image_url: str = None,
                       duration: int = 5) -> Dict:
        """
        生成视频（统一接口）
        
        Args:
            prompt: 视频描述
            task_id: 任务ID
            aspect_ratio: 画面比例
            style: 风格
            provider: 服务提供商（可选，默认使用当前设置）
            image_url: 图片URL（用于图生视频）
            duration: 视频时长（秒）
        
        Returns:
            生成结果
        """
        if provider:
            self.set_provider(provider)
        
        provider_name = self.current_provider
        
        if provider_name == 'doubao':
            return self.generate_video_doubao(prompt, task_id, image_url, duration)
        elif provider_name == 'minimax':
            return self.generate_video_minimax(prompt, task_id, aspect_ratio, style)
        elif provider_name == 'kling':
            return self.generate_video_kling(prompt, task_id, aspect_ratio)
        elif provider_name == 'runway':
            return self.generate_video_runway(prompt, task_id, aspect_ratio)
        elif provider_name == 'pika':
            return self.generate_video_pika(prompt, task_id, aspect_ratio)
        else:
            return {
                'success': False,
                'error': f'未知的服务提供商: {provider_name}'
            }
    
    def get_task_status(self, task_id: str, video_task_id: str = None) -> Dict:
        """
        获取视频生成任务状态
        
        Args:
            task_id: 本地任务ID
            video_task_id: 视频服务返回的任务ID（可选）
        """
        task_file = os.path.join(self.output_dir, task_id, 'video_task.json')
        
        if os.path.exists(task_file):
            with open(task_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return {
            'success': False,
            'error': '任务不存在'
        }
    
    def list_videos(self, limit: int = 20) -> List[Dict]:
        """列出已生成的视频"""
        videos = []
        
        if not os.path.exists(self.output_dir):
            return videos
        
        for task_dir in os.listdir(self.output_dir):
            task_path = os.path.join(self.output_dir, task_dir)
            if os.path.isdir(task_path):
                # 查找视频文件
                for file in os.listdir(task_path):
                    if file.endswith('.mp4'):
                        video_path = os.path.join(task_path, file)
                        videos.append({
                            'task_id': task_dir,
                            'video_path': video_path,
                            'created_at': datetime.fromtimestamp(
                                os.path.getctime(video_path)
                            ).isoformat(),
                            'size': os.path.getsize(video_path)
                        })
        
        # 按时间倒序
        videos.sort(key=lambda x: x['created_at'], reverse=True)
        return videos[:limit]


# 单例
video_generator = VideoGenerator()
