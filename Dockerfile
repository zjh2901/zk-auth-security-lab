# zk-auth 单容器镜像：FastAPI + 静态 Web 控制台 + SQLite（数据卷持久化）。
# 容器内以非 root 用户 appuser 运行；默认修复模式，实验脆弱开关默认关闭。

FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    ZK_AUTH_PORT=8000 \
    ZK_AUTH_DB_PATH=/data/zk_auth.db \
    ZK_AUTH_SESSION_TTL=120

WORKDIR /app

# 先安装依赖以利用 Docker 层缓存。
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 拷贝源码（含静态资源），随后创建非 root 用户与数据目录。
COPY src/ ./src/

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /data

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os,urllib.request; p=os.environ.get('ZK_AUTH_PORT','8000'); urllib.request.urlopen('http://127.0.0.1:'+p+'/api/health', timeout=3)"

CMD ["sh", "-c", "python -m uvicorn zk_auth.api:app --host 0.0.0.0 --port ${ZK_AUTH_PORT}"]
