from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.user import User, UserRole, UserStatus
from ..schemas.user import LoginRequest, RegisterRequest, TokenResponse, UserResponse, PasswordChange, ProfileUpdate
from ..utils import verify_password, get_password_hash, create_access_token, get_current_user, success, error, logger

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/login")
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """用户登录"""
    user = db.query(User).filter(User.username == request.username).first()
    
    if not user:
        return error("用户名或密码错误", 401)
    
    if not verify_password(request.password, user.password):
        return error("用户名或密码错误", 401)
    
    if user.status == UserStatus.DISABLED:
        return error("账户已被禁用", 403)
    
    access_token = create_access_token(data={"sub": str(user.id)})
    
    logger.info(f"用户登录成功: {user.username}")
    
    return success({
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "email": user.email,
            "phone": user.phone,
            "avatar": user.avatar,
            "role": user.role.value,
            "status": user.status.value
        }
    }, "登录成功")


@router.post("/register")
async def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """用户注册"""
    # 检查用户名是否存在
    existing_user = db.query(User).filter(User.username == request.username).first()
    if existing_user:
        return error("用户名已存在")
    
    # 创建用户
    new_user = User(
        username=request.username,
        password=get_password_hash(request.password),
        nickname=request.nickname or request.username,
        email=request.email,
        phone=request.phone,
        role=UserRole.USER,
        status=UserStatus.ACTIVE
    )
    
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"新用户注册成功: {new_user.username}")
        
        return success({
            "id": new_user.id,
            "username": new_user.username
        }, "注册成功")
    except Exception as e:
        db.rollback()
        logger.error(f"用户注册失败: {e}")
        return error("注册失败，请重试")


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return success({
        "id": current_user.id,
        "username": current_user.username,
        "nickname": current_user.nickname,
        "email": current_user.email,
        "phone": current_user.phone,
        "avatar": current_user.avatar,
        "role": current_user.role.value,
        "status": current_user.status.value
    })


@router.put("/password")
async def change_password(
    request: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """修改密码"""
    if not verify_password(request.old_password, current_user.password):
        return error("原密码错误")
    
    try:
        current_user.password = get_password_hash(request.new_password)
        db.commit()
        
        logger.info(f"用户修改密码成功: {current_user.username}")
        
        return success(None, "密码修改成功")
    except Exception as e:
        db.rollback()
        logger.error(f"修改密码失败: {e}")
        return error("密码修改失败，请重试")


@router.put("/profile")
async def update_profile(
    request: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新个人信息"""
    if request.nickname is not None:
        current_user.nickname = request.nickname
    if request.email is not None:
        current_user.email = request.email if request.email else None
    if request.phone is not None:
        current_user.phone = request.phone if request.phone else None
    if request.avatar is not None:
        current_user.avatar = request.avatar
    
    try:
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"用户更新个人信息: {current_user.username}")
        
        return success({
            "id": current_user.id,
            "username": current_user.username,
            "nickname": current_user.nickname,
            "email": current_user.email,
            "phone": current_user.phone,
            "avatar": current_user.avatar,
            "role": current_user.role.value,
            "status": current_user.status.value
        }, "更新成功")
    except Exception as e:
        db.rollback()
        logger.error(f"更新个人信息失败: {e}")
        return error("更新个人信息失败，请重试")
