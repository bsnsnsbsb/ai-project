"""任务模型"""
from datetime import datetime
from .database import db
import json


class Task(db.Model):
    """任务表"""
    __tablename__ = 'tasks'
    
    id = db.Column(db.String(50), primary_key=True)
    instruction = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    platform = db.Column(db.String(20))
    category = db.Column(db.String(20))
    
    # 结果
    result = db.Column(db.Text)  # JSON 格式的结果
    
    # 时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    # 关联步骤
    steps = db.relationship('TaskStep', backref='task', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'instruction': self.instruction,
            'status': self.status,
            'platform': self.platform,
            'category': self.category,
            'result': json.loads(self.result) if self.result else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'steps': [step.to_dict() for step in self.steps]
        }


class TaskStep(db.Model):
    """任务步骤表"""
    __tablename__ = 'task_steps'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.String(50), db.ForeignKey('tasks.id'), nullable=False)
    
    agent = db.Column(db.String(20))  # hotbot, writer, editor
    action = db.Column(db.String(100))
    status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    result = db.Column(db.Text)  # JSON 格式
    
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'agent': self.agent,
            'action': self.action,
            'status': self.status,
            'result': json.loads(self.result) if self.result else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
