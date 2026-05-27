"""
统一日志记录模块
提供统一的日志接口，替换项目中的print语句
"""
import logging
import sys
from logging.handlers import RotatingFileHandler
from flask import request, current_app
import traceback
import os


def setup_logger(app=None, log_level=logging.INFO, log_file=None):
    """
    配置日志记录器
    
    Args:
        app: Flask应用实例
        log_level: 日志级别
        log_file: 日志文件路径
    """
    logger = logging.getLogger('app')
    logger.setLevel(log_level)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(lineno)d - %(message)s'
    )
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器（如果提供了文件路径）
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=1024 * 1024 * 10,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name=None):
    """
    获取日志记录器
    
    Args:
        name: 记录器名称，默认为'app'
    
    Returns:
        日志记录器实例
    """
    if name:
        return logging.getLogger(name)
    return logging.getLogger('app')


def log_info(message, **kwargs):
    """
    记录信息级别日志
    """
    logger = get_logger()
    extra = _build_extra(**kwargs)
    logger.info(message, extra=extra)


def log_debug(message, **kwargs):
    """
    记录调试级别日志
    """
    logger = get_logger()
    extra = _build_extra(**kwargs)
    logger.debug(message, extra=extra)


def log_warning(message, **kwargs):
    """
    记录警告级别日志
    """
    logger = get_logger()
    extra = _build_extra(**kwargs)
    logger.warning(message, extra=extra)


def log_error(message, exc_info=False, **kwargs):
    """
    记录错误级别日志
    
    Args:
        message: 错误消息
        exc_info: 是否包含异常信息
        **kwargs: 额外上下文信息
    """
    logger = get_logger()
    extra = _build_extra(**kwargs)
    
    if exc_info:
        logger.error(message, exc_info=True, extra=extra)
    else:
        logger.error(message, extra=extra)


def log_critical(message, exc_info=False, **kwargs):
    """
    记录严重错误级别日志
    
    Args:
        message: 错误消息
        exc_info: 是否包含异常信息
        **kwargs: 额外上下文信息
    """
    logger = get_logger()
    extra = _build_extra(**kwargs)
    
    if exc_info:
        logger.critical(message, exc_info=True, extra=extra)
    else:
        logger.critical(message, extra=extra)


def log_request_info():
    """
    记录请求信息（用于中间件）
    """
    try:
        logger = get_logger()
        info = {
            'method': request.method,
            'path': request.path,
            'remote_addr': request.remote_addr,
            'user_agent': request.user_agent.string[:200] if request.user_agent else None
        }
        logger.info(f"Request: {info}", extra={'request_info': info})
    except Exception:
        pass


def log_exception(e, message="Exception occurred"):
    """
    记录异常信息
    
    Args:
        e: 异常对象
        message: 额外消息
    """
    logger = get_logger()
    traceback_str = traceback.format_exc()
    logger.error(f"{message}: {str(e)}\n{traceback_str}")


def _build_extra(**kwargs):
    """
    构建额外的日志上下文信息
    """
    extra = {}
    if kwargs:
        extra['context'] = kwargs
    
    # 尝试获取请求信息
    try:
        if request:
            extra['request'] = {
                'method': request.method,
                'path': request.path
            }
    except Exception:
        pass
    
    return extra


# 兼容旧代码的便捷方法
debug = log_debug
info = log_info
warning = log_warning
error = log_error
critical = log_critical
exception = log_exception