#!/usr/bin/env python3
"""
数据库连接测试脚本
测试 Vercel PostgreSQL 数据库连接
"""

import sys
import os
import asyncio
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings, get_database_url, get_database_url_unpooled

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_database_connection():
    """测试数据库连接"""
    try:
        logger.info("🔍 测试 Vercel PostgreSQL 数据库连接...")
        
        # 使用池化连接
        database_url = get_database_url()
        logger.info(f"连接URL: {database_url[:50]}...")
        
        # 创建引擎
        engine = create_engine(
            database_url,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            echo=False
        )
        
        # 测试连接
        with engine.connect() as conn:
            # 执行简单查询
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            logger.info(f"✅ 数据库连接成功")
            logger.info(f"PostgreSQL 版本: {version}")
            
            # 测试数据库名称
            result = conn.execute(text("SELECT current_database()"))
            db_name = result.fetchone()[0]
            logger.info(f"数据库名称: {db_name}")
            
            # 测试用户权限
            result = conn.execute(text("SELECT current_user"))
            user = result.fetchone()[0]
            logger.info(f"当前用户: {user}")
            
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"❌ 数据库连接失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 连接测试异常: {e}")
        return False


def test_database_operations():
    """测试数据库操作"""
    try:
        logger.info("🔧 测试数据库操作...")
        
        database_url = get_database_url()
        engine = create_engine(database_url, echo=False)
        
        with engine.connect() as conn:
            # 测试创建表
            logger.info("创建测试表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS test_table (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            logger.info("✅ 测试表创建成功")
            
            # 测试插入数据
            logger.info("插入测试数据...")
            conn.execute(text("""
                INSERT INTO test_table (name) VALUES ('test_data')
            """))
            conn.commit()
            logger.info("✅ 测试数据插入成功")
            
            # 测试查询数据
            logger.info("查询测试数据...")
            result = conn.execute(text("SELECT * FROM test_table"))
            rows = result.fetchall()
            logger.info(f"✅ 查询成功，共 {len(rows)} 条记录")
            
            # 测试删除表
            logger.info("清理测试表...")
            conn.execute(text("DROP TABLE IF EXISTS test_table"))
            conn.commit()
            logger.info("✅ 测试表清理完成")
            
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"❌ 数据库操作失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 操作测试异常: {e}")
        return False


def test_fire_hotspots_table():
    """测试火点表操作"""
    try:
        logger.info("🔥 测试火点表操作...")
        
        database_url = get_database_url()
        engine = create_engine(database_url, echo=False)
        
        with engine.connect() as conn:
            # 检查火点表是否存在
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'fire_hotspots'
                )
            """))
            table_exists = result.fetchone()[0]
            
            if table_exists:
                logger.info("✅ fire_hotspots 表已存在")
                
                # 检查表结构
                result = conn.execute(text("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = 'fire_hotspots'
                    ORDER BY ordinal_position
                """))
                columns = result.fetchall()
                logger.info(f"表结构: {[col[0] for col in columns]}")
                
                # 检查数据量
                result = conn.execute(text("SELECT COUNT(*) FROM fire_hotspots"))
                count = result.fetchone()[0]
                logger.info(f"火点数据量: {count}")
                
            else:
                logger.warning("⚠️  fire_hotspots 表不存在，需要运行数据库初始化脚本")
                
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"❌ 火点表测试失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 火点表测试异常: {e}")
        return False


def test_unpooled_connection():
    """测试无池化连接"""
    try:
        logger.info("🔗 测试无池化连接...")
        
        database_url_unpooled = get_database_url_unpooled()
        logger.info(f"无池化连接URL: {database_url_unpooled[:50]}...")
        
        engine = create_engine(database_url_unpooled, echo=False)
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT current_database()"))
            db_name = result.fetchone()[0]
            logger.info(f"✅ 无池化连接成功，数据库: {db_name}")
            
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"❌ 无池化连接失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 无池化连接测试异常: {e}")
        return False


def main():
    """主测试函数"""
    logger.info("🔥 开始 Vercel PostgreSQL 数据库测试...")
    
    tests = [
        ("数据库连接", test_database_connection),
        ("数据库操作", test_database_operations),
        ("火点表检查", test_fire_hotspots_table),
        ("无池化连接", test_unpooled_connection)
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
        logger.info("🎉 所有数据库测试通过！")
        return 0
    else:
        logger.error("💥 部分数据库测试失败，请检查配置。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
