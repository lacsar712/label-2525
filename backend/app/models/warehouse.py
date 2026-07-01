from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, Text
from sqlalchemy.sql import func
from ..database import Base
import enum


class WarehouseStatus(str, enum.Enum):
    ACTIVE = "active"  # 启用
    DISABLED = "disabled"  # 禁用


class Warehouse(Base):
    """仓库模型"""
    __tablename__ = "warehouses"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="仓库名称")
    code = Column(String(50), unique=True, nullable=False, index=True, comment="仓库编码")
    address = Column(String(255), nullable=True, comment="仓库地址")
    manager = Column(String(50), nullable=True, comment="负责人")
    phone = Column(String(20), nullable=True, comment="联系电话")
    capacity = Column(Integer, default=0, comment="容量")
    status = Column(SQLEnum(WarehouseStatus), default=WarehouseStatus.ACTIVE, nullable=False, comment="状态")
    remark = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
