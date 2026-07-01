# 构建阶段
FROM python:3.11-slim as builder

WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 运行阶段
FROM python:3.11-slim

WORKDIR /app

# 这里虽然没用 multi-stage copy packages, 但 simple 也是好的
# 如果要极致优化体积，可以把 site-packages 拷过来，但 slim 本身也不大
# 为了方便，直接再次安装，或者直接复用上面的层（其实上面就是单阶段写法了，稍微改一下）

# 重新写标准的多阶段
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
