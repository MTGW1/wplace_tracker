# 目录结构说明

## 项目结构

```
d:\programs\wplace_tracker\                    # 项目根目录
└── wplace_tracker\                           # 项目目录
    └── wplace_tracker\                       # Python包目录（你在这里！）
        ├── cli\                              # 命令行接口
        │   └── main.py                       # 主入口文件
        ├── config\                           # 配置模块
        ├── core\                             # 核心功能模块
        ├── utils\                            # 工具模块
        ├── images\                           # 图像输出目录
        ├── state\                            # 状态保存目录
        ├── scripts\                          # 辅助脚本
        ├── start.bat                         # Windows启动脚本
        ├── run.sh                            # Linux/macOS启动脚本
        ├── launch.ps1                        # PowerShell启动脚本
        ├── config_generator.py               # 配置文件生成工具
        ├── example_config.json               # 示例配置文件
        ├── requirements.txt                  # Python依赖
        ├── README.md                         # 主文档
        ├── QUICKSTART.md                     # 快速开始指南
        ├── INSTALL.md                        # 安装指南
        ├── USAGE_SUMMARY.md                  # 使用摘要
        ├── show_scripts.bat                  # 脚本展示
        └── DIRECTORY_STRUCTURE.md            # 本文档
```

## 重要说明

### 1. 当前位置
你现在在 **Python包目录** 中：
```
d:\programs\wplace_tracker\wplace_tracker\wplace_tracker\
```

### 2. 如何运行

#### 在包目录中（推荐）：
```bash
# 使用启动脚本
start.bat                    # Windows
./run.sh                     # Linux/macOS

# 直接运行Python
python cli/main.py --help
```

#### 从项目根目录：
```bash
# 进入项目根目录
cd d:\programs\wplace_tracker

# 使用模块方式运行
python -m wplace_tracker.cli.main --help
```

### 3. 配置文件位置

配置文件应该放在包目录中：
- `wplace_chunk_track_config.json` - 主配置文件
- `example_config.json` - 示例配置文件
- 使用 `config_generator.py` 生成新的配置文件

### 4. 输出文件位置

程序运行后会产生以下文件：

- `images/` - 抓取的图像（自动创建）
- `state/` - 进度状态（自动创建）
- `.venv/` - Python虚拟环境（启动脚本自动创建）
- `log.txt` - 运行日志（在脚本所在目录）

### 5. 常见问题

#### Q: 为什么有这么多层 `wplace_tracker` 目录？
A: 这是Python包的标准结构。最内层的 `wplace_tracker` 是Python包目录，包含所有源代码和资源。

#### Q: 我应该在哪里运行脚本？
A: 在包目录中运行（`d:\programs\wplace_tracker\wplace_tracker\wplace_tracker\`）。

#### Q: 如何知道我在正确的位置？
A: 运行 `dir` 或 `ls` 命令，你应该看到 `cli/`, `config/`, `core/` 等目录，以及 `start.bat`, `README.md` 等文件。

#### Q: 如果我想从其他地方运行怎么办？
A: 你可以：
1. 创建快捷方式到桌面
2. 添加目录到PATH环境变量
3. 使用绝对路径运行

## 快速验证

运行以下命令验证你在正确的位置：

```bash
# Windows
dir cli config core

# Linux/macOS
ls cli config core

# 应该显示目录存在
```

如果看到 `cli`, `config`, `core` 等目录，说明你在正确的位置。

## 下一步

现在你可以：
1. 阅读 `README.md` 了解项目详情
2. 查看 `QUICKSTART.md` 快速开始
3. 运行 `start.bat` 或 `./run.sh` 启动程序
4. 使用 `config_generator.py` 生成配置文件
