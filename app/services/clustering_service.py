"""
火点聚类服务
使用 DBSCAN 算法对火点进行空间聚类分析
"""
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import geopandas as gpd
import numpy as np
from sklearn.cluster import DBSCAN
from shapely.geometry import Point
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings, get_database_url, get_clustering_config
from app.models.fire_event import (
    FireHotspot, FireCluster, ClusteringRequest, ClusteringResponse,
    ConfidenceLevel, DayNight
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ClusteringService:
    """火点聚类服务类"""
    
    def __init__(self):
        """初始化聚类服务"""
        self.engine = None
        self.Session = None
        self._setup_database()
    
    def _setup_database(self):
        """设置数据库连接"""
        try:
            database_url = get_database_url()
            self.engine = create_engine(
                database_url,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                echo=settings.debug
            )
            self.Session = sessionmaker(bind=self.engine)
            logger.info("数据库连接设置成功")
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    def get_fire_hotspots(self, time_window_hours: int = 48) -> gpd.GeoDataFrame:
        """
        从数据库获取指定时间窗口内的火点数据
        
        Args:
            time_window_hours: 时间窗口（小时）
            
        Returns:
            GeoDataFrame: 包含火点数据的GeoDataFrame
        """
        try:
            # 计算时间范围
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=time_window_hours)
            
            # 构建SQL查询
            query = text("""
                SELECT 
                    id,
                    latitude,
                    longitude,
                    acq_date,
                    acq_time,
                    confidence,
                    frp,
                    daynight,
                    satellite,
                    version,
                    bright_t31,
                    bright_t21,
                    scan,
                    track,
                    created_at,
                    updated_at
                FROM fire_hotspots 
                WHERE created_at >= :start_time 
                AND created_at <= :end_time
                ORDER BY created_at DESC
            """)
            
            # 执行查询
            with self.engine.connect() as conn:
                result = conn.execute(query, {
                    'start_time': start_time,
                    'end_time': end_time
                })
                data = result.fetchall()
            
            if not data:
                logger.warning(f"未找到 {time_window_hours} 小时内的火点数据")
                return gpd.GeoDataFrame()
            
            # 转换为DataFrame
            df = pd.DataFrame(data)
            
            # 创建几何对象
            geometry = [Point(lon, lat) for lon, lat in zip(df['longitude'], df['latitude'])]
            
            # 创建GeoDataFrame
            gdf = gpd.GeoDataFrame(df, geometry=geometry, crs='EPSG:4326')
            
            logger.info(f"成功获取 {len(gdf)} 个火点数据")
            return gdf
            
        except Exception as e:
            logger.error(f"获取火点数据失败: {e}")
            raise
    
    def perform_clustering(
        self, 
        gdf: gpd.GeoDataFrame, 
        eps_meters: float = 10000, 
        min_samples: int = 5
    ) -> gpd.GeoDataFrame:
        """
        执行DBSCAN聚类算法
        
        Args:
            gdf: 包含火点数据的GeoDataFrame
            eps_meters: 聚类半径（米）
            min_samples: 最小样本数
            
        Returns:
            GeoDataFrame: 包含聚类标签的GeoDataFrame
        """
        try:
            if gdf.empty:
                logger.warning("输入数据为空，无法进行聚类")
                return gdf
            
            # 转换为墨卡托投影（米制单位）
            gdf_proj = gdf.to_crs(epsg=3857)
            
            # 提取坐标
            coords = np.array(list(zip(gdf_proj.geometry.x, gdf_proj.geometry.y)))
            
            # 执行DBSCAN聚类
            db = DBSCAN(eps=eps_meters, min_samples=min_samples).fit(coords)
            
            # 添加聚类标签
            gdf['cluster_id'] = db.labels_
            
            # 统计聚类结果
            n_clusters = len(set(db.labels_)) - (1 if -1 in db.labels_ else 0)
            n_noise = list(db.labels_).count(-1)
            
            logger.info(f"聚类完成: {n_clusters} 个聚类, {n_noise} 个噪声点")
            
            return gdf
            
        except Exception as e:
            logger.error(f"聚类算法执行失败: {e}")
            raise
    
    def create_fire_clusters(self, gdf: gpd.GeoDataFrame) -> List[FireCluster]:
        """
        根据聚类结果创建火点聚类对象
        
        Args:
            gdf: 包含聚类标签的GeoDataFrame
            
        Returns:
            List[FireCluster]: 火点聚类对象列表
        """
        try:
            clusters = []
            
            # 获取所有聚类ID（排除噪声点）
            cluster_ids = gdf[gdf['cluster_id'] != -1]['cluster_id'].unique()
            
            for cluster_id in cluster_ids:
                # 获取属于该聚类的火点
                cluster_hotspots = gdf[gdf['cluster_id'] == cluster_id]
                
                if len(cluster_hotspots) == 0:
                    continue
                
                # 计算聚类中心
                center_lat = cluster_hotspots['latitude'].mean()
                center_lon = cluster_hotspots['longitude'].mean()
                
                # 计算总FRP
                total_frp = cluster_hotspots['frp'].sum()
                
                # 计算时间范围
                timestamps = []
                for _, row in cluster_hotspots.iterrows():
                    try:
                        dt = datetime.strptime(f"{row['acq_date']} {row['acq_time']}", "%Y-%m-%d %H%M")
                        timestamps.append(dt)
                    except:
                        continue
                
                start_time = min(timestamps) if timestamps else None
                end_time = max(timestamps) if timestamps else None
                duration_hours = (end_time - start_time).total_seconds() / 3600 if start_time and end_time else None
                
                # 计算置信度统计
                confidence_values = cluster_hotspots['confidence'].tolist()
                max_confidence = max(confidence_values) if confidence_values else ConfidenceLevel.LOW
                
                # 计算平均置信度
                confidence_scores = {
                    ConfidenceLevel.LOW: 1,
                    ConfidenceLevel.NOMINAL: 2,
                    ConfidenceLevel.HIGH: 3
                }
                avg_score = np.mean([confidence_scores.get(c, 1) for c in confidence_values])
                if avg_score >= 2.5:
                    avg_confidence = ConfidenceLevel.HIGH
                elif avg_score >= 1.5:
                    avg_confidence = ConfidenceLevel.NOMINAL
                else:
                    avg_confidence = ConfidenceLevel.LOW
                
                # 估算聚类区域面积（简单方法）
                area_km2 = self._estimate_cluster_area(cluster_hotspots)
                
                # 创建火点对象列表
                hotspots = []
                for _, row in cluster_hotspots.iterrows():
                    # 转换日期格式
                    acq_date = str(row['acq_date']) if row['acq_date'] else None
                    acq_time = str(row['acq_time']) if row['acq_time'] else None
                    
                    hotspot = FireHotspot(
                        id=row.get('id'),
                        latitude=row['latitude'],
                        longitude=row['longitude'],
                        acq_date=acq_date,
                        acq_time=acq_time,
                        confidence=row['confidence'],
                        frp=row['frp'],
                        daynight=row['daynight'],
                        satellite=row.get('satellite'),
                        version=row.get('version'),
                        bright_t31=row.get('bright_t31'),
                        bright_t21=row.get('bright_t21'),
                        scan=row.get('scan'),
                        track=row.get('track'),
                        created_at=row.get('created_at'),
                        updated_at=row.get('updated_at')
                    )
                    hotspots.append(hotspot)
                
                # 创建聚类对象
                cluster = FireCluster(
                    cluster_id=int(cluster_id),
                    fire_hotspots=hotspots,
                    center_latitude=float(center_lat),
                    center_longitude=float(center_lon),
                    total_frp=float(total_frp),
                    hotspot_count=len(hotspots),
                    start_time=start_time,
                    end_time=end_time,
                    duration_hours=duration_hours,
                    max_confidence=max_confidence,
                    avg_confidence=avg_confidence,
                    area_km2=area_km2
                )
                
                clusters.append(cluster)
            
            # 按总FRP降序排序
            clusters.sort(key=lambda x: x.total_frp, reverse=True)
            
            logger.info(f"创建了 {len(clusters)} 个火点聚类")
            return clusters
            
        except Exception as e:
            logger.error(f"创建火点聚类失败: {e}")
            raise
    
    def _estimate_cluster_area(self, cluster_hotspots: gpd.GeoDataFrame) -> float:
        """
        估算聚类区域面积
        
        Args:
            cluster_hotspots: 聚类中的火点数据
            
        Returns:
            float: 面积（平方公里）
        """
        try:
            if len(cluster_hotspots) < 2:
                return 0.0
            
            # 使用简单的边界框方法估算面积（适用于没有 PostGIS 的情况）
            lats = cluster_hotspots['latitude'].values
            lons = cluster_hotspots['longitude'].values
            
            # 计算边界框
            min_lat, max_lat = lats.min(), lats.max()
            min_lon, max_lon = lons.min(), lons.max()
            
            # 使用 Haversine 公式计算边界框的对角线距离
            from math import radians, cos, sin, asin, sqrt
            
            def haversine(lon1, lat1, lon2, lat2):
                """计算两点间距离（公里）"""
                lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
                dlon = lon2 - lon1
                dlat = lat2 - lat1
                a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
                c = 2 * asin(sqrt(a))
                r = 6371  # 地球半径（公里）
                return c * r
            
            # 计算边界框的宽度和高度
            width = haversine(min_lon, (min_lat + max_lat) / 2, max_lon, (min_lat + max_lat) / 2)
            height = haversine((min_lon + max_lon) / 2, min_lat, (min_lon + max_lon) / 2, max_lat)
            
            # 估算面积
            area_km2 = width * height
            
            return round(area_km2, 2)
            
        except Exception as e:
            logger.warning(f"估算聚类面积失败: {e}")
            return 0.0
    
    def save_clustering_results(self, clusters: List[FireCluster]) -> bool:
        """
        保存聚类结果到数据库
        
        Args:
            clusters: 火点聚类列表
            
        Returns:
            bool: 是否保存成功
        """
        try:
            with self.Session() as session:
                # 这里可以实现保存聚类结果到数据库的逻辑
                # 例如创建 fire_clusters 表并保存聚类信息
                # 以及更新 fire_hotspots 表的 cluster_id 字段
                
                # 示例SQL（需要根据实际数据库结构调整）
                for cluster in clusters:
                    # 更新火点的cluster_id
                    update_query = text("""
                        UPDATE fire_hotspots 
                        SET cluster_id = :cluster_id, updated_at = :updated_at
                        WHERE id = ANY(:hotspot_ids)
                    """)
                    
                    hotspot_ids = [h.id for h in cluster.fire_hotspots if h.id is not None]
                    if hotspot_ids:
                        session.execute(update_query, {
                            'cluster_id': cluster.cluster_id,
                            'updated_at': datetime.now(),
                            'hotspot_ids': hotspot_ids
                        })
                
                session.commit()
                logger.info(f"成功保存 {len(clusters)} 个聚类结果")
                return True
                
        except Exception as e:
            logger.error(f"保存聚类结果失败: {e}")
            return False
    
    async def perform_fire_clustering(self, request: ClusteringRequest) -> ClusteringResponse:
        """
        执行火点聚类的完整流程
        
        Args:
            request: 聚类请求
            
        Returns:
            ClusteringResponse: 聚类响应
        """
        start_time = time.time()
        
        try:
            # 获取配置
            config = get_clustering_config()
            eps_meters = request.eps_meters or config['eps_meters']
            min_samples = request.min_samples or config['min_samples']
            time_window_hours = request.time_window_hours or config['time_window_hours']
            
            # 获取火点数据
            logger.info(f"开始获取 {time_window_hours} 小时内的火点数据")
            gdf = self.get_fire_hotspots(time_window_hours)
            
            if gdf.empty:
                return ClusteringResponse(
                    success=True,
                    message="未找到火点数据",
                    clusters=[],
                    total_hotspots=0,
                    clustered_hotspots=0,
                    noise_hotspots=0,
                    processing_time_seconds=time.time() - start_time
                )
            
            # 执行聚类
            logger.info(f"开始执行聚类算法 (eps={eps_meters}m, min_samples={min_samples})")
            gdf_clustered = self.perform_clustering(gdf, eps_meters, min_samples)
            
            # 创建聚类对象
            clusters = self.create_fire_clusters(gdf_clustered)
            
            # 保存结果
            if clusters:
                self.save_clustering_results(clusters)
            
            # 统计结果
            total_hotspots = len(gdf)
            clustered_hotspots = len(gdf_clustered[gdf_clustered['cluster_id'] != -1])
            noise_hotspots = len(gdf_clustered[gdf_clustered['cluster_id'] == -1])
            
            processing_time = time.time() - start_time
            
            logger.info(f"聚类完成: {len(clusters)} 个聚类, 处理时间: {processing_time:.2f}秒")
            
            return ClusteringResponse(
                success=True,
                message=f"成功完成聚类分析，发现 {len(clusters)} 个火点聚类",
                clusters=clusters,
                total_hotspots=total_hotspots,
                clustered_hotspots=clustered_hotspots,
                noise_hotspots=noise_hotspots,
                processing_time_seconds=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"火点聚类失败: {e}")
            
            return ClusteringResponse(
                success=False,
                message=f"聚类分析失败: {str(e)}",
                clusters=[],
                total_hotspots=0,
                clustered_hotspots=0,
                noise_hotspots=0,
                processing_time_seconds=processing_time
            )


# 创建全局服务实例
clustering_service = ClusteringService()

