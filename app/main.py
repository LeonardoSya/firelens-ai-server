"""
Firelens AI Server 主应用
FastAPI 应用入口点
"""

import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.api.v1.api import api_router

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# 应用启动时间
app_start_time = time.time()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("🚀 Firelens AI Server 启动中...")
    logger.info(f"📊 应用版本: {settings.app_version}")
    logger.info(f"🔧 调试模式: {settings.debug}")
    logger.info(f"🌐 服务地址: http://{settings.host}:{settings.port}")

    # 这里可以添加启动时的初始化逻辑
    # 例如：数据库连接池初始化、缓存预热等

    yield

    # 关闭时执行
    logger.info("🛑 Firelens AI Server 关闭中...")
    # 这里可以添加关闭时的清理逻辑
    # 例如：关闭数据库连接、清理临时文件等


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    Firelens AI Server - 全球火灾动态监测系统 AI 微服务
    
    ## 功能特性
    
    * **火点聚类分析**: 使用 DBSCAN 算法对火点进行空间聚类
    * **自然语言查询**: 将自然语言转换为结构化数据库查询
    * **实时数据处理**: 处理全球火点热点数据
    * **RESTful API**: 提供完整的 REST API 接口
    
    ## 技术栈
    
    * FastAPI - 高性能 Web 框架
    * PostgreSQL - 主数据库
    * GeoPandas - 地理空间数据处理
    * Scikit-learn - 机器学习算法
    * OpenAI/Google AI - 自然语言处理
    """,
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url=f"{settings.api_v1_prefix}/docs",
    redoc_url=f"{settings.api_v1_prefix}/redoc",
    lifespan=lifespan,
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    # Allow specific frontend and all others
    allow_origins=[
        "http://localhost:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加受信任主机中间件
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else ["localhost", "127.0.0.1"],
)


# 添加请求处理中间件
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """添加请求处理时间头"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# 添加请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录请求日志"""
    start_time = time.time()

    # 记录请求开始
    logger.info(f"📥 {request.method} {request.url.path} - 开始处理")

    response = await call_next(request)

    # 计算处理时间
    process_time = time.time() - start_time

    # 记录请求完成
    logger.info(
        f"📤 {request.method} {request.url.path} - "
        f"状态码: {response.status_code} - "
        f"处理时间: {process_time:.3f}s"
    )

    return response


# 全局异常处理器
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP 异常处理器"""
    logger.error(f"HTTP 异常: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": "HTTPException",
                "status_code": exc.status_code,
                "detail": exc.detail,
                "path": str(request.url.path),
            }
        },
    )


@app.exception_handler(StarletteHTTPException)
async def starlette_http_exception_handler(
    request: Request, exc: StarletteHTTPException
):
    """Starlette HTTP 异常处理器"""
    logger.error(f"Starlette HTTP 异常: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": "StarletteHTTPException",
                "status_code": exc.status_code,
                "detail": exc.detail,
                "path": str(request.url.path),
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求验证异常处理器"""
    logger.error(f"请求验证异常: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "type": "ValidationError",
                "status_code": 422,
                "detail": "请求参数验证失败",
                "errors": exc.errors(),
                "path": str(request.url.path),
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """通用异常处理器"""
    logger.error(f"未处理的异常: {type(exc).__name__} - {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "InternalServerError",
                "status_code": 500,
                "detail": "服务器内部错误",
                "path": str(request.url.path),
            }
        },
    )


# 根路径
@app.get("/", tags=["root"])
async def root():
    """根路径 - 返回 API 信息"""
    uptime_seconds = time.time() - app_start_time

    return {
        "message": "🔥 Firelens AI Server",
        "version": settings.app_version,
        "status": "running",
        "uptime_seconds": round(uptime_seconds, 2),
        "docs_url": f"{settings.api_v1_prefix}/docs",
        "health_check": f"{settings.api_v1_prefix}/health",
        "features": ["火点聚类分析", "自然语言查询", "实时数据处理", "RESTful API"],
    }


# 包含 API 路由
app.include_router(api_router, prefix=settings.api_v1_prefix)


# 应用信息端点
@app.get("/info", tags=["info"])
async def app_info():
    """应用信息"""
    uptime_seconds = time.time() - app_start_time

    return {
        "app_name": settings.app_name,
        "version": settings.app_version,
        "debug": settings.debug,
        "uptime_seconds": round(uptime_seconds, 2),
        "python_version": "3.9.6",
        "fastapi_version": "0.104.1",
        "endpoints": {
            "clustering": f"{settings.api_v1_prefix}/clustering",
            "nlp": f"{settings.api_v1_prefix}/nlp",
            "health": f"{settings.api_v1_prefix}/health",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True,
    )
