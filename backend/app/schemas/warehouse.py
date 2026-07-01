from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class WarehouseBase(BaseModel):
    """仓库基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="仓库名称")
    code: str = Field(..., min_length=1, max_length=50, description="仓库编码")
    address: Optional[str] = Field(None, max_length=255, description="仓库地址")
    manager: Optional[str] = Field(None, max_length=50, description="负责人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    capacity: Optional[int] = Field(0, ge=0, description="容量")
    remark: Optional[str] = Field(None, description="备注")


class WarehouseCreate(WarehouseBase):
    """创建仓库"""
    pass


class WarehouseUpdate(BaseModel):
    """更新仓库"""
    name: Optional[str] = Field(None, max_length=100, description="仓库名称")
    address: Optional[str] = Field(None, max_length=255, description="仓库地址")
    manager: Optional[str] = Field(None, max_length=50, description="负责人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    capacity: Optional[int] = Field(None, ge=0, description="容量")
    status: Optional[str] = Field(None, description="状态")
    remark: Optional[str] = Field(None, description="备注")


class WarehouseResponse(BaseModel):
    """仓库响应"""
    id: int
    name: str
    code: str
    address: Optional[str] = None
    manager: Optional[str] = None
    phone: Optional[str] = None
    capacity: int
    status: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
