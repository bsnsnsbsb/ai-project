"""账号服务"""
from datetime import datetime
from typing import List, Dict, Optional


class AccountService:
    """账号管理服务"""
    
    def __init__(self, db):
        self.db = db
    
    def create_account(self, data: Dict) -> Dict:
        from models import Account
        account = Account(
            name=data.get('name'),
            platform=data.get('platform'),
            avatar=data.get('avatar'),
            followers=data.get('followers', 0),
            description=data.get('description', ''),
            is_default=data.get('is_default', False)
        )
        self.db.session.add(account)
        self.db.session.commit()
        return account.to_dict()
    
    def get_accounts(self, platform: str = None) -> List[Dict]:
        from models import Account
        query = Account.query
        if platform:
            query = query.filter_by(platform=platform)
        accounts = query.order_by(Account.is_default.desc()).all()
        return [acc.to_dict() for acc in accounts]
    
    def get_account(self, account_id: int) -> Optional[Dict]:
        from models import Account
        account = Account.query.get(account_id)
        return account.to_dict() if account else None
    
    def update_account(self, account_id: int, data: Dict) -> Optional[Dict]:
        from models import Account
        account = Account.query.get(account_id)
        if not account:
            return None
        for key, value in data.items():
            if hasattr(account, key) and key not in ['id', 'created_at']:
                setattr(account, key, value)
        account.updated_at = datetime.now()
        self.db.session.commit()
        return account.to_dict()
    
    def delete_account(self, account_id: int) -> bool:
        from models import Account
        account = Account.query.get(account_id)
        if not account:
            return False
        self.db.session.delete(account)
        self.db.session.commit()
        return True
    
    def set_default(self, account_id: int) -> bool:
        from models import Account
        Account.query.update({'is_default': False})
        account = Account.query.get(account_id)
        if account:
            account.is_default = True
            self.db.session.commit()
            return True
        return False
