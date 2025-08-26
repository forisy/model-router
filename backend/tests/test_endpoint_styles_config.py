import json
import os

# 测试配置文件是否存在
config_path = os.path.join("data", "config", "endpoint_styles.json")

print("检查端点风格配置文件:")
print("=" * 40)

if os.path.exists(config_path):
    print("PASS 配置文件存在:", config_path)
    
    # 尝试加载配置文件
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("PASS 配置文件加载成功")
        print("配置内容:")
        print(json.dumps(config, indent=2, ensure_ascii=False))
        
        # 检查关键字段
        if 'endpoint_styles' in config:
            print("PASS 包含 endpoint_styles 字段")
            endpoint_styles = config['endpoint_styles']
            
            # 检查关键条目
            expected_entries = [
                ("/chat/completions", "openai"),
                ("/messages", "anthropic"),
                ("/v1beta/models/{model}:generateContent", "gemini")
            ]
            
            print("\n检查关键条目:")
            all_present = True
            for endpoint, expected_style in expected_entries:
                if endpoint in endpoint_styles:
                    actual_style = endpoint_styles[endpoint]
                    status = "PASS" if actual_style == expected_style else "FAIL"
                    print(f"{status} {endpoint}: {actual_style} (期望: {expected_style})")
                    if actual_style != expected_style:
                        all_present = False
                else:
                    print(f"FAIL {endpoint}: 未找到 (期望: {expected_style})")
                    all_present = False
            
            if all_present:
                print("\n所有关键条目检查通过!")
            else:
                print("\n部分关键条目检查失败!")
        else:
            print("FAIL 缺少 endpoint_styles 字段")
    except Exception as e:
        print(f"FAIL 配置文件加载失败: {str(e)}")
else:
    print("FAIL 配置文件不存在:", config_path)

print("\n" + "=" * 40)
print("测试完成!")