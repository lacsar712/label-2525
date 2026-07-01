from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from .config import settings
from .database import engine, Base
from .routers import (
    auth, users, warehouses, categories, products,
    inventory, inbound, outbound, stock_check, dashboard
)
from .utils import logger
from .seed import seed_database
from .database import SessionLocal

# 创建数据库表
# 注意：生产环境建议使用 Alembic 迁移
Base.metadata.create_all(bind=engine)

# Seed initial data
db = SessionLocal()
try:
    seed_database(db)
finally:
    db.close()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="商业级仓库管理系统 API 文档",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应指定具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(warehouses.router)
app.include_router(categories.router)
app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(inbound.router)
app.include_router(outbound.router)
app.include_router(stock_check.router)
app.include_router(dashboard.router)


@app.on_event("startup")
async def startup_event():
    logger.info(f"{settings.APP_NAME} 正在启动...")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info(f"{settings.APP_NAME} 正在关闭...")


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


# 全局异常处理
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # 提取第一个错误的友好消息
    errors = exc.errors()
    if errors:
        first_error = errors[0]
        field = first_error.get("loc", ["unknown"])[-1]
        msg = first_error.get("msg", "验证错误")
        # 处理常见的验证错误消息
        if "email" in str(field).lower() or "邮箱" in msg:
            message = "邮箱格式不正确"
        elif "phone" in str(field).lower() or "手机" in msg:
            message = "手机号格式不正确"
        else:
            message = f"{field}: {msg}"
    else:
        message = "参数验证错误"
    
    logger.error(f"参数验证错误: {message}")
    return JSONResponse(
        status_code=422,
        content={"code": 422, "message": message},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"数据库错误: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "数据库操作错误"},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"服务器错误: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误"},
    )
