from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey, Numeric, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import enum


class OutboundType(str, enum.Enum):
    SALE = "sale"  # 销售出库
    USE = "use"  # 领用出库
    TRANSFER = "transfer"  # 调拨出库
    OTHER = "other"  # 其他出库


class OutboundStatus(str, enum.Enum):
    PENDING = "pending"  # 待审核
    APPROVED = "approved"  # 已审核
    REJECTED = "rejected"  # 已驳回
    CANCELLED = "cancelled"  # 已取消


class Outbound(Base):
    """出库单模型"""
    __tablename__ = "outbounds"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True, comment="出库单号")
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False, comment="仓库ID")
    type = Column(SQLEnum(OutboundType), default=OutboundType.SALE, nullable=False, comment="出库类型")
    customer = Column(String(100), nullable=True, comment="客户")
    status = Column(SQLEnum(OutboundStatus), default=OutboundStatus.PENDING, nullable=False, comment="状态")
    remark = Column(Text, nullable=True, comment="备注")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人ID")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关联关系
    warehouse = relationship("Warehouse", backref="outbounds")
    operator = relationship("User", backref="outbounds")
    items = relationship("OutboundItem", back_populates="outbound", cascade="all, delete-orphan")


class OutboundItem(Base):
    """出库明细模型"""
    __tablename__ = "outbound_items"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    outbound_id = Column(Integer, ForeignKey("outbounds.id", ondelete="CASCADE"), nullable=False, comment="出库单ID")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, comment="商品ID")
    quantity = Column(Integer, nullable=False, comment="数量")
    price = Column(Numeric(10, 2), default=0, comment="单价")
    
    # 关联关系
    outbound = relationship("Outbound", back_populates="items")
    product = relationship("Product", backref="outbound_items")
