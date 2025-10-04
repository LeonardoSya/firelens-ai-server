# Firelens AI Server - 快速启动指南

## 🚀 5分钟快速启动

### 1. 环境准备
```bash
# 确保 Python 3.9.6+ 已安装
python3 --version

# 进入项目目录
cd firelens-ai-server
```

### 2. 虚拟环境设置
```bash
# 创建虚拟环境（如果还没有）
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows
```

### 3. 安装依赖
```bash
# 安装所有依赖
pip install -r requirements.txt
```

### 4. 配置环境变量
```bash
# 复制环境配置模板
cp env.example .env

# 编辑配置文件（可选，有默认值）
nano .env
```

### 5. 启动服务
```bash
# 方式1：使用启动脚本
./start.sh

# 方式2：直接使用 uvicorn
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. 验证服务
```bash
# 运行测试脚本
python test_server.py

# 访问 API 文档
open http://localhost:8000/api/v1/docs
```

## 🔧 配置说明

### 必需配置
- `DATABASE_URL`: PostgreSQL 数据库连接（默认：postgresql://user:password@localhost:5432/firelens）

### 可选配置
- `OPENAI_API_KEY`: OpenAI API 密钥（用于自然语言查询）
- `GOOGLE_API_KEY`: Google AI API 密钥（用于自然语言查询）
- `REDIS_URL`: Redis 连接（用于缓存）

## 📊 测试 API

### 健康检查
```bash
curl http://localhost:8000/api/v1/health/
```

### 聚类分析
```bash
curl -X POST "http://localhost:8000/api/v1/clustering/cluster-fires" \
  -H "Content-Type: application/json" \
  -d '{
    "time_window_hours": 48,
    "eps_meters": 10000,
    "min_samples": 5
  }'
```

### 自然语言查询
```bash
curl -X POST "http://localhost:8000/api/v1/nlp/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "显示过去7天最强大的10个火点"
  }'
```

## 🐳 Docker 部署

### 使用 Docker Compose（推荐）
```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f firelens-ai
```

### 单独构建镜像
```bash
# 构建镜像
docker build -t firelens-ai-server .

# 运行容器
docker run -p 8000:8000 firelens-ai-server
```

## 🔍 故障排除

### 常见问题

1. **模块导入错误**
   ```bash
   # 确保虚拟环境已激活
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **数据库连接失败**
   ```bash
   # 检查数据库是否运行
   # 更新 .env 文件中的 DATABASE_URL
   ```

3. **端口被占用**
   ```bash
   # 更改端口
   python -m uvicorn app.main:app --port 8001
   ```

4. **LLM API 调用失败**
   ```bash
   # 检查 API 密钥配置
   # 确保网络连接正常
   ```

## 📚 更多信息

- **完整文档**: [README.md](README.md)
- **项目总结**: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)
- **API 文档**: http://localhost:8000/api/v1/docs
- **ReDoc 文档**: http://localhost:8000/api/v1/redoc

## 🆘 获取帮助

如果遇到问题，请：
1. 查看日志输出
2. 运行测试脚本验证
3. 检查配置文件
4. 参考项目文档

---

