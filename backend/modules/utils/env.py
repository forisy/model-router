import os
import re
def resolve_env(value):
    """
    递归解析任意结构中的 ${VAR_NAME[:default]} 占位符
    支持：字符串、dict、list、嵌套结构
    """
    if isinstance(value, str):
        # 匹配 ${VAR_NAME} 或 ${VAR_NAME:default}
        def replace_match(match):
            var = match.group(1)
            default = match.group(2) if match.group(2) else None
            return os.getenv(var, default)
        # 使用正则替换所有 ${...}
        return re.sub(r'\$\{([^}:]+)(?::([^}]*))?\}', replace_match, value)
    elif isinstance(value, dict):
        return {k: resolve_env(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [resolve_env(item) for item in value]
    else:
        return value