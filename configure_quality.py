#!/usr/bin/env python3
"""
配置质量设置的交互式脚本
根据网络条件自动调整最佳设置
"""

import json
import sys
from pathlib import Path


def load_config():
    """加载当前配置"""
    config_file = Path("config.json")
    if not config_file.exists():
        print("❌ 错误：找不到 config.json 文件")
        sys.exit(1)
    
    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_config(config):
    """保存配置"""
    with open("config.json", 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    print("✅ 配置已保存到 config.json")


def get_preset_configs():
    """获取预设配置"""
    return {
        "1": {
            "name": "低带宽 (< 5 Mbps) - 适合移动网络",
            "screen": {
                "fps": 15,
                "quality": 40,
                "width": 1280,
                "height": 720
            }
        },
        "2": {
            "name": "中等带宽 (5-10 Mbps) - 适合 WiFi",
            "screen": {
                "fps": 25,
                "quality": 65,
                "width": 1920,
                "height": 1080
            }
        },
        "3": {
            "name": "高带宽 (> 10 Mbps) - 适合有线网络",
            "screen": {
                "fps": 30,
                "quality": 80,
                "width": 1920,
                "height": 1080
            }
        },
        "4": {
            "name": "超低带宽 (< 2 Mbps) - 最低质量",
            "screen": {
                "fps": 10,
                "quality": 30,
                "width": 1024,
                "height": 576
            }
        },
        "5": {
            "name": "自定义配置",
            "screen": None
        }
    }


def configure_tls(config):
    """配置 TLS 设置"""
    print("\n🔒 TLS/SSL 配置")
    print("=" * 50)
    print("1. 禁用 TLS (开发环境，使用 ws://)")
    print("2. 启用 TLS (生产环境，使用 wss://)")
    
    choice = input("\n选择 (1-2) [当前: {}]: ".format(
        "启用" if config.get("security", {}).get("use_tls", False) else "禁用"
    )).strip()
    
    if choice == "1":
        config.setdefault("security", {})["use_tls"] = False
        print("✅ TLS 已禁用")
        print("   iOS 客户端请使用 ws:// 连接")
    elif choice == "2":
        config.setdefault("security", {})["use_tls"] = True
        print("✅ TLS 已启用")
        print("   请确保已生成证书文件 (cert.pem, key.pem)")
        print("   运行: ./generate_cert.sh")
        print("   iOS 客户端请使用 wss:// 连接")


def configure_custom(config):
    """自定义配置"""
    print("\n⚙️  自定义配置")
    print("=" * 50)
    
    # FPS
    current_fps = config.get("screen", {}).get("fps", 30)
    fps_input = input(f"帧率 (10-60) [当前: {current_fps}]: ").strip()
    if fps_input:
        fps = int(fps_input)
        if 10 <= fps <= 60:
            config.setdefault("screen", {})["fps"] = fps
        else:
            print("⚠️  帧率必须在 10-60 之间，使用默认值")
    
    # Quality
    current_quality = config.get("screen", {}).get("quality", 80)
    quality_input = input(f"质量 (30-95) [当前: {current_quality}]: ").strip()
    if quality_input:
        quality = int(quality_input)
        if 30 <= quality <= 95:
            config.setdefault("screen", {})["quality"] = quality
        else:
            print("⚠️  质量必须在 30-95 之间，使用默认值")
    
    # Resolution
    print("\n分辨率选项:")
    print("1. 1024x576 (超低)")
    print("2. 1280x720 (低)")
    print("3. 1920x1080 (高)")
    print("4. 2560x1440 (超高)")
    
    current_width = config.get("screen", {}).get("width", 1920)
    current_height = config.get("screen", {}).get("height", 1080)
    res_input = input(f"选择分辨率 (1-4) [当前: {current_width}x{current_height}]: ").strip()
    
    resolutions = {
        "1": (1024, 576),
        "2": (1280, 720),
        "3": (1920, 1080),
        "4": (2560, 1440)
    }
    
    if res_input in resolutions:
        width, height = resolutions[res_input]
        config.setdefault("screen", {})["width"] = width
        config.setdefault("screen", {})["height"] = height


def main():
    """主函数"""
    print("=" * 50)
    print("🎮 iOS Remote Desktop - 质量配置工具")
    print("=" * 50)
    
    # 加载当前配置
    config = load_config()
    
    # 显示当前配置
    print("\n📊 当前配置:")
    screen = config.get("screen", {})
    print(f"  帧率: {screen.get('fps', 30)} FPS")
    print(f"  质量: {screen.get('quality', 80)}")
    print(f"  分辨率: {screen.get('width', 1920)}x{screen.get('height', 1080)}")
    print(f"  TLS: {'启用' if config.get('security', {}).get('use_tls', False) else '禁用'}")
    
    # 选择预设
    print("\n📋 选择配置预设:")
    print("=" * 50)
    
    presets = get_preset_configs()
    for key, preset in presets.items():
        print(f"{key}. {preset['name']}")
    
    choice = input("\n选择预设 (1-5): ").strip()
    
    if choice in presets and choice != "5":
        preset = presets[choice]
        config["screen"] = preset["screen"]
        print(f"\n✅ 已应用预设: {preset['name']}")
    elif choice == "5":
        configure_custom(config)
    else:
        print("❌ 无效选择")
        return
    
    # 配置 TLS
    configure_tls(config)
    
    # 显示新配置
    print("\n📊 新配置:")
    screen = config.get("screen", {})
    print(f"  帧率: {screen.get('fps')} FPS")
    print(f"  质量: {screen.get('quality')}")
    print(f"  分辨率: {screen.get('width')}x{screen.get('height')}")
    print(f"  TLS: {'启用' if config.get('security', {}).get('use_tls', False) else '禁用'}")
    
    # 估算带宽
    fps = screen.get('fps', 30)
    quality = screen.get('quality', 80)
    width = screen.get('width', 1920)
    height = screen.get('height', 1080)
    
    # 粗略估算（实际会因内容而异）
    pixels = width * height
    estimated_kbps = (pixels / 1000) * (quality / 100) * fps * 0.1
    
    print(f"\n📈 估算带宽需求: {estimated_kbps:.1f} kbps ({estimated_kbps/1000:.1f} Mbps)")
    
    # 确认保存
    confirm = input("\n保存配置? (y/n): ").strip().lower()
    if confirm == 'y':
        save_config(config)
        print("\n✅ 配置完成！")
        print("\n下一步:")
        print("1. 重启服务器: python src/server/main.py")
        print("2. 在 iOS 客户端连接")
        if not config.get('security', {}).get('use_tls', False):
            print("3. 使用 ws://your-ip:8765 连接")
        else:
            print("3. 使用 wss://your-ip:8765 连接")
            print("4. 确保已生成证书: ./generate_cert.sh")
    else:
        print("❌ 已取消")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ 已取消")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        sys.exit(1)
