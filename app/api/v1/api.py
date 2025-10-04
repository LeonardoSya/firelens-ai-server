"""
API v1 路由汇总
整合所有 API 端点
"""
from fastapi import APIRouter

from app.api.v1.endpoints import clustering, nlp, health

# 创建 API v1 路由器
api_router = APIRouter()

# 包含各个模块的路由
api_router.include_router(clustering.router)
api_router.include_router(nlp.router)
api_router.include_router(health.router)

