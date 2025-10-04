#!/usr/bin/env python3
"""
Firelens AI Server 测试脚本
用于验证服务是否能够正常启动和运行
"""

import sys
import os
import asyncio
import logging

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.core.config import settings

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_imports():
    """测试所有模块导入"""
    try:
        logger.info("🔍 测试模块导入...")
        
        # 测试核心模块
        from app.core.config import settings
        logger.info("✅ 配置模块导入成功")
        
        # 测试数据模型
        from app.models.fire_event import FireHotspot, FireCluster
        logger.info("✅ 数据模型导入成功")
        
        # 测试服务
        from app.services.clustering_service import clustering_service
        from app.services.llm_service import llm_service
        logger.info("✅ 服务模块导入成功")
        
        # 测试 API 端点
        from app.api.v1.endpoints import clustering, nlp, health
        logger.info("✅ API 端点导入成功")
        
        # 测试主应用
        from app.main import app
        logger.info("✅ 主应用导入成功")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False


def test_configuration():
    """测试配置"""
    try:
        logger.info("🔧 测试配置...")
        
        logger.info(f"应用名称: {settings.app_name}")
        logger.info(f"应用版本: {settings.app_version}")
        logger.info(f"调试模式: {settings.debug}")
        logger.info(f"服务地址: {settings.host}:{settings.port}")
        logger.info(f"API 前缀: {settings.api_v1_prefix}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 配置测试失败: {e}")
        return False


def test_fastapi_app():
    """测试 FastAPI 应用"""
    try:
        logger.info("🚀 测试 FastAPI 应用...")
        
        # 检查应用是否创建成功
        assert app is not None
        logger.info("✅ FastAPI 应用创建成功")
        
        # 检查路由是否注册
        routes = [route.path for route in app.routes]
        expected_routes = [
            "/",
            "/info",
            "/api/v1/clustering/cluster-fires",
            "/api/v1/nlp/query",
            "/api/v1/health/"
        ]
        
        for route in expected_routes:
            if route in routes:
                logger.info(f"✅ 路由 {route} 注册成功")
            else:
                logger.warning(f"⚠️  路由 {route} 未找到")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ FastAPI 应用测试失败: {e}")
        return False


async def test_services():
    """测试服务初始化"""
    try:
        logger.info("🔧 测试服务初始化...")
        
        # 测试聚类服务
        from app.services.clustering_service import clustering_service
        assert clustering_service is not None
        logger.info("✅ 聚类服务初始化成功")
        
        # 测试 LLM 服务
        from app.services.llm_service import llm_service
        assert llm_service is not None
        logger.info("✅ LLM 服务初始化成功")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 服务测试失败: {e}")
        return False


def main():
    """主测试函数"""
    logger.info("🔥 开始 Firelens AI Server 测试...")
    
    tests = [
        ("模块导入", test_imports),
        ("配置测试", test_configuration),
        ("FastAPI 应用", test_fastapi_app),
        ("服务初始化", lambda: asyncio.run(test_services()))
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 运行测试: {test_name}")
        try:
            if test_func():
                logger.info(f"✅ {test_name} 通过")
                passed += 1
            else:
                logger.error(f"❌ {test_name} 失败")
        except Exception as e:
            logger.error(f"❌ {test_name} 异常: {e}")
    
    logger.info(f"\n📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        logger.info("🎉 所有测试通过！服务可以正常启动。")
        return 0
    else:
        logger.error("💥 部分测试失败，请检查配置。")
        return 1


if __name__ == "__main__":
    sys.exit(main())

