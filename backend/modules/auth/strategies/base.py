class AuthenticationStrategy:
    def __init__(self, config):
        self.config = config
    def apply_authentication(self, request_kwargs):
        """
        应用认证信息到请求数据，需由子类实现。
        
        参数:
            request_kwargs (dict): 原始请求设置，如 headers、auth、params。
        返回:
            dict: 含有认证信息的请求参数
        """
        raise NotImplementedError("子类必须实现 apply_authentication 方法")