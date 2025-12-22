"""
通用断言模块
"""
from typing import Optional

from loguru import logger

from autotest.core.models import RobotState, CarInfo, Location


class AssertError(Exception):
    """断言错误"""
    pass


def assert_odometry(actual_x: float, actual_y: float, 
                   expected_x: float, expected_y: float,
                   tolerance_mm: int = 2) -> bool:
    """
    断言里程计精度
    
    Args:
        actual_x: 实际 x 坐标
        actual_y: 实际 y 坐标
        expected_x: 期望 x 坐标
        expected_y: 期望 y 坐标
        tolerance_mm: 容差（毫米）
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 超出容差范围
    """
    error_x = abs(actual_x - expected_x)
    error_y = abs(actual_y - expected_y)
    
    if error_x > tolerance_mm or error_y > tolerance_mm:
        msg = (f"Odometry error exceeds tolerance: "
               f"expected=({expected_x}, {expected_y}), "
               f"actual=({actual_x}, {actual_y}), "
               f"error=({error_x:.2f}, {error_y:.2f})mm, "
               f"tolerance={tolerance_mm}mm")
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"Odometry check passed: error=({error_x:.2f}, {error_y:.2f})mm <= {tolerance_mm}mm")
    return True


def assert_mode(carinfo: CarInfo, expected_mode: int, mode_names: dict = None) -> bool:
    """
    断言车辆模式
    
    Args:
        carinfo: 车辆信息
        expected_mode: 期望模式 (0=手动, 1=半自动, 2=联机)
        mode_names: 模式名称映射
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 模式不匹配
    """
    if mode_names is None:
        mode_names = {0: "手动", 1: "半自动", 2: "联机"}
    
    if carinfo.mode != expected_mode:
        msg = (f"Mode mismatch: expected={mode_names.get(expected_mode, expected_mode)}, "
               f"actual={mode_names.get(carinfo.mode, carinfo.mode)}")
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"Mode check passed: {mode_names.get(expected_mode, expected_mode)}")
    return True


def assert_driving_stopped(carinfo: CarInfo) -> bool:
    """
    断言车辆已停止
    
    Args:
        carinfo: 车辆信息
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 车辆仍在行驶
    """
    if carinfo.driving:
        msg = "Car is still driving, expected stopped"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info("Driving stopped check passed")
    return True


def assert_on_tag(carinfo: CarInfo, expected: bool = True) -> bool:
    """
    断言在签位
    
    Args:
        carinfo: 车辆信息
        expected: 期望是否在签位
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 签位状态不匹配
    """
    if carinfo.on_tag != expected:
        msg = f"On-tag status mismatch: expected={expected}, actual={carinfo.on_tag}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"On-tag check passed: {expected}")
    return True


def assert_estop(carinfo: CarInfo, expected: bool = True) -> bool:
    """
    断言急停状态
    
    Args:
        carinfo: 车辆信息
        expected: 期望急停状态
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 急停状态不匹配
    """
    if carinfo.estop != expected:
        msg = f"E-stop status mismatch: expected={expected}, actual={carinfo.estop}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"E-stop check passed: {expected}")
    return True


def assert_lift_state(carinfo: CarInfo, expected_state: int) -> bool:
    """
    断言顶升状态
    
    Args:
        carinfo: 车辆信息
        expected_state: 期望顶升状态
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 顶升状态不匹配
    """
    if carinfo.lift_state != expected_state:
        msg = f"Lift state mismatch: expected={expected_state}, actual={carinfo.lift_state}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"Lift state check passed: {expected_state}")
    return True


def assert_track(carinfo: CarInfo, expected_mother: bool = None, expected_son: bool = None) -> bool:
    """
    断言轨道状态
    
    Args:
        carinfo: 车辆信息
        expected_mother: 期望母道状态
        expected_son: 期望子道状态
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 轨道状态不匹配
    """
    if expected_mother is not None and carinfo.mother_track != expected_mother:
        msg = f"Mother track mismatch: expected={expected_mother}, actual={carinfo.mother_track}"
        logger.error(msg)
        raise AssertError(msg)
    
    if expected_son is not None and carinfo.son_track != expected_son:
        msg = f"Son track mismatch: expected={expected_son}, actual={carinfo.son_track}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"Track check passed: mother={expected_mother}, son={expected_son}")
    return True


def assert_version(actual: str, expected: str, component: str = "") -> bool:
    """
    断言版本号
    
    Args:
        actual: 实际版本
        expected: 期望版本
        component: 组件名称
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 版本不匹配
    """
    if actual != expected:
        msg = f"{component} version mismatch: expected={expected}, actual={actual}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"{component} version check passed: {expected}")
    return True


def assert_error_cleared(carinfo: CarInfo) -> bool:
    """
    断言错误已清除
    
    Args:
        carinfo: 车辆信息
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 仍有错误
    """
    if carinfo.error_code and carinfo.error_code != 0:
        msg = f"Error not cleared: code={carinfo.error_code}, level={carinfo.error_level}"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info("Error cleared check passed")
    return True


def assert_in_range(value: float, min_val: float, max_val: float, name: str = "value") -> bool:
    """
    断言数值在范围内
    
    Args:
        value: 实际值
        min_val: 最小值
        max_val: 最大值
        name: 值名称
    
    Returns:
        是否通过
    
    Raises:
        AssertError: 超出范围
    """
    if not (min_val <= value <= max_val):
        msg = f"{name} out of range: {value} not in [{min_val}, {max_val}]"
        logger.error(msg)
        raise AssertError(msg)
    
    logger.info(f"{name} range check passed: {value} in [{min_val}, {max_val}]")
    return True

