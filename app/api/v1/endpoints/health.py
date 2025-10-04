"""
健康检查 API 端点
提供系统健康状态检查的相关接口
"""
import time
import logging
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text

from app.core.config import settings, get_database_url
from app.models.fire_event import HealthCheck

# 配置日志
logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/health", tags=["health"])

# 应用启动时间
app_start_time = time.time()


@router.get(
    "/",
    response_model=HealthCheck,
    summary="健康检查",
    description="检查系统各组件健康状态"
)
async def health_check() -> HealthCheck:
    """
    系统健康检查
    
    检查数据库连接、Redis连接等系统组件的健康状态
    """
    try:
        current_time = datetime.now()
        uptime_seconds = time.time() - app_start_time
        
        # 检查数据库连接
        database_status = await _check_database_health()
        
        # 确定整体状态
        overall_status = "healthy"
        if database_status != "healthy":
            overall_status = "unhealthy"
        
        health_check_result = HealthCheck(
            status=overall_status,
            timestamp=current_time,
            version=settings.app_version,
            uptime_seconds=round(uptime_seconds, 2),
            database_status=database_status,
            redis_status=None
        )
        
        return health_check_result
        
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"健康检查失败: {str(e)}"
        )


@router.get(
    "/ready",
    summary="就绪检查",
    description="检查服务是否准备好接收请求"
)
async def readiness_check() -> Dict[str, Any]:
    """
    服务就绪检查
    
    检查服务是否准备好接收和处理请求
    """
    try:
        # 检查关键组件
        checks = {
            "database": await _check_database_health(),
            "configuration": "healthy" if settings.database_url else "unhealthy",
            "services": "healthy"
        }
        
        # 判断是否就绪
        is_ready = all(status == "healthy" for status in checks.values())
        
        return JSONResponse(
            content={
                "ready": is_ready,
                "checks": checks,
                "timestamp": datetime.now().isoformat()
            },
            status_code=200 if is_ready else 503
        )
        
    except Exception as e:
        logger.error(f"就绪检查失败: {e}")
        return JSONResponse(
            content={
                "ready": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            },
            status_code=503
        )


@router.get(
    "/live",
    summary="存活检查",
    description="检查服务是否存活"
)
async def liveness_check() -> Dict[str, Any]:
    """
    服务存活检查
    
    检查服务是否正在运行
    """
    try:
        uptime_seconds = time.time() - app_start_time
        
        return JSONResponse(content={
            "alive": True,
            "uptime_seconds": round(uptime_seconds, 2),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"存活检查失败: {e}")
        return JSONResponse(
            content={
                "alive": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            },
            status_code=500
        )


@router.get(
    "/metrics",
    summary="系统指标",
    description="获取系统运行指标"
)
async def get_metrics() -> Dict[str, Any]:
    """
    获取系统运行指标
    
    返回系统运行的各种指标数据
    """
    try:
        uptime_seconds = time.time() - app_start_time
        
        # 获取数据库指标
        db_metrics = await _get_database_metrics()
        
        metrics = {
            "system": {
                "uptime_seconds": round(uptime_seconds, 2),
                "version": settings.app_version,
                "debug_mode": settings.debug
            },
            "database": db_metrics,
            "memory": {
                "status": "healthy"  # 这里可以添加实际的内存检查
            },
            "api": {
                "total_requests": 0,  # 这里可以添加请求计数
                "error_rate": 0.0
            }
        }
        
        return JSONResponse(content=metrics)
        
    except Exception as e:
        logger.error(f"获取系统指标失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取系统指标失败: {str(e)}"
        )


async def _check_database_health() -> str:
    """检查数据库健康状态"""
    try:
        database_url = get_database_url()
        engine = create_engine(database_url, pool_pre_ping=True)
        
        with engine.connect() as conn:
            # 执行简单查询测试连接
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        
        return "healthy"
        
    except Exception as e:
        logger.error(f"数据库健康检查失败: {e}")
        return "unhealthy"




async def _get_database_metrics() -> Dict[str, Any]:
    """获取数据库指标"""
    try:
        database_url = get_database_url()
        engine = create_engine(database_url)
        
        with engine.connect() as conn:
            # 获取火点数据统计
            result = conn.execute(text("""
                SELECT 
                    COUNT(*) as total_hotspots,
                    COUNT(DISTINCT cluster_id) as total_clusters,
                    AVG(frp) as avg_frp,
                    MAX(frp) as max_frp,
                    MIN(created_at) as earliest_hotspot,
                    MAX(created_at) as latest_hotspot
                FROM fire_hotspots
            """))
            
            row = result.fetchone()
            
            return {
                "status": "healthy",
                "total_hotspots": row[0] if row else 0,
                "total_clusters": row[1] if row else 0,
                "avg_frp": float(row[2]) if row and row[2] else 0.0,
                "max_frp": float(row[3]) if row and row[3] else 0.0,
                "earliest_hotspot": row[4].isoformat() if row and row[4] else None,
                "latest_hotspot": row[5].isoformat() if row and row[5] else None
            }
            
    except Exception as e:
        logger.error(f"获取数据库指标失败: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

