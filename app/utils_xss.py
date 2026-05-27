"""
XSS防护工具模块
提供输入过滤和输出转义功能
"""

import re
from html import escape as html_escape


class XSSProtection:
    """XSS防护工具类"""
    
    # 危险标签列表
    DANGEROUS_TAGS = [
        'script', 'iframe', 'embed', 'object', 'applet', 'form',
        'input', 'textarea', 'select', 'button', 'link', 'style'
    ]
    
    # 危险属性列表
    DANGEROUS_ATTRS = [
        'onclick', 'onload', 'onerror', 'onmouseover', 'onmouseout',
        'onkeydown', 'onkeyup', 'onfocus', 'onblur', 'onsubmit',
        'javascript:', 'vbscript:', 'data:', 'about:'
    ]
    
    @staticmethod
    def sanitize_html(input_string):
        """
        清理HTML内容，移除危险标签和属性
        
        Args:
            input_string: 输入的字符串
            
        Returns:
            清理后的安全字符串
        """
        if not input_string:
            return input_string
            
        # 转义HTML特殊字符
        result = html_escape(input_string)
        
        # 移除危险标签
        for tag in XSSProtection.DANGEROUS_TAGS:
            # 匹配并移除 <tag> 和 </tag>
            result = re.sub(r'<\s*' + tag + r'\s*[^>]*>', '', result, flags=re.IGNORECASE)
            result = re.sub(r'<\s*/\s*' + tag + r'\s*>', '', result, flags=re.IGNORECASE)
        
        # 移除危险属性
        for attr in XSSProtection.DANGEROUS_ATTRS:
            result = re.sub(r'\b' + attr + r'\s*=', '', result, flags=re.IGNORECASE)
        
        return result
    
    @staticmethod
    def sanitize_input(input_string, allow_html=False):
        """
        清理用户输入
        
        Args:
            input_string: 输入的字符串
            allow_html: 是否允许HTML（默认不允许）
            
        Returns:
            清理后的安全字符串
        """
        if not input_string:
            return input_string
            
        if allow_html:
            # 如果允许HTML，只清理危险内容
            return XSSProtection.sanitize_html(input_string)
        else:
            # 如果不允许HTML，直接转义所有HTML字符
            return html_escape(input_string)
    
    @staticmethod
    def sanitize_url(url):
        """
        清理URL，防止恶意跳转
        
        Args:
            url: 输入的URL
            
        Returns:
            清理后的安全URL，如果是恶意URL返回None
        """
        if not url:
            return None
            
        # 移除javascript:等危险协议
        dangerous_protocols = ['javascript:', 'vbscript:', 'data:', 'about:']
        lower_url = url.lower()
        
        for protocol in dangerous_protocols:
            if lower_url.startswith(protocol):
                return None
                
        return url
    
    @staticmethod
    def validate_email(email):
        """
        验证邮箱格式
        
        Args:
            email: 邮箱地址
            
        Returns:
            True表示格式有效，False表示无效
        """
        if not email:
            return False
            
        # 简单的邮箱格式验证
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_phone(phone):
        """
        验证手机号格式
        
        Args:
            phone: 手机号码
            
        Returns:
            True表示格式有效，False表示无效
        """
        if not phone:
            return False
            
        # 中国手机号格式验证
        pattern = r'^1[3-9]\d{9}$'
        return bool(re.match(pattern, phone))


# 便捷函数
def sanitize(input_string, allow_html=False):
    """便捷函数：清理用户输入"""
    return XSSProtection.sanitize_input(input_string, allow_html)


def escape_html(input_string):
    """便捷函数：转义HTML"""
    return html_escape(input_string)


def sanitize_url(url):
    """便捷函数：清理URL"""
    return XSSProtection.sanitize_url(url)