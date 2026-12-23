"""FastAPI 最小服务（修复模式）。

端点：
- GET  /api/health        健康检查
- POST /api/register      注册终端公钥（不接收私钥）
- POST /api/auth/start    提交承诺 R，返回 session_id、挑战 c、expires_in
- POST /api/auth/verify   提交响应 s，原子校验并标记会话已使用
- GET  /api/terminals     终端列表
- GET  /api/sessions      会话列表（不含任何私钥）

所有错误返回统一 JSON：``{"error": CODE, "message": ...}``。
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config, errors, params, report, schemas, storage, vuln

TITLE = "zk-auth (Schnorr identity authentication, RFC 5114 2048/256)"


def _parse_hex(value: str, field: str) -> int:
    try:
        return params.hex_to_int(value)
    except ValueError as exc:
        raise errors.invalid_request(f"{field} must be a valid hex string") from exc


def _pick_challenge(app: FastAPI) -> int:
    """按实验开关选择挑战源；默认（修复模式）使用 CSPRNG。"""
    settings: config.Settings = app.state.settings
    if settings.vuln_replay:
        return vuln.fixed_challenge()
    if settings.vuln_predictable:
        return app.state.predictable_challenge.next()
    return params.random_challenge()


def create_app(settings: config.Settings | None = None) -> FastAPI:
    settings = settings or config.get_settings()
    store = storage.Storage(
        settings.db_path,
        allow_duplicate_commitment=settings.allow_duplicate_commitment,
        allow_session_reuse=settings.allow_session_reuse,
    )

    app = FastAPI(title=TITLE, version="0.1.0")
    app.state.settings = settings
    app.state.store = store
    if settings.vulnerable:
        vuln.warn_experiment_mode(settings)
        app.state.predictable_challenge = vuln.PredictableChallenge()

    @app.exception_handler(errors.AppError)
    async def _app_error_handler(request: Request, exc: errors.AppError):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=400, content={"error": "INVALID_REQUEST", "message": "invalid or missing fields"})

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/api/register", status_code=201)
    def register(req: schemas.RegisterRequest) -> dict:
        terminal_id = req.terminal_id.strip()
        if not terminal_id:
            raise errors.invalid_request("terminal_id must not be empty")
        y = _parse_hex(req.public_key, "public_key")
        if not params.is_valid_group_element(y):
            raise errors.invalid_request("public_key is not a valid group element")
        public_key_hex = params.int_to_hex(y)
        record = store.register_terminal(terminal_id, public_key_hex)
        return {
            "status": "registered",
            "terminal_id": record["terminal_id"],
            "public_key": record["public_key"],
            "registered_at": record["created_at"],
        }

    @app.post("/api/auth/start")
    def auth_start(req: schemas.AuthStartRequest) -> dict:
        terminal_id = req.terminal_id.strip()
        if not terminal_id:
            raise errors.invalid_request("terminal_id must not be empty")
        R = _parse_hex(req.R, "R")
        if not params.is_valid_group_element(R):
            raise errors.invalid_request("R is not a valid group element")

        c = _pick_challenge(app)
        record = store.start_session(
            terminal_id,
            params.int_to_hex(R),
            params.int_to_hex(c),
            settings.session_ttl_seconds,
        )
        return {
            "session_id": record["session_id"],
            "c": record["challenge"],
            "expires_in": settings.session_ttl_seconds,
        }

    @app.post("/api/auth/verify")
    def auth_verify(req: schemas.AuthVerifyRequest) -> dict:
        terminal_id = req.terminal_id.strip()
        s = _parse_hex(req.s, "s")
        if not params.is_valid_scalar(s):
            raise errors.invalid_request("s is out of range [0, q-1]")

        def _verify(R: int, c: int, y: int, s_val: int) -> bool:
            return params.verify(R, c, s_val, y)

        record = store.consume_session(req.session_id, terminal_id, params.int_to_hex(s), _verify)
        return {
            "status": "success",
            "authenticated": True,
            "session_id": record["session_id"],
            "terminal_id": record["terminal_id"],
        }

    @app.get("/api/terminals")
    def list_terminals() -> dict:
        return {"terminals": store.list_terminals()}

    @app.get("/api/sessions")
    def list_sessions() -> dict:
        return {"sessions": store.list_sessions()}

    # ---------------------------------------------------------------------
    # Web 控制台（T-004）：只读报告 + 静态资源；不提供任何实验开关。
    # ---------------------------------------------------------------------

    @app.get("/api/report")
    def api_report() -> dict:
        return report.build_report(store, settings)

    if report.STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(report.STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(str(report.INDEX_PATH))

    return app


# ---------------------------------------------------------------------------
# 惰性应用入口（T-004 修复）
#
# 之前模块级 ``app = create_app()`` 会在 ``import zk_auth.api`` 时立即创建
# SQLite 数据库文件（默认 ``data/zk_auth.db``），从而在仓库目录留下副作用。
# 现在改为 PEP 562 模块级 ``__getattr__``：只有当 uvicorn 等服务真正访问
# ``zk_auth.api:app`` 时才构建应用，数据库路径仍由配置（``ZK_AUTH_DB_PATH``）
# 决定。测试请直接使用 ``create_app(settings)`` 工厂函数。
# ---------------------------------------------------------------------------

_app_instance: FastAPI | None = None


def _get_app() -> FastAPI:
    global _app_instance
    if _app_instance is None:
        _app_instance = create_app()
    return _app_instance


def __getattr__(name: str):
    if name == "app":
        return _get_app()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
