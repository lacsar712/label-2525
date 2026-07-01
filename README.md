# 仓库管理系统 (WMS)

## 🛠 技术栈
- **Frontend**: Vue 3 + Vite + Element Plus + Pinia + Vue Router + ECharts
- **Backend**: Python FastAPI + SQLAlchemy + Pydantic
- **Database**: MySQL 8.0

## 🚀 启动指南 (How to Run)

1. **环境准备**: 确保已安装 Docker Desktop。
2. **启动服务**: 
   在项目根目录执行以下命令：
   ```bash
   docker compose up --build
   ```
3. **等待启动**: 首次启动需要下载镜像和构建，请耐心等待直到可以看到后端和前端日志输出。
   - MySQL 初始化可能需要几秒钟。

## 🔗 服务地址 (Services)
- **Frontend (Web UI)**: http://localhost:3000
- **Backend Swagger API**: http://localhost:8000/docs
- **Database**: localhost:3306 (user: root / pass: root)

## 🧪 测试账号
- **Admin**: admin / 123456
- **注**: 系统启动时会自动初始化该账号及演示数据。

## 📦 项目结构
```
Project_Root/
├── backend/                # 后端代码 (FastAPI)
│   ├── app/                # 应用代码
│   ├── init.sql            # 数据库初始化脚本
│   ├── Dockerfile          # 后端构建文件
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端代码 (Vue3)
│   ├── src/                # 源码
│   ├── nginx.conf          # Nginx配置
│   └── Dockerfile          # 前端构建文件
├── docker-compose.yml      # 容器编排配置
└── README.md               # 项目文档
```

## ✨ 功能特性
- **用户管理**: 用户增删改查、角色控制 (管理员/仓管员/用户)。
- **仓库管理**: 多仓库支持。
- **商品管理**: 商品分类、商品信息、库存预警。
- **库存管理**: 实时库存查询、入库/出库管理 (采购/销售/调拨)、库存盘点。
- **仪表盘**: 关键数据可视化 (ECharts)。
- **安全**: JWT 认证、密码加密。

## ⚠️ 注意事项
- 如遇到 `npm install` 慢，Dockerfile 中已配置淘宝镜像源。
- 数据库数据持久化保存在 Docker Volume `db_data` 中。
- 前端 Nginx 配置了 `/api` 反向代理，解决了跨域问题。
