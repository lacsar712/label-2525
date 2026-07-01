from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class ProductBase(BaseModel):
    """商品基础模型"""
    name: str = Field(..., min_length=1, max_length=200, description="商品名称")
    code: str = Field(..., min_length=1, max_length=50, description="商品编码")
    category_id: Optional[int] = Field(None, description="分类ID")
    unit: Optional[str] = Field("个", max_length=20, description="计量单位")
    spec: Optional[str] = Field(None, max_length=100, description="规格型号")
    price: Optional[Decimal] = Field(Decimal("0"), ge=0, description="参考价格")
    min_stock: Optional[int] = Field(0, ge=0, description="最低库存")
    max_stock: Optional[int] = Field(9999, ge=0, description="最高库存")
    remark: Optional[str] = Field(None, description="备注")


class ProductCreate(ProductBase):
    """创建商品"""
    pass


class ProductUpdate(BaseModel):
    """更新商品"""
    name: Optional[str] = Field(None, max_length=200, description="商品名称")
    category_id: Optional[int] = Field(None, description="分类ID")
    unit: Optional[str] = Field(None, max_length=20, description="计量单位")
    spec: Optional[str] = Field(None, max_length=100, description="规格型号")
    price: Optional[Decimal] = Field(None, ge=0, description="参考价格")
    min_stock: Optional[int] = Field(None, ge=0, description="最低库存")
    max_stock: Optional[int] = Field(None, ge=0, description="最高库存")
    status: Optional[str] = Field(None, description="状态")
    remark: Optional[str] = Field(None, description="备注")


class ProductResponse(BaseModel):
    """商品响应"""
    id: int
    name: str
    code: str
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    unit: Optional[str] = None
    spec: Optional[str] = None
    price: Decimal
    min_stock: int
    max_stock: int
    status: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
