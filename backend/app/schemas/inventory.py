from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class InventoryBase(BaseModel):
    """库存基础模型"""
    warehouse_id: int = Field(..., description="仓库ID")
    product_id: int = Field(..., description="商品ID")
    quantity: int = Field(0, ge=0, description="库存数量")
    location: Optional[str] = Field(None, max_length=50, description="库位")


class InventoryUpdate(BaseModel):
    """更新库存"""
    quantity: Optional[int] = Field(None, ge=0, description="库存数量")
    location: Optional[str] = Field(None, max_length=50, description="库位")


class InventoryResponse(BaseModel):
    """库存响应"""
    id: int
    warehouse_id: int
    warehouse_name: Optional[str] = None
    product_id: int
    product_name: Optional[str] = None
    product_code: Optional[str] = None
    product_unit: Optional[str] = None
    quantity: int
    location: Optional[str] = None
    min_stock: Optional[int] = None
    max_stock: Optional[int] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class InventoryWarning(BaseModel):
    """库存预警"""
    id: int
    warehouse_name: str
    product_name: str
    product_code: str
    quantity: int
    min_stock: int
    max_stock: int
    warning_type: str  # low: 低于最低库存, high: 高于最高库存
