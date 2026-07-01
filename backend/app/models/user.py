from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from ..database import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"  # 管理员
    WAREHOUSE = "warehouse"  # 仓管员
    USER = "user"  # 普通用户


class UserStatus(str, enum.Enum):
    ACTIVE = "active"  # 正常
    DISABLED = "disabled"  # 禁用


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True, comment="用户名")
    password = Column(String(255), nullable=False, comment="密码")
    nickname = Column(String(50), nullable=True, comment="昵称")
    email = Column(String(100), nullable=True, comment="邮箱")
    phone = Column(String(20), nullable=True, comment="手机号")
    avatar = Column(String(255), nullable=True, comment="头像")
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False, comment="角色")
    status = Column(SQLEnum(UserStatus), default=UserStatus.ACTIVE, nullable=False, comment="状态")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
