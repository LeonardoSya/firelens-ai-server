"""
LLM 服务
处理自然语言查询并转换为结构化查询
"""
import time
import json
import logging
from typing import Optional, Dict, Any
import httpx

from app.core.config import settings, get_qwen_config
from app.models.fire_event import (
    NLQueryRequest, NLQueryResponse, StructuredQuery,
    TimeRange, GeoBoundary, SortBy, ConfidenceLevel
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMService:
    """LLM 服务类 - 仅支持阿里千问"""
    
    def __init__(self):
        """初始化LLM服务"""
        self.qwen_api_key = None
        self.qwen_model = None
        self.qwen_api_url = None
        self._setup_client()
    
    def _setup_client(self):
        """设置阿里千问客户端"""
        try:
            # 设置千问API配置
            qwen_config = get_qwen_config()
            if qwen_config['api_key']:
                self.qwen_api_key = qwen_config['api_key']
                self.qwen_model = qwen_config['model']
                self.qwen_api_url = qwen_config['api_url']
                logger.info("阿里千问客户端初始化成功")
            else:
                logger.warning("未配置阿里千问API密钥")
                
        except Exception as e:
            logger.error(f"阿里千问客户端初始化失败: {e}")
    
    def _get_system_prompt(self) -> str:
        """获取系统提示词"""
        return """你是一个专业的火点数据分析助手。你的目标是将用户的自然语言问题转换为结构化的JSON查询。

数据库包含火点热点数据，具有以下字段：
- latitude: 纬度 (float, -90到90)
- longitude: 经度 (float, -180到180)
- acq_date: 获取日期 (string, YYYY-MM-DD格式)
- acq_time: 获取时间 (string, HHMM格式)
- confidence: 置信度 (string, 'low', 'nominal', 'high')
- frp: 火辐射功率 (float, 单位MW)
- daynight: 白天/夜晚 (string, 'D'或'N')

基于用户的问题，生成一个JSON对象，包含以下可能的键：
- time_range: { "start": "YYYY-MM-DD", "end": "YYYY-MM-DD" }
- geo_boundary: { "type": "bbox", "coords": [min_lon, min_lat, max_lon, max_lat] } 或 { "type": "country", "name": "国家名称" }
- sort_by: { "field": "frp" 或 "acq_date", "order": "desc" 或 "asc" }
- limit: 整数
- confidence_threshold: "low", "nominal" 或 "high"

如果无法确定某个键的值，请省略该键。只返回JSON对象，不要包含其他文本。

示例：
用户问题: "显示巴西过去7天最强大的10个火点"
JSON响应: {
  "time_range": {
    "start": "2024-01-01",
    "end": "2024-01-08"
  },
  "geo_boundary": {
    "type": "country",
    "name": "Brazil"
  },
  "sort_by": {
    "field": "frp",
    "order": "desc"
  },
  "limit": 10
}"""
    
    
    async def _call_qwen_ai(self, query: str) -> Optional[str]:
        """调用阿里千问API"""
        if not self.qwen_api_key:
            return None
        
        try:
            headers = {
                "Authorization": f"Bearer {self.qwen_api_key}",
                "Content-Type": "application/json",
            }
            
            data = {
                "model": self.qwen_model,
                "input": {
                    "messages": [
                        {
                            "role": "system",
                            "content": self._get_system_prompt()
                        },
                        {
                            "role": "user",
                            "content": query
                        }
                    ]
                },
                "parameters": {
                    "temperature": 0.1,
                    "max_tokens": 500
                }
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.qwen_api_url,
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if 'output' in result and 'text' in result['output']:
                        return result['output']['text'].strip()
                    elif 'output' in result and 'choices' in result['output']:
                        return result['output']['choices'][0]['message']['content'].strip()
                    else:
                        logger.error(f"千问API响应格式错误: {result}")
                        return None
                else:
                    logger.error(f"千问API调用失败: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"千问API调用失败: {e}")
            return None
    
    def _parse_llm_response(self, response: str) -> Optional[StructuredQuery]:
        """解析LLM响应为结构化查询"""
        try:
            # 清理响应文本，提取JSON部分
            response = response.strip()
            
            # 查找JSON对象
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx == -1 or end_idx == 0:
                logger.warning("LLM响应中未找到有效的JSON对象")
                return None
            
            json_str = response[start_idx:end_idx]
            data = json.loads(json_str)
            
            # 构建结构化查询
            structured_query = StructuredQuery()
            
            # 解析时间范围
            if 'time_range' in data:
                time_range_data = data['time_range']
                structured_query.time_range = TimeRange(
                    start=time_range_data['start'],
                    end=time_range_data['end']
                )
            
            # 解析地理边界
            if 'geo_boundary' in data:
                geo_data = data['geo_boundary']
                structured_query.geo_boundary = GeoBoundary(
                    type=geo_data['type'],
                    coords=geo_data.get('coords'),
                    name=geo_data.get('name')
                )
            
            # 解析排序配置
            if 'sort_by' in data:
                sort_data = data['sort_by']
                structured_query.sort_by = SortBy(
                    field=sort_data['field'],
                    order=sort_data['order']
                )
            
            # 解析其他字段
            if 'limit' in data:
                structured_query.limit = data['limit']
            
            if 'confidence_threshold' in data:
                confidence_value = data['confidence_threshold']
                if confidence_value in ['low', 'nominal', 'high']:
                    structured_query.confidence_threshold = ConfidenceLevel(confidence_value)
            
            return structured_query
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}")
            return None
        except Exception as e:
            logger.error(f"解析LLM响应失败: {e}")
            return None
    
    async def process_natural_language_query(self, request: NLQueryRequest) -> NLQueryResponse:
        """
        处理自然语言查询
        
        Args:
            request: 自然语言查询请求
            
        Returns:
            NLQueryResponse: 查询响应
        """
        start_time = time.time()
        
        try:
            logger.info(f"处理自然语言查询: {request.query}")
            
            # 调用阿里千问
            llm_response = await self._call_qwen_ai(request.query)
            
            if not llm_response:
                processing_time = time.time() - start_time
                return NLQueryResponse(
                    success=False,
                    message="阿里千问服务不可用，请检查API配置",
                    structured_query=None,
                    raw_llm_response=None,
                    processing_time_seconds=processing_time
                )
            
            # 解析LLM响应
            structured_query = self._parse_llm_response(llm_response)
            
            processing_time = time.time() - start_time
            
            if structured_query:
                logger.info("成功解析自然语言查询")
                return NLQueryResponse(
                    success=True,
                    message="成功解析自然语言查询",
                    structured_query=structured_query,
                    raw_llm_response=llm_response,
                    processing_time_seconds=processing_time
                )
            else:
                logger.warning("无法解析LLM响应为结构化查询")
                return NLQueryResponse(
                    success=False,
                    message="无法解析自然语言查询，请尝试更明确的表达",
                    structured_query=None,
                    raw_llm_response=llm_response,
                    processing_time_seconds=processing_time
                )
                
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"处理自然语言查询失败: {e}")
            
            return NLQueryResponse(
                success=False,
                message=f"查询处理失败: {str(e)}",
                structured_query=None,
                raw_llm_response=None,
                processing_time_seconds=processing_time
            )
    
    def get_supported_countries(self) -> Dict[str, str]:
        """获取支持的国家列表"""
        return {
            "Brazil": "巴西",
            "United States": "美国",
            "Canada": "加拿大",
            "Australia": "澳大利亚",
            "Russia": "俄罗斯",
            "China": "中国",
            "India": "印度",
            "Indonesia": "印度尼西亚",
            "Argentina": "阿根廷",
            "Chile": "智利",
            "South Africa": "南非",
            "Mexico": "墨西哥",
            "Peru": "秘鲁",
            "Colombia": "哥伦比亚",
            "Venezuela": "委内瑞拉",
            "Bolivia": "玻利维亚",
            "Paraguay": "巴拉圭",
            "Uruguay": "乌拉圭",
            "Guyana": "圭亚那",
            "Suriname": "苏里南",
            "French Guiana": "法属圭亚那"
        }
    
    def get_query_examples(self) -> Dict[str, str]:
        """获取查询示例"""
        return {
            "时间查询": "显示过去3天的所有火点",
            "地理查询": "显示巴西境内的火点",
            "强度查询": "显示火辐射功率超过100MW的火点",
            "置信度查询": "显示高置信度的火点",
            "复合查询": "显示巴西过去7天最强大的10个火点",
            "排序查询": "按时间排序显示最近的火点",
            "限制查询": "显示前20个最强的火点"
        }


# 创建全局服务实例
llm_service = LLMService()

