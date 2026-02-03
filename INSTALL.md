# WPlace Tracker 安装指南

## 系统要求

- **操作系统**: Windows 10/11, macOS 10.15+, Linux (Ubuntu 20.04+)
- **Python**: 3.10 或更高版本
- **内存**: 至少 2GB RAM
- **磁盘空间**: 至少 500MB 可用空间

## 安装方法

### 方法一：一键安装（推荐）

#### Windows 用户
1. 下载项目文件
2. 双击 `start.bat`
3. 按照提示操作

#### Linux/macOS 用户
```bash
# 给脚本执行权限
chmod +x run.sh

# 运行安装脚本
./run.sh --once
```

### 方法二：手动安装

#### 1. 克隆或下载项目
```bash
git clone <项目地址>
cd wplace_tracker
```

#### 2. 创建虚拟环境
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/macOS
python3 -m venv .venv
source .venv/bin/activate
```

#### 3. 安装依赖
```bash
pip install --upgrade pip
pip install requests pillow aiohttp
```

#### 4. 测试安装
```bash
python -m wplace_tracker.cli.main --help
```

## 验证安装

运行以下命令验证安装是否成功：

```bash
# 显示帮助信息
python -m wplace_tracker.cli.main --help

# 测试运行（只抓取一次）
python -m wplace_tracker.cli.main --once
```

如果看到以下输出，说明安装成功：
```
WPlace区块监控工具

可选参数:
  --once         仅执行一次
  --iterations   执行次数
  --config       配置文件路径
  --output       输出目录
  --rpm          请求速率限制
```

## 升级指南

### 升级依赖
```bash
# Windows
start.bat --upgrade

# Linux/macOS
./run.sh --upgrade

# 手动升级
pip install --upgrade requests pillow aiohttp
```

### 更新项目
```bash
# 如果使用git
git pull origin main

# 然后重新安装依赖
pip install -r requirements.txt
```

## 故障排除

### 常见问题1：Python 版本过低
**症状**: `SyntaxError` 或导入错误
**解决**:
```bash
# 检查Python版本
python --version

# 需要Python 3.10+
# 下载地址: https://www.python.org/downloads/
```

### 常见问题2：虚拟环境激活失败
**症状**: `'venv' 不是内部或外部命令`
**解决**:
```bash
# 安装virtualenv
pip install virtualenv

# 使用virtualenv创建环境
virtualenv .venv
```

### 常见问题3：依赖安装失败
**症状**: `pip install` 失败
**解决**:
```bash
# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或逐个安装
pip install requests
pip install pillow
pip install aiohttp
```

### 常见问题4：权限不足
**症状**: `Permission denied`
**解决**:
```bash
# Linux/macOS: 使用sudo
sudo pip install ...

# 或使用用户安装
pip install --user ...
```

## 开发环境设置

### 安装开发依赖
```bash
pip install black flake8 pytest
```

### 代码格式化
```bash
black .
```

### 代码检查
```bash
flake8 .
```

## Docker 安装（高级）

### 使用 Docker Compose
```yaml
# docker-compose.yml
version: '3.8'
services:
  wplace-tracker:
    build: .
    volumes:
      - ./images:/app/images
      - ./config:/app/config
    command: python -m wplace_tracker.cli.main --config /app/config/config.json
```

### 构建 Docker 镜像
```bash
docker build -t wplace-tracker .
docker run -v $(pwd)/images:/app/images wplace-tracker
```

## 卸载

### 完全卸载
```bash
# 删除虚拟环境
rm -rf .venv

# 删除生成的文件
rm -rf images/ state/ log.txt regions_progress.bin

# 保留配置文件和代码
```

### 保留配置
```bash
# 只删除虚拟环境和缓存
rm -rf .venv __pycache__ */__pycache__
```

## 获取帮助

如果遇到问题：

1. 查看 `log.txt` 文件
2. 检查Python版本
3. 确保网络连接正常
4. 尝试降低请求速率（`--rpm 5`）

## 下一步

安装完成后，请查看：
- [快速开始指南](QUICKSTART.md)
- [完整使用文档](README.md)
- [示例配置文件](example_config.json)
