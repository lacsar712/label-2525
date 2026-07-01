from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey, Numeric, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import enum


class ProductStatus(str, enum.Enum):
    ACTIVE = "active"  # 在售
    DISABLED = "disabled"  # 停用


class Product(Base):
    """商品模型"""
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(200), nullable=False, comment="商品名称")
    code = Column(String(50), unique=True, nullable=False, index=True, comment="商品编码")
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True, comment="分类ID")
    unit = Column(String(20), nullable=True, default="个", comment="计量单位")
    spec = Column(String(100), nullable=True, comment="规格型号")
    price = Column(Numeric(10, 2), default=0, comment="参考价格")
    min_stock = Column(Integer, default=0, comment="最低库存")
    max_stock = Column(Integer, default=9999, comment="最高库存")
    status = Column(SQLEnum(ProductStatus), default=ProductStatus.ACTIVE, nullable=False, comment="状态")
    remark = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关联关系
    category = relationship("Category", backref="products")
