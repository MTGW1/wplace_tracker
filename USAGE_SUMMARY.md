# WPlace Tracker 使用摘要

## 最简使用流程

### 第一步：首次运行
```bash
# Windows
start.bat

# Linux/macOS
./run.sh
```

### 第二步：创建配置文件
```bash
# 运行配置生成工具
python config_generator.py

# 选择1（交互式生成）
# 按照提示添加监控区域
# 保存为 my_config.json
```

### 第三步：开始监控
```bash
# 测试运行
start.bat --config my_config.json --once

# 正式监控
start.bat --config my_config.json
```

## 常用命令速查表

### 启动命令
| 命令 | 说明 | 适用平台 |
|------|------|----------|
| `start.bat` | 一键启动（自动安装依赖） | Windows |
| `./run.sh` | 一键启动 | Linux/macOS |
| `pwsh ./launch.ps1` | 高级启动（更多参数） | Windows PowerShell |

### 运行参数
| 参数 | 示例 | 说明 |
|------|------|------|
| `--once` | `start.bat --once` | 只执行一次抓取 |
| `--config` | `start.bat --config my_config.json` | 指定配置文件 |
| `--rpm` | `start.bat --rpm 10` | 限制请求速率（每分钟） |
| `--iterations` | `start.bat --iterations 5` | 执行次数 |
| `--output` | `start.bat --output my_images` | 指定输出目录 |

### 配置生成
```bash
# 交互式生成配置文件
python config_generator.py

# 选择1：交互式生成
# 选择2：快速测试配置
# 选择3：查看示例
```

## 配置文件示例

### 简单配置
```json
{
  "wait_minutes": 60,
  "rpm": 30,
  "regions": [
    {
      "name": "我的区域",
      "chunks": [
        [1000, 1000],
        [1001, 1000]
      ]
    }
  ]
}
```

### 矩形区域
```json
{
  "name": "大片区域",
  "rect": {
    "row": [1700, 1710],
    "col": [780, 790]
  }
}
```

## 故障排除速查

### 问题：启动失败
```bash
# 检查Python
python --version  # 需要3.10+

# 手动安装依赖
pip install requests pillow aiohttp
```

### 问题：请求被限制
```bash
# 降低请求速率
start.bat --rpm 5

# 修改配置文件中的rpm值
```

### 问题：找不到模块
```bash
# 重新安装依赖
pip install -r requirements.txt

# 或使用启动脚本重新安装
start.bat
```

## 输出文件说明

- `images/` - 抓取的图像（按项目分类）
- `log.txt` - 运行日志（查看错误信息）
- `state/` - 进度状态（自动保存）
- `.venv/` - Python虚拟环境（不要删除）

## 最佳实践

1. **首次使用**：先用 `--once` 测试
2. **大量区块**：设置较低的 `rpm` 值（5-10）
3. **长期监控**：设置合理的 `wait_minutes`（30-60）
4. **备份配置**：定期备份配置文件
5. **查看日志**：遇到问题时查看 `log.txt`

## 获取帮助

1. 查看详细文档：`README.md`
2. 快速开始：`QUICKSTART.md`
3. 安装问题：`INSTALL.md`
4. 查看示例：`example_config.json`

## 紧急停止

按 `Ctrl+C` 可以安全停止程序，进度会自动保存。

---

**提示**：程序首次运行会自动创建虚拟环境和安装依赖，请确保网络连接正常。
