"""账号模型"""
from datetime import datetime
from .database import db
import json


class Account(db.Model):
    """平台账号表"""
    __tablename__ = 'accounts'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False)  # 账号名称
    platform = db.Column(db.String(20), nullable=False)  # 抖音、快手、B站等
    
    # 账号信息
    avatar = db.Column(db.String(500))  # 头像URL
    followers = db.Column(db.Integer, default=0)  # 粉丝数
    description = db.Column(db.Text)  # 简介
    
    # 状态
    status = db.Column(db.String(20), default='active')  # active, paused, banned
    is_default = db.Column(db.Boolean, default=False)  # 是否默认账号
    
    # 配置
    config = db.Column(db.Text)  # JSON格式的配置（发布时间偏好、标签偏好等）
    
    # 统计
    total_videos = db.Column(db.Integer, default=0)
    total_views = db.Column(db.Integer, default=0)
    total_likes = db.Column(db.Integer, default=0)
    
    # 时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    last_publish_at = db.Column(db.DateTime)  # 最后发布时间
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'platform': self.platform,
            'avatar': self.avatar,
            'followers': self.followers,
            'description': self.description,
            'status': self.status,
            'is_default': self.is_default,
            'config': json.loads(self.config) if self.config else {},
            'stats': {
                'total_videos': self.total_videos,
                'total_views': self.total_views,
                'total_likes': self.total_likes
            },
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_publish_at': self.last_publish_at.isoformat() if self.last_publish_at else None
        }
