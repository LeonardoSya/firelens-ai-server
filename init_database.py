#!/usr/bin/env python3
"""
数据库初始化脚本
使用 Python 执行数据库初始化
"""

import sys
import os
import logging
from sqlalchemy import create_engine, text

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings, get_database_url

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def read_sql_file(file_path):
    """读取 SQL 文件内容"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return content
    except Exception as e:
        logger.error(f"读取 SQL 文件失败: {e}")
        return None


def execute_sql_script(engine, sql_content):
    """执行 SQL 脚本"""
    try:
        with engine.connect() as conn:
            # 分割 SQL 语句（以分号分隔）
            statements = [
                stmt.strip() for stmt in sql_content.split(";") if stmt.strip()
            ]

            for i, statement in enumerate(statements, 1):
                if statement:
                    try:
                        logger.info(f"执行 SQL 语句 {i}/{len(statements)}")
                        conn.execute(text(statement))
                        conn.commit()
                        logger.info(f"✅ SQL 语句 {i} 执行成功")
                    except Exception as e:
                        logger.warning(f"⚠️  SQL 语句 {i} 执行失败: {e}")
                        # 继续执行其他语句
                        continue

        return True

    except Exception as e:
        logger.error(f"执行 SQL 脚本失败: {e}")
        return False


def main():
    """主函数"""
    try:
        logger.info("🔥 开始数据库初始化...")

        # 获取数据库连接
        database_url = get_database_url()
        logger.info(f"连接数据库: {database_url[:50]}...")

        # 创建数据库引擎
        engine = create_engine(database_url, echo=False)

        # 测试连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT current_database()"))
            db_name = result.fetchone()[0]
            logger.info(f"✅ 数据库连接成功: {db_name}")

        # 读取初始化脚本
        sql_file = "init.sql"
        if not os.path.exists(sql_file):
            logger.error(f"❌ SQL 文件不存在: {sql_file}")
            return 1

        logger.info(f"读取 SQL 文件: {sql_file}")
        sql_content = read_sql_file(sql_file)

        if not sql_content:
            logger.error("❌ 无法读取 SQL 文件内容")
            return 1

        # 执行初始化脚本
        logger.info("执行数据库初始化脚本...")
        if execute_sql_script(engine, sql_content):
            logger.info("🎉 数据库初始化完成！")

            # 验证表是否创建成功
            logger.info("验证表创建...")
            with engine.connect() as conn:
                # 检查火点表
                result = conn.execute(
                    text(
                        """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'fire_hotspots'
                    )
                """
                    )
                )
                fire_hotspots_exists = result.fetchone()[0]

                # 检查聚类表
                result = conn.execute(
                    text(
                        """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'fire_clusters'
                    )
                """
                    )
                )
                fire_clusters_exists = result.fetchone()[0]

                # 检查查询历史表
                result = conn.execute(
                    text(
                        """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'query_history'
                    )
                """
                    )
                )
                query_history_exists = result.fetchone()[0]

                logger.info(
                    f"fire_hotspots 表: {'✅ 存在' if fire_hotspots_exists else '❌ 不存在'}"
                )
                logger.info(
                    f"fire_clusters 表: {'✅ 存在' if fire_clusters_exists else '❌ 不存在'}"
                )
                logger.info(
                    f"query_history 表: {'✅ 存在' if query_history_exists else '❌ 不存在'}"
                )

                if (
                    fire_hotspots_exists
                    and fire_clusters_exists
                    and query_history_exists
                ):
                    logger.info("🎉 所有表创建成功！")
                    return 0
                else:
                    logger.error("💥 部分表创建失败")
                    return 1
        else:
            logger.error("💥 数据库初始化失败")
            return 1

    except Exception as e:
        logger.error(f"💥 初始化过程异常: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
