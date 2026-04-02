"""内容模型"""
from datetime import datetime
from .database import db
import json


class Content(db.Model):
    """内容表（文案、脚本等）"""
    __tablename__ = 'contents'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.String(50), db.ForeignKey('tasks.id'))
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    
    # 基本信息
    title = db.Column(db.String(200))
    content_type = db.Column(db.String(20))  # script, copy, plan
    platform = db.Column(db.String(20))
    
    # 内容
    content = db.Column(db.Text)
    
    # 关联热点
    hotspot_id = db.Column(db.Integer, db.ForeignKey('hotspots.id'))
    hotspot_title = db.Column(db.String(200))
    
    # AI 生成信息
    model = db.Column(db.String(50))  # 使用的模型
    prompt = db.Column(db.Text)  # 使用的提示词
    
    # 状态
    status = db.Column(db.String(20), default='draft')  # draft, published, archived
    
    # 统计（发布后）
    views = db.Column(db.Integer, default=0)
    likes = db.Column(db.Integer, default=0)
    comments = db.Column(db.Integer, default=0)
    shares = db.Column(db.Integer, default=0)
    
    # 时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    published_at = db.Column(db.DateTime)
    
    # 版本历史
    versions = db.relationship('ContentVersion', backref='parent_content', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'account_id': self.account_id,
            'title': self.title,
            'content_type': self.content_type,
            'platform': self.platform,
            'content': self.content,
            'hotspot_id': self.hotspot_id,
            'hotspot_title': self.hotspot_title,
            'model': self.model,
            'status': self.status,
            'stats': {
                'views': self.views,
                'likes': self.likes,
                'comments': self.comments,
                'shares': self.shares
            },
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None
        }


class ContentVersion(db.Model):
    """内容版本历史"""
    __tablename__ = 'content_versions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    content_id = db.Column(db.Integer, db.ForeignKey('contents.id'), nullable=False)
    
    version = db.Column(db.Integer)
    content = db.Column(db.Text)
    change_note = db.Column(db.String(200))
    
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'content_id': self.content_id,
            'version': self.version,
            'content': self.content,
            'change_note': self.change_note,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
