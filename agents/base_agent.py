"""Agent 基类 - 协作架构基础"""
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod


class BaseAgent(ABC):
    """所有 Agent 的基类"""
    
    def __init__(self, agent_id: str, name: str, description: str, db=None):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.db = db  # 数据库实例
        self.log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
        self.result_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'results')
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.result_dir, exist_ok=True)
    
    @abstractmethod
    def process(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """处理任务，子类必须实现"""
        pass
    
    def log(self, message: str, level: str = 'info'):
        """记录日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] [{self.name}] [{level.upper()}] {message}\n"
        
        log_file = os.path.join(self.log_dir, f"{self.agent_id}.log")
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
        
        print(log_entry.strip())
    
    def save_result(self, task_id: str, result: Dict[str, Any]):
        """保存结果到文件"""
        result_file = os.path.join(self.result_dir, f"{task_id}_{self.agent_id}.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    
    def load_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        """加载之前的结果"""
        result_file = os.path.join(self.result_dir, f"{task_id}_{self.agent_id}.json")
        if os.path.exists(result_file):
            with open(result_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def update_task_step(self, task_id: str, step_id: int, status: str, result: Dict[str, Any] = None):
        """更新任务步骤状态"""
        if not self.db:
            return
        
        from models import TaskStep
        step = TaskStep.query.get(step_id)
        if step:
            step.status = status
            if status == 'processing':
                step.started_at = datetime.now()
            elif status in ['completed', 'failed']:
                step.completed_at = datetime.now()
            if result:
                step.result = json.dumps(result, ensure_ascii=False)
            self.db.session.commit()
    
    def create_task_record(self, task_id: str, instruction: str, platform: str = None) -> 'Task':
        """创建任务记录"""
        if not self.db:
            return None
        
        from models import Task
        task = Task.query.get(task_id)
        if not task:
            task = Task(
                id=task_id,
                instruction=instruction,
                platform=platform,
                status='pending'
            )
            self.db.session.add(task)
            self.db.session.commit()
        return task
