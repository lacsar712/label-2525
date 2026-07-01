from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional
from ..database import get_db
from ..models.user import User, UserRole, UserStatus
from ..schemas.user import UserCreate, UserUpdate, UserResponse
from ..utils import get_password_hash, get_current_user, require_roles, success, error, page_response, logger

router = APIRouter(prefix="/api/users", tags=["用户管理"])


@router.get("")
async def get_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = None,
    role: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """获取用户列表（仅管理员）"""
    query = db.query(User)
    
    if keyword:
        query = query.filter(
            or_(
                User.username.like(f"%{keyword}%"),
                User.nickname.like(f"%{keyword}%"),
                User.email.like(f"%{keyword}%"),
                User.phone.like(f"%{keyword}%")
            )
        )
    
    if role:
        query = query.filter(User.role == role)
    
    if status:
        query = query.filter(User.status == status)
    
    total = query.count()
    users = query.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    data = [{
        "id": u.id,
        "username": u.username,
        "nickname": u.nickname,
        "email": u.email,
        "phone": u.phone,
        "avatar": u.avatar,
        "role": u.role.value,
        "status": u.status.value,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "updated_at": u.updated_at.isoformat() if u.updated_at else None
    } for u in users]
    
    return page_response(data, total, page, page_size)


@router.get("/{user_id}")
async def get_user(
    user_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """获取用户详情"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return error("用户不存在", 404)
    
    return success({
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "email": user.email,
        "phone": user.phone,
        "avatar": user.avatar,
        "role": user.role.value,
        "status": user.status.value,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None
    })


@router.post("")
async def create_user(
    request: UserCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """创建用户（仅管理员）"""
    existing = db.query(User).filter(User.username == request.username).first()
    if existing:
        return error("用户名已存在")
    
    user = User(
        username=request.username,
        password=get_password_hash(request.password),
        nickname=request.nickname or request.username,
        email=request.email,
        phone=request.phone,
        role=UserRole(request.role) if request.role else UserRole.USER,
        status=UserStatus.ACTIVE
    )
    
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        
        logger.info(f"管理员 {current_user.username} 创建用户: {user.username}")
        
        return success({
            "id": user.id,
            "username": user.username
        }, "创建成功")
    except Exception as e:
        db.rollback()
        logger.error(f"创建用户失败: {e}")
        return error("创建用户失败，请重试")


@router.put("/{user_id}")
async def update_user(
    user_id: int,
    request: UserUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """更新用户（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return error("用户不存在", 404)
    
    # 管理员不能修改自己的角色和状态
    if user.id == current_user.id:
        if request.role and request.role != current_user.role.value:
            return error("不能修改自己的角色")
        if request.status and request.status != current_user.status.value:
            return error("不能修改自己的状态")
    
    if request.nickname is not None:
        user.nickname = request.nickname
    if request.email is not None:
        user.email = request.email if request.email else None
    if request.phone is not None:
        user.phone = request.phone if request.phone else None
    if request.avatar is not None:
        user.avatar = request.avatar
    if request.role is not None and user.id != current_user.id:
        user.role = UserRole(request.role)
    if request.status is not None and user.id != current_user.id:
        user.status = UserStatus(request.status)
    
    try:
        db.commit()
        
        logger.info(f"管理员 {current_user.username} 更新用户: {user.username}")
        
        return success(None, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新用户失败: {e}")
        return error("更新用户失败，请重试")


@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """删除用户（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return error("用户不存在", 404)
    
    if user.id == current_user.id:
        return error("不能删除自己")
    
    try:
        db.delete(user)
        db.commit()
        
        logger.info(f"管理员 {current_user.username} 删除用户: {user.username}")
        
        return success(None, "删除成功")
    except Exception as e:
        db.rollback()
        logger.error(f"删除用户失败: {e}")
        return error("删除用户失败，请重试")


@router.put("/{user_id}/reset-password")
async def reset_password(
    user_id: int,
    new_password: str = "123456",
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    """重置用户密码（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return error("用户不存在", 404)
    
    try:
        user.password = get_password_hash(new_password)
        db.commit()
        
        logger.info(f"管理员 {current_user.username} 重置用户密码: {user.username}")
        
        return success(None, f"密码已重置为: {new_password}")
    except Exception as e:
        db.rollback()
        logger.error(f"重置密码失败: {e}")
        return error("重置密码失败，请重试")
