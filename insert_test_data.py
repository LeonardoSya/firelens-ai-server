#!/usr/bin/env python3
"""
插入测试数据脚本
向数据库插入一些火点测试数据
"""

import sys
import os
import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings, get_database_url

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def insert_test_data():
    """插入测试火点数据"""
    try:
        logger.info("🔥 插入测试火点数据...")
        
        # 获取数据库连接
        database_url = get_database_url()
        engine = create_engine(database_url, echo=False)
        
        with engine.connect() as conn:
            # 清空现有数据
            logger.info("清空现有测试数据...")
            conn.execute(text("DELETE FROM fire_hotspots WHERE satellite IN ('TEST_TERRA', 'TEST_AQUA')"))
            conn.commit()
            
            # 生成测试数据
            test_data = [
                # 巴西圣保罗附近的火点群（用于测试聚类）
                (-23.5505, -46.6333, '2024-01-01', '1200', 'high', 150.5, 'D', 'TEST_TERRA', '6.1'),
                (-23.5515, -46.6343, '2024-01-01', '1205', 'high', 200.3, 'D', 'TEST_TERRA', '6.1'),
                (-23.5525, -46.6353, '2024-01-01', '1210', 'nominal', 75.2, 'D', 'TEST_TERRA', '6.1'),
                (-23.5535, -46.6363, '2024-01-01', '1215', 'high', 180.7, 'D', 'TEST_TERRA', '6.1'),
                (-23.5545, -46.6373, '2024-01-01', '1220', 'nominal', 95.4, 'D', 'TEST_TERRA', '6.1'),
                
                # 美国纽约附近的火点群
                (40.7128, -74.0060, '2024-01-01', '1300', 'low', 45.8, 'D', 'TEST_AQUA', '6.1'),
                (40.7138, -74.0070, '2024-01-01', '1305', 'nominal', 90.1, 'D', 'TEST_AQUA', '6.1'),
                (40.7148, -74.0080, '2024-01-01', '1310', 'high', 120.3, 'D', 'TEST_AQUA', '6.1'),
                
                # 澳大利亚悉尼附近的火点
                (-33.8688, 151.2093, '2024-01-01', '1400', 'high', 300.0, 'D', 'TEST_TERRA', '6.1'),
                (-33.8698, 151.2103, '2024-01-01', '1405', 'nominal', 85.2, 'D', 'TEST_TERRA', '6.1'),
                
                # 一些分散的火点（用于测试噪声）
                (51.5074, -0.1278, '2024-01-01', '1500', 'low', 25.1, 'D', 'TEST_AQUA', '6.1'),  # 伦敦
                (35.6762, 139.6503, '2024-01-01', '1600', 'nominal', 60.8, 'D', 'TEST_TERRA', '6.1'),  # 东京
                (-22.9068, -43.1729, '2024-01-01', '1700', 'high', 110.5, 'D', 'TEST_AQUA', '6.1'),  # 里约热内卢
            ]
            
            # 插入数据
            logger.info(f"插入 {len(test_data)} 条测试数据...")
            for i, (lat, lon, date, time, confidence, frp, daynight, satellite, version) in enumerate(test_data, 1):
                conn.execute(text("""
                    INSERT INTO fire_hotspots 
                    (latitude, longitude, acq_date, acq_time, confidence, frp, daynight, satellite, version, created_at, updated_at)
                    VALUES (:lat, :lon, :date, :time, :confidence, :frp, :daynight, :satellite, :version, :created_at, :updated_at)
                """), {
                    'lat': lat,
                    'lon': lon,
                    'date': date,
                    'time': time,
                    'confidence': confidence,
                    'frp': frp,
                    'daynight': daynight,
                    'satellite': satellite,
                    'version': version,
                    'created_at': datetime.now(),
                    'updated_at': datetime.now()
                })
                logger.info(f"✅ 插入数据 {i}/{len(test_data)}: ({lat}, {lon})")
            
            conn.commit()
            logger.info("🎉 测试数据插入完成！")
            
            # 验证数据
            result = conn.execute(text("SELECT COUNT(*) FROM fire_hotspots WHERE satellite IN ('TEST_TERRA', 'TEST_AQUA')"))
            count = result.fetchone()[0]
            logger.info(f"验证：共插入 {count} 条测试数据")
            
            # 显示数据统计
            result = conn.execute(text("""
                SELECT 
                    confidence,
                    COUNT(*) as count,
                    AVG(frp) as avg_frp,
                    MAX(frp) as max_frp
                FROM fire_hotspots 
                WHERE satellite IN ('TEST_TERRA', 'TEST_AQUA')
                GROUP BY confidence
                ORDER BY confidence
            """))
            
            logger.info("数据统计:")
            for row in result:
                logger.info(f"  {row[0]}: {row[1]} 个火点, 平均FRP: {row[2]:.1f}, 最大FRP: {row[3]:.1f}")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ 插入测试数据失败: {e}")
        return False


def main():
    """主函数"""
    try:
        logger.info("🔥 开始插入测试数据...")
        
        if insert_test_data():
            logger.info("🎉 测试数据插入成功！")
            return 0
        else:
            logger.error("💥 测试数据插入失败")
            return 1
            
    except Exception as e:
        logger.error(f"💥 插入过程异常: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
