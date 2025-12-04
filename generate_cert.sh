#!/bin/bash

# 生成自签名 TLS 证书
# 用于开发和测试环境

echo "生成自签名 TLS 证书..."

# 生成私钥和证书（一步完成）
openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout key.pem \
    -out cert.pem \
    -days 365 \
    -subj "/C=CN/ST=State/L=City/O=Organization/CN=localhost"

if [ $? -eq 0 ]; then
    echo "✅ 证书生成成功！"
    echo ""
    echo "生成的文件："
    echo "  - cert.pem (证书文件)"
    echo "  - key.pem (私钥文件)"
    echo ""
    echo "证书信息："
    openssl x509 -in cert.pem -noout -subject -dates
    echo ""
    echo "⚠️  注意：这是自签名证书，仅用于开发和测试。"
    echo "   iOS 客户端需要配置为接受自签名证书。"
else
    echo "❌ 证书生成失败"
    exit 1
fi
