# from authentication_strategies.base import AuthenticationStrategy

class AuthenticationStrategyFactory:
    """
    用于根据配置创建不同的认证策略。
    支持可扩展的认证策略类型。
    """

    _strategies = {}

    @classmethod
    def register_strategy(cls, auth_type):
        """
        装饰器，用于注册认证策略。
        使用方式：
            @AuthenticationStrategyFactory.register_strategy('apikey')
            class ApiKeyAuth(AuthenticationStrategy):
                ...
        """

        def decorator(strategy_cls):
            cls._strategies[auth_type] = strategy_cls
            return strategy_cls

        return decorator

    @classmethod
    def create_strategy(cls, auth_config, model_manager):
        """
        通过配置创建认证策略实例。
        
        参数:
            auth_config (dict): 包含认证类型和其他认证参数的配置字典
                示例: {"type": "apikey", "key": "secret123", "header": "X-API-Key"}
            model_manager (ModelManager): ModelManager 的实例

        返回:
            AuthenticationStrategy: 具体认证策略的实例
        """
        auth_type = auth_config.get("type")
        if auth_type not in cls._strategies:
            raise ValueError(f"未知的认证类型: {auth_type}")
        
        strategy_class = cls._strategies[auth_type]
        return strategy_class(auth_config, model_manager)
