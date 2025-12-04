# TLS/SSL 配置指南

## 问题说明

当 iOS 客户端启用 TLS 但服务器没有正确配置证书时，会出现 WebSocket 握手失败错误：
```
websockets.exceptions.InvalidMessage: did not receive a valid HTTP request
```

## 解决方案

### 方案 1: 禁用 TLS（开发环境推荐）

#### 1. 修改服务器配置

编辑 `config.json`：
```json
{
  "security": {
    "use_tls": false,
    ...
  }
}
```

#### 2. 修改 iOS 客户端连接

在 `ConnectView.swift` 中使用 `ws://` 而不是 `wss://`：
```swift
let url = URL(string: "ws://\(serverAddress):\(port)")!
```

#### 3. 配置 iOS App Transport Security

在 Xcode 项目设置中添加：
- Key: `NSAppTransportSecurity`
  - Key: `NSAllowsArbitraryLoads` = `YES`

或者更安全的方式，只允许特定域名：
```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSExceptionDomains</key>
    <dict>
        <key>192.168.1.100</key>
        <dict>
            <key>NSExceptionAllowsInsecureHTTPLoads</key>
            <true/>
        </dict>
    </dict>
</dict>
```

### 方案 2: 启用 TLS（生产环境推荐）

#### 1. 生成自签名证书（开发/测试）

运行提供的脚本：
```bash
./generate_cert.sh
```

这会生成：
- `cert.pem` - 证书文件
- `key.pem` - 私钥文件

#### 2. 或手动生成证书

```bash
# 生成私钥
openssl genrsa -out key.pem 2048

# 生成证书签名请求
openssl req -new -key key.pem -out cert.csr

# 生成自签名证书（有效期 365 天）
openssl x509 -req -days 365 -in cert.csr -signkey key.pem -out cert.pem

# 或者一步生成
openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout key.pem \
    -out cert.pem \
    -days 365 \
    -subj "/C=CN/ST=State/L=City/O=Organization/CN=localhost"
```

#### 3. 配置服务器使用证书

编辑 `config.json`：
```json
{
  "security": {
    "use_tls": true,
    "cert_file": "cert.pem",
    "key_file": "key.pem",
    ...
  }
}
```

#### 4. 配置 iOS 客户端接受自签名证书

在 `WebSocketClient.swift` 中已经实现了接受自签名证书的逻辑：

```swift
func urlSession(_ session: URLSession, didReceive challenge: URLAuthenticationChallenge, 
                completionHandler: @escaping (URLSession.AuthChallengeDisposition, URLCredential?) -> Void) {
    if challenge.protectionSpace.authenticationMethod == NSURLAuthenticationMethodServerTrust {
        if let serverTrust = challenge.protectionSpace.serverTrust {
            let credential = URLCredential(trust: serverTrust)
            completionHandler(.useCredential, credential)
            return
        }
    }
    completionHandler(.performDefaultHandling, nil)
}
```

⚠️ **注意**：这种方式会接受所有证书，包括自签名证书。在生产环境中，应该实现证书固定（Certificate Pinning）。

#### 5. 使用 wss:// 连接

在 iOS 客户端中使用：
```swift
let url = URL(string: "wss://\(serverAddress):\(port)")!
```

### 方案 3: 使用 Let's Encrypt（生产环境）

如果服务器有公网域名：

```bash
# 安装 certbot
sudo apt-get install certbot  # Ubuntu/Debian
brew install certbot          # macOS

# 获取证书
sudo certbot certonly --standalone -d your-domain.com

# 证书位置
# /etc/letsencrypt/live/your-domain.com/fullchain.pem
# /etc/letsencrypt/live/your-domain.com/privkey.pem
```

更新 `config.json`：
```json
{
  "security": {
    "use_tls": true,
    "cert_file": "/etc/letsencrypt/live/your-domain.com/fullchain.pem",
    "key_file": "/etc/letsencrypt/live/your-domain.com/privkey.pem",
    ...
  }
}
```

## 带宽优化

如果遇到 "Frame size too large for bandwidth" 错误，可以：

### 1. 降低初始质量设置

编辑 `config.json`：
```json
{
  "screen": {
    "fps": 20,        // 降低帧率（从 30 到 20）
    "quality": 60,    // 降低质量（从 80 到 60）
    "width": 1920,
    "height": 1080
  }
}
```

### 2. 降低分辨率

```json
{
  "screen": {
    "fps": 30,
    "quality": 80,
    "width": 1280,    // 降低分辨率
    "height": 720
  }
}
```

### 3. 在 iOS 客户端调整设置

在应用的设置界面中：
- 降低图像质量（40-60）
- 降低帧率（15-20 FPS）
- 选择较低的分辨率

## 验证配置

### 检查证书

```bash
# 查看证书信息
openssl x509 -in cert.pem -noout -text

# 验证证书和私钥匹配
openssl x509 -noout -modulus -in cert.pem | openssl md5
openssl rsa -noout -modulus -in key.pem | openssl md5
# 两个 MD5 值应该相同
```

### 测试 WebSocket 连接

```bash
# 测试非 TLS 连接
wscat -c ws://localhost:8765

# 测试 TLS 连接
wscat -c wss://localhost:8765 --no-check
```

## 常见问题

### Q: iOS 连接时出现 "The certificate for this server is invalid"

A: 这是因为使用了自签名证书。解决方案：
1. 在开发环境中，`WebSocketClient.swift` 已配置为接受自签名证书
2. 确保使用 `wss://` 协议
3. 或者使用方案 1 禁用 TLS

### Q: 服务器启动时提示 "Could not load TLS certificates"

A: 证书文件不存在或路径错误。解决方案：
1. 运行 `./generate_cert.sh` 生成证书
2. 或者在 `config.json` 中设置 `"use_tls": false`

### Q: 连接成功但视频卡顿

A: 带宽不足。解决方案：
1. 降低质量和帧率设置
2. 降低分辨率
3. 确保在同一局域网内
4. 检查网络连接质量

### Q: 帧大小持续超过带宽

A: 自适应质量调整不够快。解决方案：
1. 手动降低初始质量设置
2. 已在代码中优化了自适应算法（更激进的降质策略）
3. 考虑使用有线网络而不是 WiFi

## 推荐配置

### 开发环境（局域网）

```json
{
  "security": {
    "use_tls": false
  },
  "screen": {
    "fps": 30,
    "quality": 70,
    "width": 1920,
    "height": 1080
  }
}
```

### 生产环境（互联网）

```json
{
  "security": {
    "use_tls": true,
    "cert_file": "/path/to/cert.pem",
    "key_file": "/path/to/key.pem"
  },
  "screen": {
    "fps": 20,
    "quality": 60,
    "width": 1280,
    "height": 720
  }
}
```

## 安全建议

1. **开发环境**：可以禁用 TLS，使用 `ws://`
2. **测试环境**：使用自签名证书和 `wss://`
3. **生产环境**：
   - 使用 Let's Encrypt 或购买的证书
   - 实现证书固定（Certificate Pinning）
   - 只在局域网或 VPN 内使用
   - 启用强密码策略
   - 定期更新证书

---

**需要帮助？** 查看 [TROUBLESHOOTING.md](TROUBLESHOOTING.md) 获取更多故障排除信息。
