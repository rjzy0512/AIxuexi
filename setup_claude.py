import json
import os

def setup_claude():
    print("=== Claude Code API Key 配置工具 ===\n")
    
    api_key = input("请输入你的 API Key (sk-ant-...): ").strip()
    
    if not api_key.startswith("sk-ant-"):
        print("❌ API Key 格式不对，应该以 sk-ant- 开头")
        return
    
    claude_dir = os.path.expanduser("~/.claude")
    os.makedirs(claude_dir, exist_ok=True)
    
    config_path = os.path.join(claude_dir, "config.json")
    
    # 读取已有配置（如果存在）
    config = {}
    if os.path.exists(config_path):
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
        except:
            pass
    
    config["apiKey"] = api_key
    
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ 配置成功！文件保存在: {config_path}")
    print("\n现在可以运行 claude 了！")

if __name__ == "__main__":
    setup_claude()
