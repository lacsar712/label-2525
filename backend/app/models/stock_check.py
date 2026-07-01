from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import enum


class StockCheckStatus(str, enum.Enum):
    PENDING = "pending"  # 进行中
    COMPLETED = "completed"  # 已完成
    CANCELLED = "cancelled"  # 已取消


class StockCheck(Base):
    """盘点单模型"""
    __tablename__ = "stock_checks"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True, comment="盘点单号")
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False, comment="仓库ID")
    status = Column(SQLEnum(StockCheckStatus), default=StockCheckStatus.PENDING, nullable=False, comment="状态")
    remark = Column(Text, nullable=True, comment="备注")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人ID")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关联关系
    warehouse = relationship("Warehouse", backref="stock_checks")
    operator = relationship("User", backref="stock_checks")
    items = relationship("StockCheckItem", back_populates="stock_check", cascade="all, delete-orphan")


class StockCheckItem(Base):
    """盘点明细模型"""
    __tablename__ = "stock_check_items"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    check_id = Column(Integer, ForeignKey("stock_checks.id", ondelete="CASCADE"), nullable=False, comment="盘点单ID")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, comment="商品ID")
    system_qty = Column(Integer, default=0, comment="系统数量")
    actual_qty = Column(Integer, default=0, comment="实际数量")
    diff_qty = Column(Integer, default=0, comment="差异数量")
    
    # 关联关系
    stock_check = relationship("StockCheck", back_populates="items")
    product = relationship("Product", backref="stock_check_items")
