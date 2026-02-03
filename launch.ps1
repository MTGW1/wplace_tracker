[CmdletBinding()]
param(
	[switch]$Upgrade,          # 升级已有依赖（pip install --upgrade）
	[switch]$ForceReinstall,   # 强制重新安装依赖（--force-reinstall）
	[string]$PythonPath,       # 指定 python 可执行路径（默认自动探测）
	[string]$ConfigPath,       # 传递给 --config
	[string]$OutputDir = 'images', # 传递给 --output
	[int]$RPM,                 # 请求速率 --rpm
	[int]$Iterations,          # 迭代次数 --iterations
	[switch]$Once              # 只执行一次 --once
)

<#
	WPlace Tracker 启动脚本
	功能:
	  1. 自动创建/复用本地 venv (.venv)
	  2. 若 requirements.txt 缺失或为空则生成基础依赖
	  3. 安装 / 升级 / 强制重装 依赖
	  4. 运行入口：python -m wplace_tracker.cli.main

	使用示例:
	  # 常规启动（自动创建虚拟环境并安装依赖）
	  pwsh ./launch.ps1
	  # 只执行一次抓取
	  pwsh ./launch.ps1 -Once
	  # 指定配置文件与输出目录
	  pwsh ./launch.ps1 -ConfigPath 'wplace_chunk_track_config.json' -OutputDir 'images'
	  # 限速与迭代
	  pwsh ./launch.ps1 -RPM 20 -Iterations 3
	  # 升级依赖
	  pwsh ./launch.ps1 -Upgrade
	  # 强制重装依赖
	  pwsh ./launch.ps1 -ForceReinstall

	常见问题:
	  - 若出现激活脚本被阻止: 以管理员运行 PowerShell 执行: Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
	  - 若 python 未安装: 请从 https://www.python.org/downloads/ 安装 3.10+ 版本并勾选 "Add to PATH".
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Log {
	param([string]$Message, [string]$Level = 'INFO')
	$timestamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
	$line = "[$timestamp][$Level] $Message"
	Write-Host $line
	Add-Content -Path (Join-Path $Script:LogDir 'log.txt') -Value $line
}

function Ensure-Venv {
	if (-not (Test-Path $VenvDir)) {
		Write-Log "创建虚拟环境: $VenvDir" 'STEP'
		& $PythonExe -m venv $VenvDir
	} else {
		Write-Log "虚拟环境已存在，复用: $VenvDir" 'STEP'
	}
	$script:VenvPython = Join-Path $VenvDir 'Scripts' 'python.exe'
	if (-not (Test-Path $script:VenvPython)) { throw "未找到虚拟环境 python: $script:VenvPython" }
}

function Ensure-Pip {
	Write-Log '检查 pip 可用性' 'STEP'
	try { & $script:VenvPython -m pip --version | Out-Null } catch { & $script:VenvPython -m ensurepip --upgrade }
	& $script:VenvPython -m pip install --upgrade pip setuptools wheel | Out-Null
}

function Ensure-RequirementsFile {
	if (-not (Test-Path $ReqFile) -or (Get-Item $ReqFile).Length -eq 0) {
		Write-Log '生成默认 requirements.txt (requests, pillow)' 'STEP'
		"requests`npillow" | Set-Content -Path $ReqFile -Encoding UTF8
	}
}

function Install-Dependencies {
	$baseArgs = @('install')
	if ($Upgrade) { $baseArgs += '--upgrade' }
	if ($ForceReinstall) { $baseArgs += '--force-reinstall' }
	$baseArgs += @('-r', $ReqFile)
	Write-Log "安装依赖: pip $($baseArgs -join ' ')" 'STEP'
	& $script:VenvPython -m pip @baseArgs
}

function Build-AppArgs {
	$global:AppArgs = @()
	if ($Once) { $global:AppArgs += '--once' }
	if ($Iterations) { $global:AppArgs += @('--iterations', $Iterations) }
	if ($ConfigPath) { $global:AppArgs += @('--config', $ConfigPath) }
	if ($OutputDir) { $global:AppArgs += @('--output', $OutputDir) }
	if ($RPM) { $global:AppArgs += @('--rpm', $RPM) }
}

function Run-App {
	$entry = Join-Path $ScriptRoot 'cli' 'main.py'
	Write-Log "执行: $script:VenvPython $entry $($global:AppArgs -join ' ')" 'RUN'
	& $script:VenvPython $entry @global:AppArgs
	$exitCode = $LASTEXITCODE
	Write-Log "程序退出，代码: $exitCode" 'EXIT'
	exit $exitCode
}

# ---- 主流程 ----
$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptRoot

$LogDir = $ScriptRoot
$ReqFile = Join-Path $ScriptRoot 'requirements.txt'
$VenvDir = Join-Path $ScriptRoot 'venv'

if ($PythonPath) {
	if (-not (Test-Path $PythonPath)) { throw "指定的 PythonPath 不存在: $PythonPath" }
	$PythonExe = (Resolve-Path $PythonPath).Path
} else {
	$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
	if (-not $pythonCmd) { throw '未找到 python，请安装后再试。' }
	$PythonExe = $pythonCmd.Source
}

Write-Log "使用 Python: $PythonExe" 'INFO'

Ensure-Venv
Ensure-Pip
Ensure-RequirementsFile
Install-Dependencies
Build-AppArgs
Run-App

