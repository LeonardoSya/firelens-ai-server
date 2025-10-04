-- Firelens AI Server 数据库初始化脚本
-- 创建必要的表和索引
-- 适配 Vercel PostgreSQL (Neon)

-- 注意：Vercel PostgreSQL 可能不支持 PostGIS 扩展
-- 如果需要地理空间功能，请考虑使用支持 PostGIS 的数据库
-- CREATE EXTENSION IF NOT EXISTS postgis;

-- 创建火点热点表
CREATE TABLE IF NOT EXISTS fire_hotspots (
    id SERIAL PRIMARY KEY,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    acq_date DATE NOT NULL,
    acq_time VARCHAR(4) NOT NULL,
    confidence VARCHAR(10) NOT NULL CHECK (confidence IN ('low', 'nominal', 'high')),
    frp DECIMAL(10, 2) NOT NULL,
    daynight VARCHAR(1) NOT NULL CHECK (daynight IN ('D', 'N')),
    satellite VARCHAR(50),
    version VARCHAR(10),
    bright_t31 DECIMAL(8, 2),
    bright_t21 DECIMAL(8, 2),
    scan DECIMAL(8, 2),
    track DECIMAL(8, 2),
    cluster_id INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建火点聚类表
CREATE TABLE IF NOT EXISTS fire_clusters (
    id SERIAL PRIMARY KEY,
    cluster_id INTEGER UNIQUE NOT NULL,
    center_latitude DECIMAL(10, 8) NOT NULL,
    center_longitude DECIMAL(11, 8) NOT NULL,
    total_frp DECIMAL(12, 2) NOT NULL,
    hotspot_count INTEGER NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE,
    end_time TIMESTAMP WITH TIME ZONE,
    duration_hours DECIMAL(8, 2),
    max_confidence VARCHAR(10) NOT NULL,
    avg_confidence VARCHAR(10) NOT NULL,
    area_km2 DECIMAL(10, 2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建查询历史表
CREATE TABLE IF NOT EXISTS query_history (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(100),
    session_id VARCHAR(100),
    query_text TEXT NOT NULL,
    structured_query JSONB,
    response_data JSONB,
    processing_time_seconds DECIMAL(8, 3),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_lat_lon ON fire_hotspots(latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_date ON fire_hotspots(acq_date);
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_confidence ON fire_hotspots(confidence);
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_frp ON fire_hotspots(frp);
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_cluster_id ON fire_hotspots(cluster_id);
CREATE INDEX IF NOT EXISTS idx_fire_hotspots_created_at ON fire_hotspots(created_at);

CREATE INDEX IF NOT EXISTS idx_fire_clusters_cluster_id ON fire_clusters(cluster_id);
CREATE INDEX IF NOT EXISTS idx_fire_clusters_total_frp ON fire_clusters(total_frp);
CREATE INDEX IF NOT EXISTS idx_fire_clusters_created_at ON fire_clusters(created_at);

CREATE INDEX IF NOT EXISTS idx_query_history_user_id ON query_history(user_id);
CREATE INDEX IF NOT EXISTS idx_query_history_session_id ON query_history(session_id);
CREATE INDEX IF NOT EXISTS idx_query_history_created_at ON query_history(created_at);

-- 创建地理空间索引（如果 PostGIS 可用）
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') THEN
        -- 添加几何列
        ALTER TABLE fire_hotspots ADD COLUMN IF NOT EXISTS geom GEOMETRY(POINT, 4326);
        
        -- 更新几何列
        UPDATE fire_hotspots SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) WHERE geom IS NULL;
        
        -- 创建空间索引
        CREATE INDEX IF NOT EXISTS idx_fire_hotspots_geom ON fire_hotspots USING GIST(geom);
        
        -- 创建触发器自动更新几何列
        CREATE OR REPLACE FUNCTION update_fire_hotspot_geom()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.geom = ST_SetSRID(ST_MakePoint(NEW.longitude, NEW.latitude), 4326);
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        
        DROP TRIGGER IF EXISTS trigger_update_fire_hotspot_geom ON fire_hotspots;
        CREATE TRIGGER trigger_update_fire_hotspot_geom
            BEFORE INSERT OR UPDATE ON fire_hotspots
            FOR EACH ROW
            EXECUTE FUNCTION update_fire_hotspot_geom();
    END IF;
END $$;

-- 创建更新时间触发器
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 为火点表添加更新时间触发器
DROP TRIGGER IF EXISTS trigger_update_fire_hotspots_updated_at ON fire_hotspots;
CREATE TRIGGER trigger_update_fire_hotspots_updated_at
    BEFORE UPDATE ON fire_hotspots
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 为聚类表添加更新时间触发器
DROP TRIGGER IF EXISTS trigger_update_fire_clusters_updated_at ON fire_clusters;
CREATE TRIGGER trigger_update_fire_clusters_updated_at
    BEFORE UPDATE ON fire_clusters
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 插入示例数据（可选）
INSERT INTO fire_hotspots (latitude, longitude, acq_date, acq_time, confidence, frp, daynight, satellite, version)
VALUES 
    (-23.5505, -46.6333, '2024-01-01', '1200', 'high', 150.5, 'D', 'Terra', '6.1'),
    (-23.5515, -46.6343, '2024-01-01', '1205', 'high', 200.3, 'D', 'Terra', '6.1'),
    (-23.5525, -46.6353, '2024-01-01', '1210', 'nominal', 75.2, 'D', 'Terra', '6.1'),
    (40.7128, -74.0060, '2024-01-01', '1300', 'low', 45.8, 'D', 'Aqua', '6.1'),
    (40.7138, -74.0070, '2024-01-01', '1305', 'nominal', 90.1, 'D', 'Aqua', '6.1')
ON CONFLICT DO NOTHING;

-- 创建视图：火点统计
CREATE OR REPLACE VIEW fire_hotspots_stats AS
SELECT 
    COUNT(*) as total_hotspots,
    COUNT(DISTINCT cluster_id) as total_clusters,
    AVG(frp) as avg_frp,
    MAX(frp) as max_frp,
    MIN(frp) as min_frp,
    COUNT(CASE WHEN confidence = 'high' THEN 1 END) as high_confidence_count,
    COUNT(CASE WHEN confidence = 'nominal' THEN 1 END) as nominal_confidence_count,
    COUNT(CASE WHEN confidence = 'low' THEN 1 END) as low_confidence_count,
    MIN(created_at) as earliest_hotspot,
    MAX(created_at) as latest_hotspot
FROM fire_hotspots;

-- 创建视图：聚类统计
CREATE OR REPLACE VIEW fire_clusters_stats AS
SELECT 
    COUNT(*) as total_clusters,
    AVG(hotspot_count) as avg_hotspot_count,
    MAX(hotspot_count) as max_hotspot_count,
    MIN(hotspot_count) as min_hotspot_count,
    AVG(total_frp) as avg_total_frp,
    MAX(total_frp) as max_total_frp,
    MIN(total_frp) as min_total_frp,
    AVG(area_km2) as avg_area_km2,
    MAX(area_km2) as max_area_km2,
    MIN(area_km2) as min_area_km2
FROM fire_clusters;

-- 创建函数：获取指定时间范围内的火点
CREATE OR REPLACE FUNCTION get_fire_hotspots_by_time_range(
    start_date DATE,
    end_date DATE
)
RETURNS TABLE (
    id INTEGER,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    acq_date DATE,
    acq_time VARCHAR(4),
    confidence VARCHAR(10),
    frp DECIMAL(10, 2),
    daynight VARCHAR(1),
    cluster_id INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        fh.id,
        fh.latitude,
        fh.longitude,
        fh.acq_date,
        fh.acq_time,
        fh.confidence,
        fh.frp,
        fh.daynight,
        fh.cluster_id
    FROM fire_hotspots fh
    WHERE fh.acq_date BETWEEN start_date AND end_date
    ORDER BY fh.acq_date DESC, fh.frp DESC;
END;
$$ LANGUAGE plpgsql;

-- 创建函数：获取指定地理边界内的火点
CREATE OR REPLACE FUNCTION get_fire_hotspots_by_bbox(
    min_lon DECIMAL(11, 8),
    min_lat DECIMAL(10, 8),
    max_lon DECIMAL(11, 8),
    max_lat DECIMAL(10, 8)
)
RETURNS TABLE (
    id INTEGER,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    acq_date DATE,
    acq_time VARCHAR(4),
    confidence VARCHAR(10),
    frp DECIMAL(10, 2),
    daynight VARCHAR(1),
    cluster_id INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        fh.id,
        fh.latitude,
        fh.longitude,
        fh.acq_date,
        fh.acq_time,
        fh.confidence,
        fh.frp,
        fh.daynight,
        fh.cluster_id
    FROM fire_hotspots fh
    WHERE fh.longitude BETWEEN min_lon AND max_lon
    AND fh.latitude BETWEEN min_lat AND max_lat
    ORDER BY fh.frp DESC;
END;
$$ LANGUAGE plpgsql;

