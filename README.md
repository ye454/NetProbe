# NetProbe - 一体化桌面 TCP/HTTP 测试工具

## 项目简介

NetProbe 是一个基于 Python 和 PySide6（Qt）开发的桌面网络测试工具，提供 TCP Socket 和 HTTP 接口的测试功能，支持设备管理、命令库管理、历史记录等功能。

## 项目特点

- **单进程一体化架构**：不使用前后端分离，所有功能集成在一个桌面应用中
- **Python + PySide6**：基于 Qt 框架，跨平台支持
- **多设备管理**：支持设备级隔离，每个设备独立管理
- **TCP Socket 测试**：完整的 TCP 客户端测试功能
- **HTTP 接口测试**：支持多种 HTTP 方法和参数配置
- **TCP 服务端模拟**：内置 TCP 服务端，支持多客户端连接和消息群发
- **命令库管理**：支持文件夹组织、拖拽排序、置顶、字体大小调整等功能
- **历史记录**：SQLite 数据库存储测试历史
- **消息标记**：支持对接收消息进行颜色标记和分类

## 系统要求

- 操作系统：Windows、Linux、macOS
- Python：建议 3.8 及以上版本
- 显示：建议等宽字体（如 Consolas）以便查看十六进制

## 主要功能

### TCP Socket 测试

- TCP 客户端连接测试
- 支持文本和十六进制数据发送
- 实时接收数据显示（文本/十六进制/混合模式）
- 接收消息右键菜单：展开、复制、标记、删除
- 自动连接功能：点击设备自动连接
- 命令库集成：右侧命令库支持快速发送常用命令

#### 输入与显示说明

- 文本模式：按 UTF-8 编码发送/显示，无法解码的字节将以替换符显示
- 十六进制模式：支持“AA BB 01”或“AABB01”格式，自动忽略空白字符，不支持“0x”前缀
- 混合显示：同时展示文本与十六进制视图，便于排查编码问题

### HTTP 接口测试

- 支持 GET、POST、PUT、DELETE 等 HTTP 方法
- 请求头自定义
- 请求体编辑（支持 JSON、表单等）
- 响应显示和历史记录

#### 环境变量

- 支持创建多套环境（如开发/测试/生产）
- 在文本中可使用 {{key}} 引用环境变量，发送前自动替换
- 建议在环境变量中配置 base_url、token 等通用参数

### TCP 服务端模拟

- 启动/停止 TCP 服务端
- 多客户端连接管理
- 消息群发功能
- 客户端连接日志
- 支持多种编码方式（UTF-8、GBK、ASCII、十六进制）

### 命令库功能

- **文件夹管理**：支持创建文件夹组织命令
- **拖拽排序**：支持拖拽调整命令顺序和层级
- **置顶功能**：重要命令可置顶显示
- **字体大小调整**：可自定义字体大小（6-24 pt）
- **快速发送**：双击命令或右键发送
- **命令编辑**：支持编辑命令名称和内容
- **从接收消息添加**：右键接收消息可快速添加到命令库

## 环境设置

### 创建虚拟环境

```bash
# Windows
python -m venv venv

# Linux/Mac
python3 -m venv venv
```

### 激活虚拟环境

```bash
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Windows (CMD)
venv\Scripts\activate.bat

# Linux/Mac
source venv/bin/activate
```

### 安装依赖

```bash
pip install -r requirements.txt
```

依赖包：
- PySide6 >= 6.6.0
- requests >= 2.31.0

### 退出虚拟环境

```bash
deactivate
```

## 运行

```bash
python main.py
```

## 打包发布

### 方式一：使用 spec 文件

已提供 PyInstaller 配置文件 `main.spec`，可直接生成可执行程序：

```bash
pip install pyinstaller
pyinstaller -y --clean main.spec
# 输出目录：dist/main
```

### 方式二：单文件打包（推荐）

使用以下命令打包为单个可执行文件：

```bash
# 最终打包命令
pyinstaller --clean --onefile --windowed --name NetProbe --collect-binaries python main.py
```

完整执行流程：

```bash
# 1. 激活虚拟环境
venv\Scripts\activate

# 2. 清理旧的打包文件（可选）
rmdir /s /q build dist
del NetProbe.spec

# 3. 执行打包
pyinstaller --clean --onefile --windowed --name NetProbe --collect-binaries python main.py

# 输出文件：dist/NetProbe.exe
```

参数说明：
- `--clean`：清理临时文件后重新打包
- `--onefile`：打包为单个 exe 文件
- `--windowed`：不显示控制台窗口（GUI 模式）
- `--name NetProbe`：指定输出文件名
- `--collect-binaries python`：收集 Python 运行时依赖

### 注意事项

- 首次启动仍会在工作目录下创建 `data/netprobe.db`
- 打包时无需将 `data` 目录加入资源，应用会自动创建
- 单文件打包启动速度略慢（需解压临时文件），但便于分发

### 独立 TCP 服务端

如果需要单独运行 TCP 服务端工具：

```bash
python server/run_server.py
```

## 项目结构

```
NetProbe/
├── main.py                    # 应用入口
├── requirements.txt           # 依赖包列表
├── core/                      # 核心模块
│   ├── __init__.py
│   ├── database.py           # 数据库管理（SQLite）
│   ├── device_manager.py      # 设备管理
│   ├── tcp_connection.py      # TCP 连接管理
│   ├── tcp_tester.py         # TCP 测试逻辑
│   ├── http_tester.py        # HTTP 测试逻辑
│   ├── http_api_manager.py   # HTTP API 管理
│   ├── command_lib.py        # 命令库（旧版）
│   └── environment_manager.py # 环境管理
├── ui/                        # UI 模块
│   ├── __init__.py
│   ├── main_window.py        # 主窗口
│   ├── tcp_window.py         # TCP Socket 测试窗口
│   ├── http_window.py        # HTTP 测试窗口
│   ├── tcp_server_window.py  # TCP 服务端窗口
│   └── command_notebook.py   # 命令库组件
├── server/                    # TCP 服务端模块
│   ├── __init__.py
│   ├── server_core.py        # 服务端核心逻辑
│   ├── server_window.py      # 服务端 UI（独立工具）
│   ├── server_main.py        # 服务端入口
│   └── run_server.py        # 服务端启动脚本
└── data/                      # 数据目录
    ├── netprobe.db           # SQLite 数据库
    └── commands_*.json       # 命令库数据（按设备ID）
```

## 使用说明

### 设备管理

1. 在 TCP Socket 标签页左侧设备列表中，点击"添加设备"按钮
2. 输入设备名称、主机地址和端口
3. 点击设备列表中的设备项即可自动连接

### TCP 测试

1. 选择或添加 TCP 设备
2. 在输入框中输入要发送的数据（支持文本和十六进制）
3. 点击"发送"按钮或使用命令库快速发送
4. 接收的消息会显示在列表中，支持右键操作

### 命令库使用

1. **添加命令**：点击"新建命令"按钮，输入名称和内容
2. **创建文件夹**：点击"新建文件夹"按钮组织命令
3. **拖拽排序**：直接拖拽命令调整顺序和层级
4. **置顶命令**：右键命令选择"置顶"
5. **快速发送**：双击命令或右键选择"发送"
6. **从接收消息添加**：在接收列表中右键消息，选择"添加到命令库"
7. **调整字体**：使用标题栏右侧的字体大小控件

### HTTP 测试

1. 切换到"HTTP接口"标签页
2. 选择 HTTP 方法（GET、POST 等）
3. 输入 URL 和请求参数
4. 配置请求头和请求体
5. 点击"发送"查看响应

### TCP 服务端

1. 切换到"TCP服务端"标签页
2. 输入监听端口
3. 点击"启动服务"
4. 查看连接的客户端列表
5. 在发送区域输入消息，点击"发送"进行群发

## 数据存储

- **设备信息**：存储在 SQLite 数据库 `data/netprobe.db`
- **测试历史**：存储在 SQLite 数据库 `data/netprobe.db`
- **命令库**：每个设备的命令库存储在 `data/commands_{device_id}.json`
- **字体设置**：保存在命令库 JSON 文件中

### 备份与迁移

- 备份：直接拷贝 `data/` 目录（包含数据库与命令库）
- 迁移：将 `data/` 目录放置到新环境相同位置即可
- 字体大小、标记接收等设置同样存储在数据库中

## 注意事项

- 首次运行会自动创建 `data` 目录和数据库文件
- 命令库数据按设备 ID 隔离，不同设备的命令库互不影响
- TCP 服务端支持多客户端同时连接
- 接收消息支持标记功能，可在设置菜单中自定义标记颜色

## 常见问题

- 十六进制发送报错：确保为偶数字符且不含“0x”，空格可有可无
- 连接失败：检查目标主机/端口、防火墙与网络连通性
- 文本显示乱码：确认对端编码为 UTF-8，或改用十六进制显示排查
- HTTP 请求失败：确认 base_url 与环境变量配置正确，必要时查看控制台日志
- 无法查看调试信息：从命令行运行 `python main.py` 可查看调试日志

## 开发说明

- 使用 PySide6 作为 UI 框架
- 使用 SQLite 作为数据存储
- 使用 Python 标准库 `socket` 进行 TCP 通信
- 使用 `requests` 库进行 HTTP 请求
- 支持多线程处理网络操作，确保 UI 响应
- 运行时会输出若干调试日志，便于定位网络/编码问题

## 许可证

本项目为个人开发项目，仅供学习和测试使用。
