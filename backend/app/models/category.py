from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import enum


class CategoryStatus(str, enum.Enum):
    ACTIVE = "active"  # 启用
    DISABLED = "disabled"  # 禁用


class Category(Base):
    """商品分类模型"""
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="分类名称")
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True, comment="父分类ID")
    sort = Column(Integer, default=0, comment="排序")
    status = Column(SQLEnum(CategoryStatus), default=CategoryStatus.ACTIVE, nullable=False, comment="状态")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 自关联关系
    parent = relationship("Category", remote_side=[id], backref="children")
