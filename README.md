# Firelens AI Server

🔥 全球火灾动态监测系统 AI 微服务

基于 FastAPI 构建的高性能 AI 微服务，提供火点聚类分析和自然语言查询功能。

## ✨ 功能特性

- **🔥 火点聚类分析**: 使用 DBSCAN 算法对火点进行空间聚类分析
- **🤖 自然语言查询**: 将自然语言转换为结构化数据库查询
- **📊 实时数据处理**: 处理全球火点热点数据
- **🚀 高性能 API**: 基于 FastAPI 的 RESTful API 接口
- **🐳 容器化部署**: 支持 Docker 和 Docker Compose 部署
- **📈 健康监控**: 完整的健康检查和监控功能

## 🛠 技术栈

- **Web 框架**: FastAPI 0.104.1
- **数据库**: PostgreSQL 15 + PostGIS
- **机器学习**: Scikit-learn 1.3.2
- **地理空间处理**: GeoPandas 0.14.0
- **自然语言处理**: Google Gemini
- **容器化**: Docker + Docker Compose

## 📁 项目结构

```
firelens-ai-server/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI 应用主入口
│   ├── api/
│   │   ├── __init__.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py          # API 路由汇总
│   │       └── endpoints/
│   │           ├── clustering.py  # 聚类功能 API
│   │           ├── nlp.py         # NLP 查询 API
│   │           └── health.py      # 健康检查 API
│   ├── core/
│   │   └── config.py           # 配置管理
│   ├── services/
│   │   ├── clustering_service.py # 聚类核心逻辑
│   │   └── llm_service.py        # LLM 调用逻辑
│   └── models/
│       └── fire_event.py       # 数据模型
├── requirements.txt            # Python 依赖
├── Dockerfile                  # Docker 镜像构建
├── docker-compose.yml          # Docker Compose 配置
├── init.sql                    # 数据库初始化脚本
├── start.sh                    # 启动脚本
└── README.md                   # 项目文档
```

## 🚀 快速开始

### 环境要求

- Python 3.9.6+
- PostgreSQL 15+
- Redis 7+ (可选)
- Docker & Docker Compose (可选)

### 本地开发

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd firelens-ai-server
   ```

2. **创建虚拟环境**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate     # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境变量**
   ```bash
   cp env.example .env
   # 编辑 .env 文件，配置数据库连接和 API 密钥
   ```

5. **启动服务**
   ```bash
   # 使用启动脚本
   ./start.sh
   
   # 或直接使用 uvicorn
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

6. **访问 API 文档**
   - Swagger UI: http://localhost:8000/api/v1/docs
   - ReDoc: http://localhost:8000/api/v1/redoc

### Docker 部署

1. **使用 Docker Compose**
   ```bash
   docker-compose up -d
   ```

2. **查看服务状态**
   ```bash
   docker-compose ps
   ```

3. **查看日志**
   ```bash
   docker-compose logs -f firelens-ai
   ```

## 📚 API 文档

### 聚类分析 API

#### 执行火点聚类
```http
POST /api/v1/clustering/cluster-fires
Content-Type: application/json

{
  "time_window_hours": 48,
  "eps_meters": 10000,
  "min_samples": 5,
  "force_recluster": false
}
```

#### 获取聚类结果
```http
GET /api/v1/clustering/clusters?limit=100&min_frp=0.0&min_hotspots=1
```

### 自然语言查询 API

#### 处理自然语言查询
```http
POST /api/v1/nlp/query
Content-Type: application/json

{
  "query": "显示巴西过去7天最强大的10个火点",
  "user_id": "user123",
  "session_id": "session456"
}
```

#### 获取查询示例
```http
GET /api/v1/nlp/query/examples
```

### 健康检查 API

#### 系统健康检查
```http
GET /api/v1/health/
```

#### 服务就绪检查
```http
GET /api/v1/health/ready
```

## ⚙️ 配置说明

### 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `APP_NAME` | 应用名称 | Firelens AI Server |
| `APP_VERSION` | 应用版本 | 1.0.0 |
| `DEBUG` | 调试模式 | false |
| `HOST` | 服务主机 | 0.0.0.0 |
| `PORT` | 服务端口 | 8000 |
| `DATABASE_URL` | 数据库连接URL | postgresql://user:password@localhost:5432/firelens |
| `GOOGLE_API_KEY` | Google AI API 密钥 | - |
| `CLUSTERING_EPS_METERS` | 聚类半径（米） | 10000.0 |
| `CLUSTERING_MIN_SAMPLES` | 最小样本数 | 5 |
| `CLUSTERING_TIME_WINDOW_HOURS` | 时间窗口（小时） | 48 |

### 聚类参数调优

- **eps_meters**: 聚类半径，影响聚类的紧密程度
  - 较小值：更紧密的聚类，可能产生更多小聚类
  - 较大值：更宽松的聚类，可能产生更少的大聚类
  - 建议范围：5000-50000 米

- **min_samples**: 最小样本数，影响噪声点的判断
  - 较小值：更容易形成聚类，但可能包含噪声
  - 较大值：更严格的聚类标准，但可能遗漏小聚类
  - 建议范围：3-10 个火点

## 🔧 开发指南

### 添加新的 API 端点

1. 在 `app/api/v1/endpoints/` 目录下创建新的端点文件
2. 在 `app/api/v1/api.py` 中注册路由
3. 添加相应的数据模型到 `app/models/`
4. 实现业务逻辑到 `app/services/`

### 添加新的服务

1. 在 `app/services/` 目录下创建服务文件
2. 实现服务类和相关方法
3. 在需要的地方导入和使用服务

### 数据库迁移

1. 修改 `init.sql` 文件
2. 重新运行数据库初始化
3. 更新相关的数据模型

## 🐛 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 `DATABASE_URL` 配置
   - 确认 PostgreSQL 服务正在运行
   - 验证数据库用户权限

2. **LLM API 调用失败**
   - 检查 API 密钥配置
   - 验证网络连接
   - 查看 API 使用限制

3. **聚类结果不理想**
   - 调整 `eps_meters` 参数
   - 修改 `min_samples` 参数
   - 检查数据质量

### 日志查看

```bash
# 查看应用日志
docker-compose logs -f firelens-ai

# 查看数据库日志
docker-compose logs -f postgres

# 查看 Redis 日志
docker-compose logs -f redis
```

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 📞 联系方式

- 项目维护者: [Your Name]
- 邮箱: [your.email@example.com]
- 项目链接: [https://github.com/yourusername/firelens-ai-server]

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代、快速的 Web 框架
- [PostGIS](https://postgis.net/) - 地理空间数据库扩展
- [Scikit-learn](https://scikit-learn.org/) - 机器学习库
- [OpenAI](https://openai.com/) - 自然语言处理 API

