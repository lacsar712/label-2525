from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey, Numeric, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import enum


class InboundType(str, enum.Enum):
    PURCHASE = "purchase"  # 采购入库
    RETURN = "return"  # 退货入库
    TRANSFER = "transfer"  # 调拨入库
    OTHER = "other"  # 其他入库


class InboundStatus(str, enum.Enum):
    PENDING = "pending"  # 待审核
    APPROVED = "approved"  # 已审核
    REJECTED = "rejected"  # 已驳回
    CANCELLED = "cancelled"  # 已取消


class Inbound(Base):
    """入库单模型"""
    __tablename__ = "inbounds"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True, comment="入库单号")
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False, comment="仓库ID")
    type = Column(SQLEnum(InboundType), default=InboundType.PURCHASE, nullable=False, comment="入库类型")
    supplier = Column(String(100), nullable=True, comment="供应商")
    status = Column(SQLEnum(InboundStatus), default=InboundStatus.PENDING, nullable=False, comment="状态")
    remark = Column(Text, nullable=True, comment="备注")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人ID")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关联关系
    warehouse = relationship("Warehouse", backref="inbounds")
    operator = relationship("User", backref="inbounds")
    items = relationship("InboundItem", back_populates="inbound", cascade="all, delete-orphan")


class InboundItem(Base):
    """入库明细模型"""
    __tablename__ = "inbound_items"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    inbound_id = Column(Integer, ForeignKey("inbounds.id", ondelete="CASCADE"), nullable=False, comment="入库单ID")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, comment="商品ID")
    quantity = Column(Integer, nullable=False, comment="数量")
    price = Column(Numeric(10, 2), default=0, comment="单价")
    
    # 关联关系
    inbound = relationship("Inbound", back_populates="items")
    product = relationship("Product", backref="inbound_items")
