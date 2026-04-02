"""任务服务"""
from datetime import datetime
import json


class TaskService:
    """任务管理服务"""
    
    def __init__(self, db):
        self.db = db
    
    def create_task(self, task_id: str, instruction: str, platform: str = None, category: str = None):
        from models import Task
        task = Task(id=task_id, instruction=instruction, platform=platform, category=category, status='pending')
        self.db.session.add(task)
        self.db.session.commit()
        return task
    
    def start_task(self, task_id: str) -> bool:
        from models import Task
        task = Task.query.get(task_id)
        if task:
            task.status = 'processing'
            task.started_at = datetime.now()
            self.db.session.commit()
            return True
        return False
    
    def complete_task(self, task_id: str, result: dict) -> bool:
        from models import Task
        task = Task.query.get(task_id)
        if task:
            task.status = 'completed'
            task.result = json.dumps(result, ensure_ascii=False)
            task.completed_at = datetime.now()
            self.db.session.commit()
            return True
        return False
    
    def create_step(self, task_id: str, agent: str, action: str):
        from models import TaskStep
        step = TaskStep(task_id=task_id, agent=agent, action=action, status='pending')
        self.db.session.add(step)
        self.db.session.commit()
        return step
    
    def complete_step(self, step_id: int, result: dict) -> bool:
        from models import TaskStep
        step = TaskStep.query.get(step_id)
        if step:
            step.status = 'completed'
            step.result = json.dumps(result, ensure_ascii=False)
            step.completed_at = datetime.now()
            self.db.session.commit()
            return True
        return False
    
    def get_task(self, task_id: str):
        from models import Task
        task = Task.query.get(task_id)
        return task.to_dict() if task else None
    
    def get_tasks(self, status: str = None, limit: int = 50):
        from models import Task
        query = Task.query
        if status:
            query = query.filter_by(status=status)
        return [t.to_dict() for t in query.order_by(Task.created_at.desc()).limit(limit).all()]
