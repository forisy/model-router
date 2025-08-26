import unittest
import sys
import os

# 添加backend目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from modules.presentation.controllers.provider_api_key_pool_controller import ProviderApiKeyPoolController


class TestProviderApiKeyPoolController(unittest.TestCase):
    
    def setUp(self):
        # 创建控制器实例（不初始化依赖）
        self.controller = ProviderApiKeyPoolController.__new__(ProviderApiKeyPoolController)
        
    def test_parse_api_keys_single_key(self):
        """测试解析单个API Key"""
        result = self.controller._parse_api_keys("sk-1234567890abcdef")
        self.assertEqual(result, ["sk-1234567890abcdef"])
        
    def test_parse_api_keys_multiple_keys_comma_separated(self):
        """测试解析逗号分隔的多个API Key"""
        result = self.controller._parse_api_keys("sk-1234567890abcdef,sk-0987654321fedcba")
        self.assertEqual(result, ["sk-1234567890abcdef", "sk-0987654321fedcba"])
        
    def test_parse_api_keys_multiple_keys_space_separated(self):
        """测试解析空格分隔的多个API Key"""
        result = self.controller._parse_api_keys("sk-1234567890abcdef sk-0987654321fedcba")
        self.assertEqual(result, ["sk-1234567890abcdef", "sk-0987654321fedcba"])
        
    def test_parse_api_keys_multiple_lines(self):
        """测试解析多行API Key"""
        input_text = """sk-1234567890abcdef
sk-0987654321fedcba
sk-1111111111111111,sk-2222222222222222"""
        result = self.controller._parse_api_keys(input_text)
        expected = ["sk-1234567890abcdef", "sk-0987654321fedcba", "sk-1111111111111111", "sk-2222222222222222"]
        self.assertEqual(result, expected)
        
    def test_parse_api_keys_empty_input(self):
        """测试解析空输入"""
        result = self.controller._parse_api_keys("")
        self.assertEqual(result, [])
        
    def test_parse_api_keys_whitespace_only(self):
        """测试解析只包含空白字符的输入"""
        result = self.controller._parse_api_keys("   \n  \t  \n   ")
        self.assertEqual(result, [])


if __name__ == '__main__':
    unittest.main()