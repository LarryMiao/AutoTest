"""
超时控制模块
"""
import time
from typing import Callable, Any, Optional, TYPE_CHECKING
from loguru import logger

if TYPE_CHECKING:
    from autotest.clients.main_client import MainClient


class TimeoutError(Exception):
    """超时错误"""
    pass


def wait_until(condition: Callable[[], bool],
               timeout: float = 30,
               interval: float = 0.5,
               error_msg: str = "Condition not met within timeout") -> bool:
    """
    等待条件满足
    
    Args:
        condition: 条件函数
        timeout: 超时时间（秒）
        interval: 检查间隔（秒）
        error_msg: 超时错误信息
    
    Returns:
        是否成功
    
    Raises:
        TimeoutError: 超时
    """
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            if condition():
                elapsed = time.time() - start_time
                logger.debug(f"Condition met after {elapsed:.2f}s")
                return True
        except Exception as e:
            logger.warning(f"Condition check error: {e}")
        
        time.sleep(interval)
    
    elapsed = time.time() - start_time
    msg = f"{error_msg} (timeout={timeout}s, elapsed={elapsed:.2f}s)"
    logger.error(msg)
    raise TimeoutError(msg)


def wait_for_value(getter: Callable[[], Any],
                  expected_value: Any,
                  timeout: float = 30,
                  interval: float = 0.5,
                  error_msg: Optional[str] = None) -> bool:
    """
    等待值达到期望值
    
    Args:
        getter: 获取值的函数
        expected_value: 期望值
        timeout: 超时时间（秒）
        interval: 检查间隔（秒）
        error_msg: 超时错误信息
    
    Returns:
        是否成功
    
    Raises:
        TimeoutError: 超时
    """
    if error_msg is None:
        error_msg = f"Value did not reach {expected_value} within timeout"
    
    def condition():
        current = getter()
        logger.debug(f"Current value: {current}, expected: {expected_value}")
        return current == expected_value
    
    return wait_until(condition, timeout, interval, error_msg)


def wait_seconds(seconds: float, reason: str = ""):
    """
    等待指定秒数
    
    Args:
        seconds: 等待秒数
        reason: 等待原因
    """
    if reason:
        logger.info(f"Waiting {seconds}s: {reason}")
    else:
        logger.info(f"Waiting {seconds}s")
    
    time.sleep(seconds)


def execute_action_and_wait(main_client: "MainClient", action_name: str, action_func: Callable, *args, **kwargs):
    """
    执行动作并等待完成（driving为false）
    
    这是一个公共工具函数，用于执行机器人动作并等待动作完成。
    执行流程：
    1. 调用动作函数
    2. 验证返回码
    3. 等待2秒（等待动作开始）
    4. 每隔1秒刷新state，直到driving为false
    5. 记录完成日志
    
    Args:
        main_client: MainClient实例，用于等待driving停止
        action_name: 动作名称（用于日志）
        action_func: 要执行的动作函数
        *args: 动作函数的 positional 参数
        **kwargs: 动作函数的 keyword 参数
    
    Returns:
        动作函数的响应结果
    
    Raises:
        AssertionError: 如果动作执行失败（返回码不为0）
        TimeoutError: 如果等待driving停止超时
    """
    logger.info(f"执行动作: {action_name}")
    response = action_func(*args, **kwargs)
    assert response.code == 0, f"{action_name}失败: {response.message}"
    wait_seconds(2, f"等待{action_name}开始")
    logger.info(f"开始每隔1s刷新state，等待{action_name}完成（driving: false）...")
    main_client.wait_driving_stopped(timeout=150, interval=1.0)
    logger.info(f"{action_name}已完成，driving为false")
    return response

