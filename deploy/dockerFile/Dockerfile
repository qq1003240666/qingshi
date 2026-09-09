FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖：
# - wget/curl/gnupg：用于添加 MongoDB 官方源
# - mongodb-database-tools：提供 mongodump / mongorestore 等备份恢复工具
RUN apt-get update && apt-get install -y --no-install-recommends \
        wget curl gnupg ca-certificates \
    && curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc \
        | gpg --dearmor -o /usr/share/keyrings/mongodb-server-8.0.gpg \
    && echo "deb [ signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/debian bookworm/mongodb-org/8.0 main" \
        > /etc/apt/sources.list.d/mongodb-org-8.0.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends mongodb-database-tools \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 更换pip源
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
RUN pip install --upgrade pip

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 暴露端口（FastAPI 默认 8000）
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app:app", "--reload", "--host", "0.0.0.0", "--port", "8000", "--workers 4"]
