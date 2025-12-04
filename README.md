# Remote Desktop Server / 远程桌面服务端

RemoteDesktop iOS Client: <https://github.com/build-your-own-x-with-ai/RemoteDesktop_iOS>

RemoteDesktop Server: <https://github.com/build-your-own-x-with-ai/RemoteDesktopServer>

[English](#english) | [中文](#中文)

---

## English

A high-performance remote desktop server built with Python and WebSocket, supporting real-time screen sharing, remote control, and adaptive quality streaming.

### Screenshots

![RemoteDesktop](Screenshots/RemoteDesktop.png)

### Features

- **Real-time Screen Streaming**: Capture and stream desktop at up to 60 FPS
- **Remote Input Control**: Support for mouse, keyboard, and scroll events
- **Adaptive Quality**: Automatically adjusts video quality and frame rate based on network conditions
- **Secure Authentication**: User authentication with bcrypt password hashing
- **TLS/SSL Support**: Optional encrypted connections for secure remote access
- **Multi-client Support**: Handle multiple concurrent client connections
- **Configurable Settings**: Flexible configuration via JSON file

### Requirements

- Python 3.8+
- Operating System: Windows, macOS, or Linux
- Dependencies listed in `requirements.txt`

### Installation

1. Clone the repository:
```bash
git clone https://github.com/build-your-own-x-with-ai/RemoteDesktopServe
cd RemoteDesktopServer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure the server by editing `config.json`:
```json
{
  "server": {
    "host": "0.0.0.0",
    "port": 8765,
    "max_clients": 5
  },
  "screen": {
    "fps": 30,
    "quality": 80,
    "width": 1920,
    "height": 1080
  }
}
```

### Usage

1. **Create a user account**:
```bash
python create_user.py
```

2. **Start the server**:
```bash
python src/server/main.py
```

Or use the provided script:
```bash
./run_server.sh
```

3. **Enable TLS (Optional)**:
```bash
./generate_cert.sh
```
Then set `"use_tls": true` in `config.json`.

### Configuration

Edit `config.json` to customize:

- **Server Settings**: Host, port, max clients
- **Screen Settings**: FPS, quality, resolution
- **Security**: TLS, authentication attempts, block duration
- **Performance**: Adaptive quality, FPS range, buffer size

### Testing

Run the test suite:
```bash
./run_tests.sh
```

Or manually:
```bash
pytest tests/
```

### Project Structure

```
RemoteDesktopServer/
├── src/
│   ├── server/          # Server components
│   │   ├── main.py      # Main server application
│   │   ├── auth.py      # Authentication manager
│   │   ├── screen_capturer.py
│   │   ├── video_encoder.py
│   │   ├── input_simulator.py
│   │   └── adaptive_quality.py
│   └── common/          # Shared models
├── tests/               # Test suite
├── config.json          # Configuration file
└── requirements.txt     # Python dependencies
```

### License

See `LICENSE` file for details.

---

## 中文

基于 Python 和 WebSocket 构建的高性能远程桌面服务器，支持实时屏幕共享、远程控制和自适应质量流传输。

### 功能特性

- **实时屏幕流传输**：以最高 60 FPS 捕获和传输桌面画面
- **远程输入控制**：支持鼠标、键盘和滚轮事件
- **自适应质量**：根据网络状况自动调整视频质量和帧率
- **安全认证**：使用 bcrypt 密码哈希的用户认证系统
- **TLS/SSL 支持**：可选的加密连接，确保远程访问安全
- **多客户端支持**：处理多个并发客户端连接
- **可配置设置**：通过 JSON 文件灵活配置

### 系统要求

- Python 3.8+
- 操作系统：Windows、macOS 或 Linux
- 依赖项列在 `requirements.txt` 中

### 安装步骤

1. 克隆仓库：
```bash
git clone https://github.com/build-your-own-x-with-ai/RemoteDesktopServe
cd RemoteDesktopServer
```

2. 安装依赖：
```bash
pip install -r requirements.txt
```

3. 编辑 `config.json` 配置服务器：
```json
{
  "server": {
    "host": "0.0.0.0",
    "port": 8765,
    "max_clients": 5
  },
  "screen": {
    "fps": 30,
    "quality": 80,
    "width": 1920,
    "height": 1080
  }
}
```

### 使用方法

1. **创建用户账户**：
```bash
python create_user.py
```

2. **启动服务器**：
```bash
python src/server/main.py
```

或使用提供的脚本：
```bash
./run_server.sh
```

3. **启用 TLS（可选）**：
```bash
./generate_cert.sh
```
然后在 `config.json` 中设置 `"use_tls": true`。

### 配置说明

编辑 `config.json` 自定义：

- **服务器设置**：主机、端口、最大客户端数
- **屏幕设置**：帧率、质量、分辨率
- **安全设置**：TLS、认证尝试次数、封禁时长
- **性能设置**：自适应质量、帧率范围、缓冲区大小

### 测试

运行测试套件：
```bash
./run_tests.sh
```

或手动运行：
```bash
pytest tests/
```

### 项目结构

```
RemoteDesktopServer/
├── src/
│   ├── server/          # 服务器组件
│   │   ├── main.py      # 主服务器应用
│   │   ├── auth.py      # 认证管理器
│   │   ├── screen_capturer.py
│   │   ├── video_encoder.py
│   │   ├── input_simulator.py
│   │   └── adaptive_quality.py
│   └── common/          # 共享模型
├── tests/               # 测试套件
├── config.json          # 配置文件
└── requirements.txt     # Python 依赖
```

### 许可证

详见 `LICENSE` 文件。
