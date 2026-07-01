from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base


class Inventory(Base):
    """库存模型"""
    __tablename__ = "inventory"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False, comment="仓库ID")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, comment="商品ID")
    quantity = Column(Integer, default=0, comment="库存数量")
    location = Column(String(50), nullable=True, comment="库位")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 唯一约束：同一仓库同一商品只有一条记录
    __table_args__ = (
        UniqueConstraint('warehouse_id', 'product_id', name='uix_warehouse_product'),
    )
    
    # 关联关系
    warehouse = relationship("Warehouse", backref="inventories")
    product = relationship("Product", backref="inventories")
