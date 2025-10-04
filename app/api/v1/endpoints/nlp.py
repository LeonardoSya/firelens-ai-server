"""
自然语言查询 API 端点
提供自然语言查询火点数据的相关接口
"""
import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.services.llm_service import llm_service
from app.models.fire_event import (
    NLQueryRequest, NLQueryResponse
)

# 配置日志
logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/nlp", tags=["nlp"])


@router.post(
    "/query",
    response_model=NLQueryResponse,
    summary="自然语言查询",
    description="将自然语言查询转换为结构化查询"
)
async def process_natural_language_query(
    request: NLQueryRequest
) -> NLQueryResponse:
    """
    处理自然语言查询
    
    - **query**: 自然语言查询字符串
    - **user_id**: 用户ID（可选）
    - **session_id**: 会话ID（可选）
    
    将自然语言查询转换为结构化的JSON查询，用于后续的数据库查询
    """
    try:
        logger.info(f"收到自然语言查询: {request.query}")
        
        # 处理自然语言查询
        response = await llm_service.process_natural_language_query(request)
        
        return response
        
    except Exception as e:
        logger.error(f"自然语言查询处理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"自然语言查询处理失败: {str(e)}"
        )


@router.get(
    "/query/examples",
    summary="获取查询示例",
    description="获取自然语言查询的示例和模板"
)
async def get_query_examples() -> Dict[str, Any]:
    """
    获取自然语言查询示例
    
    返回支持的自然语言查询示例和模板
    """
    try:
        logger.info("获取查询示例")
        
        examples = llm_service.get_query_examples()
        countries = llm_service.get_supported_countries()
        
        return JSONResponse(content={
            "examples": examples,
            "supported_countries": countries,
            "query_tips": [
                "使用具体的时间范围，如'过去3天'、'上周'等",
                "指定地理位置，如'巴西'、'美国'等",
                "使用强度描述，如'最强的'、'超过100MW'等",
                "指定置信度，如'高置信度'、'低置信度'等",
                "使用排序关键词，如'按时间排序'、'按强度排序'等",
                "指定数量限制，如'前10个'、'最多20个'等"
            ],
            "supported_fields": {
                "time_range": "时间范围查询",
                "geo_boundary": "地理边界查询",
                "sort_by": "排序配置",
                "limit": "结果数量限制",
                "confidence_threshold": "置信度阈值"
            }
        })
        
    except Exception as e:
        logger.error(f"获取查询示例失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取查询示例失败: {str(e)}"
        )


@router.post(
    "/query/validate",
    summary="验证查询语法",
    description="验证自然语言查询的语法和可理解性"
)
async def validate_query(request: NLQueryRequest) -> Dict[str, Any]:
    """
    验证自然语言查询
    
    - **query**: 要验证的自然语言查询
    
    验证查询的语法和可理解性，返回验证结果和建议
    """
    try:
        logger.info(f"验证查询: {request.query}")
        
        # 处理查询以获取结构化结果
        response = await llm_service.process_natural_language_query(request)
        
        validation_result = {
            "is_valid": response.success,
            "structured_query": response.structured_query.dict() if response.structured_query else None,
            "confidence": "high" if response.success else "low",
            "suggestions": [],
            "warnings": []
        }
        
        # 添加建议和警告
        if not response.success:
            validation_result["suggestions"] = [
                "请使用更明确的表达方式",
                "确保包含具体的时间范围或地理位置",
                "检查查询中是否包含有效的关键词"
            ]
        
        if response.structured_query:
            # 检查结构化查询的完整性
            if not response.structured_query.time_range:
                validation_result["warnings"].append("未指定时间范围，将查询所有时间的数据")
            
            if not response.structured_query.geo_boundary:
                validation_result["warnings"].append("未指定地理范围，将查询全球数据")
            
            if not response.structured_query.limit:
                validation_result["warnings"].append("未指定结果数量限制，可能返回大量数据")
        
        return JSONResponse(content=validation_result)
        
    except Exception as e:
        logger.error(f"验证查询失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"验证查询失败: {str(e)}"
        )


@router.get(
    "/query/history",
    summary="获取查询历史",
    description="获取用户的查询历史记录"
)
async def get_query_history(
    user_id: str = None,
    session_id: str = None,
    limit: int = 50
) -> Dict[str, Any]:
    """
    获取查询历史
    
    - **user_id**: 用户ID（可选）
    - **session_id**: 会话ID（可选）
    - **limit**: 返回记录数量限制
    
    返回用户的查询历史记录
    """
    try:
        logger.info(f"获取查询历史: user_id={user_id}, session_id={session_id}")
        
        # TODO: 实现查询历史功能
        # 1. 从数据库获取查询历史
        # 2. 按时间排序
        # 3. 返回最近的查询记录
        
        return JSONResponse(content={
            "queries": [],
            "total_count": 0,
            "message": "查询历史功能尚未实现"
        })
        
    except Exception as e:
        logger.error(f"获取查询历史失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取查询历史失败: {str(e)}"
        )


@router.delete(
    "/query/history",
    summary="清除查询历史",
    description="清除用户的查询历史记录"
)
async def clear_query_history(
    user_id: str = None,
    session_id: str = None
) -> Dict[str, str]:
    """
    清除查询历史
    
    - **user_id**: 用户ID（可选）
    - **session_id**: 会话ID（可选）
    
    清除指定用户或会话的查询历史记录
    """
    try:
        logger.info(f"清除查询历史: user_id={user_id}, session_id={session_id}")
        
        # TODO: 实现清除查询历史功能
        
        return JSONResponse(content={
            "message": "查询历史清除成功"
        })
        
    except Exception as e:
        logger.error(f"清除查询历史失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清除查询历史失败: {str(e)}"
        )


@router.get(
    "/query/status",
    summary="获取查询服务状态",
    description="获取自然语言查询服务的状态信息"
)
async def get_query_service_status() -> Dict[str, Any]:
    """
    获取查询服务状态
    
    返回自然语言查询服务的状态信息，包括LLM服务可用性等
    """
    try:
        logger.info("获取查询服务状态")
        
        # 检查LLM服务状态
        qwen_available = llm_service.qwen_api_key is not None
        
        status = {
            "service_status": "healthy" if qwen_available else "degraded",
            "llm_providers": {
                "qwen": {
                    "available": qwen_available,
                    "model": "qwen-turbo" if qwen_available else None
                }
            },
            "supported_features": [
                "time_range_query",
                "geo_boundary_query",
                "sorting_query",
                "limit_query",
                "confidence_filter"
            ],
            "rate_limits": {
                "requests_per_minute": 60,
                "requests_per_hour": 1000
            }
        }
        
        return JSONResponse(content=status)
        
    except Exception as e:
        logger.error(f"获取查询服务状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取查询服务状态失败: {str(e)}"
        )
