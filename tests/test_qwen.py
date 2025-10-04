#!/usr/bin/env python3
"""
测试阿里千问 API 连通性
"""

import sys
import os
import asyncio
import logging

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
from app.models.fire_event import NLQueryRequest

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_qwen_connection():
    """测试千问 API 连接"""
    try:
        logger.info("🔥 开始测试阿里千问 API 连通性...")
        
        # 创建 LLM 服务实例
        llm_service = LLMService()
        
        # 检查配置
        if not llm_service.qwen_api_key:
            logger.error("❌ 未配置千问 API 密钥")
            return False
        
        logger.info(f"✅ 千问 API 密钥已配置: {llm_service.qwen_api_key[:10]}...")
        logger.info(f"✅ 千问模型: {llm_service.qwen_model}")
        logger.info(f"✅ 千问 API URL: {llm_service.qwen_api_url}")
        
        # 测试简单查询
        test_query = "显示过去3天的火点数据"
        logger.info(f"🧪 测试查询: {test_query}")
        
        request = NLQueryRequest(
            query=test_query,
            user_id="test_user",
            session_id="test_session"
        )
        
        # 调用 API
        response = await llm_service.process_natural_language_query(request)
        
        if response.success:
            logger.info("🎉 千问 API 调用成功！")
            logger.info(f"📝 原始响应: {response.raw_llm_response}")
            if response.structured_query:
                logger.info(f"📊 结构化查询: {response.structured_query}")
            return True
        else:
            logger.error(f"❌ 千问 API 调用失败: {response.message}")
            return False
            
    except Exception as e:
        logger.error(f"💥 测试过程异常: {e}")
        return False


async def main():
    """主函数"""
    try:
        logger.info("🚀 开始测试阿里千问 API...")
        
        success = await test_qwen_connection()
        
        if success:
            logger.info("🎉 所有测试通过！千问 API 连接正常")
            return 0
        else:
            logger.error("💥 测试失败！请检查配置")
            return 1
            
    except Exception as e:
        logger.error(f"💥 测试异常: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
