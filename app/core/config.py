"""
配置管理模块
处理环境变量和应用配置
"""

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""

    # 应用基础配置
    app_name: str = Field(default="Firelens AI Server", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")

    # 服务器配置
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")

    # 数据库配置 - Vercel PostgreSQL
    database_url: str = Field(
        default=(
            "postgresql://default:toH1xYSMfEW6@ep-green-tree-"
            "a43jhf6a-pooler.us-east-1.aws.neon.tech/verceldb?sslmode=require"
        ),
        env="DATABASE_URL",
    )
    database_url_unpooled: str = Field(
        default=(
            "postgresql://default:toH1xYSMfEW6@ep-green-tree-"
            "a43jhf6a.us-east-1.aws.neon.tech/verceldb?sslmode=require"
        ),
        env="DATABASE_URL_UNPOOLED",
    )
    database_pool_size: int = Field(default=5, env="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=10, env="DATABASE_MAX_OVERFLOW")

    # LLM 配置 - 仅支持阿里千问
    qwen_api_key: Optional[str] = Field(default=None, env="QWEN_API_KEY")
    qwen_model: str = Field(default="qwen-turbo", env="QWEN_MODEL")
    qwen_api_url: str = Field(
        default=(
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/"
            "text-generation/generation"
        ),
        env="QWEN_API_URL",
    )

    # 聚类算法配置
    clustering_eps_meters: float = Field(
        default=10000.0, env="CLUSTERING_EPS_METERS"
    )  # 10km
    clustering_min_samples: int = Field(default=5, env="CLUSTERING_MIN_SAMPLES")
    clustering_time_window_hours: int = Field(
        default=48, env="CLUSTERING_TIME_WINDOW_HOURS"
    )

    # API 配置
    api_v1_prefix: str = Field(default="/api/v1", env="API_V1_PREFIX")
    cors_origins: list = Field(default=["*"], env="CORS_ORIGINS")

    # 日志配置
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: Optional[str] = Field(default=None, env="LOG_FILE")

    # 安全配置
    secret_key: str = Field(
        default="your-secret-key-change-in-production", env="SECRET_KEY"
    )
    access_token_expire_minutes: int = Field(
        default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 全局配置实例
settings = Settings()


def get_database_url() -> str:
    """获取数据库连接URL（推荐使用池化连接）"""
    url = settings.database_url
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def get_database_url_unpooled() -> str:
    """获取无池化数据库连接URL（用于需要长连接的操作）"""
    url = settings.database_url_unpooled
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def get_qwen_config() -> dict:
    """获取阿里千问配置"""
    return {
        "api_key": settings.qwen_api_key,
        "model": settings.qwen_model,
        "api_url": settings.qwen_api_url,
    }


def get_clustering_config() -> dict:
    """获取聚类算法配置"""
    return {
        "eps_meters": settings.clustering_eps_meters,
        "min_samples": settings.clustering_min_samples,
        "time_window_hours": settings.clustering_time_window_hours,
    }
