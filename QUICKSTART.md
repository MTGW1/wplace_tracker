# WPlace Tracker 快速使用指南

## 5分钟快速上手

### 第一步：进入项目目录
```bash
# 如果你在项目根目录
cd wplace_tracker/wplace_tracker/wplace_tracker

# 或直接进入包目录
```

### 第二步：首次运行（最简单方式）
```bash
# Windows：双击 start.bat 或运行：
start.bat

# Linux/macOS：
./run.sh
```

### 第三步：配置监控区域
编辑 `wplace_chunk_track_config.json`，添加要监控的区块：

```json
{
  "wait_minutes": 60,
  "rpm": 30,
  "regions": [
    {
      "name": "我的监控区域",
      "chunks": [
        [1713, 788],
        [1714, 788]
      ]
    }
  ]
}
```

### 第四步：开始监控
```bash
start.bat --config wplace_chunk_track_config.json
```

## 常用命令速查

### 基础命令
```bash
# 启动并安装所有依赖
start.bat

# 只运行一次（测试用）
start.bat --once

# 指定配置文件
start.bat --config my_config.json

# 限制请求速率
start.bat --rpm 20
```

### 高级用法
```bash
# 抓取5次后停止
start.bat --iterations 5

# 自定义输出目录
start.bat --output D:\my_images

# 组合使用
start.bat --config config.json --rpm 15 --output images --iterations 10
```

## 配置文件模板

### 简单模板（只监控几个区块）
```json
{
  "wait_minutes": 30,
  "rpm": 20,
  "regions": [
    {
      "name": "重要区块",
      "chunks": [
        [1000, 1000],
        [1001, 1000],
        [1000, 1001]
      ]
    }
  ]
}
```

### 矩形区域模板
```json
{
  "name": "大片区域",
  "rect": {
    "row": [1700, 1710],  // 从第1700行到1710行
    "col": [780, 790]     // 从第780列到790列
  }
}
```

## 常见场景

### 场景1：监控艺术项目
1. 找到项目的区块坐标
2. 添加到配置文件
3. 运行：`start.bat --rpm 10`

### 场景2：批量抓取研究
1. 定义矩形区域
2. 运行：`start.bat --iterations 100 --rpm 5`
3. 图像保存在 `images/` 目录

### 场景3：定时监控
1. 设置 `wait_minutes: 60`（每小时抓取一次）
2. 让程序在后台运行
3. 定期检查 `images/` 目录中的更新

## 故障排除

### 问题：start.bat 闪退
**解决**：以管理员身份运行CMD，然后执行：
```cmd
cd /d "D:\programs\wplace_tracker"
start.bat
```

### 问题：Python 未找到
**解决**：
1. 访问 https://www.python.org/downloads/
2. 下载 Python 3.10+
3. 安装时勾选 "Add Python to PATH"
4. 重启命令行

### 问题：依赖安装失败
**解决**：手动安装：
```cmd
pip install requests pillow aiohttp
```

### 问题：请求被限制
**解决**：降低请求速率：
```bash
start.bat --rpm 5
```

## 输出说明

程序运行后会产生以下文件：

```
wplace_tracker/
├── images/           # 抓取的图像
├── .venv/           # Python虚拟环境
├── log.txt          # 运行日志
├── state/           # 进度状态
└── regions_progress.bin  # 进度跟踪
```

## 下一步

- 查看完整文档：`README.md`
- 探索高级功能：颜色分析、贡献者分析
- 自定义配置文件满足特定需求

## 获取帮助

如有问题，请：
1. 查看 `log.txt` 中的错误信息
2. 检查Python版本（需要3.10+）
3. 确保网络连接正常
4. 降低请求速率（`--rpm 5`）

---

**提示**：首次运行时，程序会自动创建虚拟环境和安装依赖，可能需要几分钟时间。
