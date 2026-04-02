"""热点模型"""
from datetime import datetime
from .database import db
import json


class Hotspot(db.Model):
    """热点表"""
    __tablename__ = 'hotspots'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    platform = db.Column(db.String(20))  # 来源平台：微博、抖音、知乎等
    category = db.Column(db.String(20))  # 分类：娱乐、科技、生活等
    
    # 热度信息
    hot_value = db.Column(db.Integer, default=0)  # 热度值
    rank = db.Column(db.Integer)  # 排名
    trend = db.Column(db.String(10))  # up, down, new, stable
    
    # 详情
    url = db.Column(db.String(500))  # 链接
    summary = db.Column(db.Text)  # 摘要
    
    # 元数据
    extra = db.Column(db.Text)  # JSON格式的额外信息
    
    # 时间
    fetched_at = db.Column(db.DateTime, default=datetime.now)  # 抓取时间
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # 唯一索引：同一天同一标题不重复
    __table_args__ = (
        db.Index('idx_hotspot_date_title', 'title', 'fetched_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'platform': self.platform,
            'category': self.category,
            'hot_value': self.hot_value,
            'rank': self.rank,
            'trend': self.trend,
            'url': self.url,
            'summary': self.summary,
            'extra': json.loads(self.extra) if self.extra else {},
            'fetched_at': self.fetched_at.isoformat() if self.fetched_at else None
        }


class HotspotHistory(db.Model):
    """热点历史记录（用于分析趋势）"""
    __tablename__ = 'hotspot_history'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    hotspot_id = db.Column(db.Integer, db.ForeignKey('hotspots.id'))
    
    hot_value = db.Column(db.Integer)
    rank = db.Column(db.Integer)
    
    recorded_at = db.Column(db.DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'hotspot_id': self.hotspot_id,
            'hot_value': self.hot_value,
            'rank': self.rank,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None
        }
