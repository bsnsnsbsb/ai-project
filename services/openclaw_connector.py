"""
OpenClaw Agent 连接器
用于调用 OpenClaw 的 hotbot agent 获取热点数据
"""
import requests
import json
from typing import List, Dict, Optional


class OpenClawConnector:
    """OpenClaw Agent 连接器"""
    
    def __init__(self, gateway_url: str = "http://127.0.0.1:4242", token: str = None):
        """
        初始化连接器
        
        Args:
            gateway_url: OpenClaw Gateway 地址
            token: OpenClaw 认证 token
        """
        self.gateway_url = gateway_url
        self.token = token or self._load_token()
        
    def _load_token(self) -> str:
        """从配置文件加载 token"""
        try:
            config_path = "C:/Users/xiao'ye't/.openclaw/openclaw.json"
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('gateway', {}).get('auth', {}).get('token', '')
        except Exception as e:
            print(f"[OpenClaw] 加载 token 失败: {e}")
            return ""
    
    def _get_headers(self) -> dict:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def spawn_agent(self, agent_id: str, task: str, timeout: int = 60) -> dict:
        """
        调用 Agent 执行任务
        
        Args:
            agent_id: Agent ID (如 'hotbot')
            task: 任务描述
            timeout: 超时时间（秒）
            
        Returns:
            Agent 执行结果
        """
        url = f"{self.gateway_url}/v1/sessions/spawn"
        
        payload = {
            "agentId": agent_id,
            "task": task,
            "timeoutSeconds": timeout
        }
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=timeout + 10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"[OpenClaw] 调用 Agent 失败: {e}")
            return {"error": str(e)}
    
    def get_douyin_hot(self, count: int = 20) -> List[Dict]:
        """
        通过 hotbot agent 获取抖音热榜
        
        Args:
            count: 获取数量
            
        Returns:
            热点列表
        """
        task = f"使用 douyin-hot-trend 技能获取抖音热榜前 {count} 条数据，返回JSON格式的热点列表"
        
        result = self.spawn_agent("hotbot", task, timeout=120)
        
        if "error" in result:
            print(f"[OpenClaw] 获取抖音热榜失败: {result['error']}")
            return []
        
        # 解析结果
        try:
            # 尝试从结果中提取热点数据
            if "result" in result:
                return result["result"]
            elif "response" in result:
                return result["response"]
            else:
                print(f"[OpenClaw] 结果格式未知: {result}")
                return []
        except Exception as e:
            print(f"[OpenClaw] 解析结果失败: {e}")
            return []


# 单例实例
_openclaw_connector = None

def get_openclaw_connector() -> OpenClawConnector:
    """获取 OpenClaw 连接器单例"""
    global _openclaw_connector
    if _openclaw_connector is None:
        _openclaw_connector = OpenClawConnector()
    return _openclaw_connector


def fetch_douyin_hot_via_openclaw(count: int = 20) -> List[Dict]:
    """
    通过 OpenClaw hotbot agent 获取抖音热榜
    
    Args:
        count: 获取数量
        
    Returns:
        热点列表，格式: [{"title": "xxx", "hot_value": 123, "url": "xxx"}, ...]
    """
    connector = get_openclaw_connector()
    return connector.get_douyin_hot(count)


if __name__ == "__main__":
    # 测试
    print("测试 OpenClaw 连接器...")
    hotspots = fetch_douyin_hot_via_openclaw(10)
    print(f"获取到 {len(hotspots)} 条热点")
    for i, spot in enumerate(hotspots[:5], 1):
        print(f"{i}. {spot.get('title', 'N/A')} - 热度: {spot.get('hot_value', 'N/A')}")
