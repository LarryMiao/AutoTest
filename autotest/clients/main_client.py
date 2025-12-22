"""
Main 节点客户端（/control 和 /state 接口）
"""
from enum import IntEnum
from typing import Optional, Dict, Any
import time

import requests
from loguru import logger

from autotest.core.models import RobotState, ControlRequest, ControlResponse
from autotest.utils.retry import retry_on_network_error


class CmdType(IntEnum):
    """命令类型枚举"""
    # 急停与复位
    ESTOP = 295
    RESET = 296
    
    # 模式切换
    MODE_ONLINE = 50
    MODE_SEMI_AUTO = 51
    MODE_MANUAL = 52
    
    # 半自动模式
    SEMI_MOTHER_MOVE = 275      # 母道行走
    SEMI_SWITCH_TO_SON = 277     # 换向到子道
    SEMI_SWITCH_TO_MOTHER = 278  # 换向到母道
    SEMI_SON_MOVE = 279          # 子道行走
    SEMI_TAG_FORWARD = 286       # 正向寻签
    SEMI_TAG_BACKWARD = 287      # 反向寻签
    SEMI_LIFT_UP = 288           # 顶升
    SEMI_LIFT_DOWN = 289         # 下降
    
    # 手动模式
    MANUAL_FORWARD_ON = 260      # 正向行走开
    MANUAL_FORWARD_OFF = 261     # 正向行走关
    MANUAL_BACKWARD_ON = 262     # 反向行走开
    MANUAL_BACKWARD_OFF = 263    # 反向行走关
    MANUAL_LIFT_UP_ON = 264      # 顶升开
    MANUAL_LIFT_UP_OFF = 265     # 顶升关
    MANUAL_LIFT_DOWN_ON = 266    # 下降开
    MANUAL_LIFT_DOWN_OFF = 267   # 下降关
    MANUAL_SWITCH_SON_ON = 268   # 换向子道开
    MANUAL_SWITCH_SON_OFF = 269  # 换向子道关
    MANUAL_SWITCH_MOTHER_ON = 270   # 换向主道开
    MANUAL_SWITCH_MOTHER_OFF = 271  # 换向主道关


# 需要坐标的命令
CMDS_REQUIRE_COORDS = {
    CmdType.SEMI_MOTHER_MOVE,
    CmdType.SEMI_SON_MOVE,
    CmdType.SEMI_TAG_FORWARD,
    CmdType.SEMI_TAG_BACKWARD,
}


class MainClient:
    """Main 节点客户端"""
    
    def __init__(self, base_url: str, robot_id: str, timeout: int = 30):
        """
        初始化客户端
        
        Args:
            base_url: 基础 URL，如 http://10.12.13.45:9999
            robot_id: 机器人 ID，如 0045
            timeout: 请求超时时间（秒）
        """
        self.base_url = base_url.rstrip('/')
        self.robot_id = robot_id
        self.timeout = timeout
        
        self._control_url = f"{self.base_url}/api/v1/robots/{self.robot_id}/control"
        self._state_url = f"{self.base_url}/api/v1/robots/{self.robot_id}/state"
        
        logger.info(f"MainClient initialized: base_url={base_url}, robot_id={robot_id}")
    
    def _validate_coords(self, cmdtype: CmdType, x: Optional[float], y: Optional[float], z: Optional[float]):
        """验证坐标参数"""
        if cmdtype in CMDS_REQUIRE_COORDS:
            if x is None or y is None:
                raise ValueError(
                    f"Command {cmdtype.name} requires x and y coordinates, "
                    f"but got x={x}, y={y}, z={z}"
                )
        else:
            if x is not None or y is not None or z is not None:
                logger.warning(
                    f"Command {cmdtype.name} does not require coordinates, "
                    f"but got x={x}, y={y}, z={z}. They will be ignored by the server."
                )
    
    @retry_on_network_error(max_attempts=3, min_wait=1, max_wait=5)
    def send_control(self, 
                    cmdtype: CmdType,
                    x: Optional[float] = None,
                    y: Optional[float] = None,
                    z: Optional[float] = None) -> ControlResponse:
        """
        发送控制命令
        
        Args:
            cmdtype: 命令类型
            x: X 坐标（部分命令需要）
            y: Y 坐标（部分命令需要）
            z: Z 坐标（部分命令需要）
        
        Returns:
            控制响应
        
        Raises:
            ValueError: 参数错误
            requests.HTTPError: HTTP 错误
        """
        # 验证坐标
        self._validate_coords(cmdtype, x, y, z)
        
        # 构建请求体
        payload = {"cmdtype": int(cmdtype)}
        if x is not None:
            payload["x"] = x
        if y is not None:
            payload["y"] = y
        if z is not None:
            payload["z"] = z
        
        logger.info(f"Sending control command: {cmdtype.name} ({cmdtype}), payload={payload}")
        
        try:
            response = requests.post(
                self._control_url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Control response: {data}")
            
            return ControlResponse(**data)
        except requests.exceptions.RequestException as e:
            logger.error(f"Control request failed: {e}")
            raise
    
    @retry_on_network_error(max_attempts=3, min_wait=1, max_wait=5)
    def get_state(self) -> RobotState:
        """
        获取机器人状态
        
        Returns:
            机器人状态
        
        Raises:
            requests.HTTPError: HTTP 错误
        """
        try:
            response = requests.get(
                self._state_url,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"State response received: {len(str(data))} bytes")
            
            # 解析为 RobotState
            state = RobotState(**data)
            return state
        except requests.exceptions.RequestException as e:
            logger.error(f"State request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to parse state: {e}")
            raise
    
    def wait_driving_stopped(self, timeout: float = 60, interval: float = 0.5) -> bool:
        """
        等待车辆停止
        
        Args:
            timeout: 超时时间（秒）
            interval: 检查间隔（秒）
        
        Returns:
            是否成功停止
        
        Raises:
            TimeoutError: 超时
        """
        from autotest.utils.timeouts import wait_until
        
        def is_stopped():
            state = self.get_state()
            if state.carinfo and state.carinfo.driving is not None:
                return not state.carinfo.driving
            return False
        
        logger.info("Waiting for car to stop...")
        return wait_until(is_stopped, timeout, interval, "Car did not stop within timeout")
    
    def wait_task_idle(self, timeout: float = 60, interval: float = 0.5) -> bool:
        """
        等待任务空闲
        
        Args:
            timeout: 超时时间（秒）
            interval: 检查间隔（秒）
        
        Returns:
            是否成功进入空闲
        
        Raises:
            TimeoutError: 超时
        """
        from autotest.utils.timeouts import wait_until
        
        def is_idle():
            state = self.get_state()
            if state.carinfo and state.carinfo.task_state is not None:
                # 假设 0 或 1 是空闲状态，根据实际调整
                return state.carinfo.task_state in [0, 1]
            return False
        
        logger.info("Waiting for task to be idle...")
        return wait_until(is_idle, timeout, interval, "Task did not become idle within timeout")
    
    def estop(self) -> ControlResponse:
        """急停"""
        return self.send_control(CmdType.ESTOP)
    
    def reset(self) -> ControlResponse:
        """复位"""
        return self.send_control(CmdType.RESET)
    
    def set_mode_online(self) -> ControlResponse:
        """切换到联机模式"""
        return self.send_control(CmdType.MODE_ONLINE)
    
    def set_mode_semi_auto(self) -> ControlResponse:
        """切换到半自动模式"""
        return self.send_control(CmdType.MODE_SEMI_AUTO)
    
    def set_mode_manual(self) -> ControlResponse:
        """切换到手动模式"""
        return self.send_control(CmdType.MODE_MANUAL)
    
    def semi_switch_to_son(self) -> ControlResponse:
        """半自动：换向到子道"""
        return self.send_control(CmdType.SEMI_SWITCH_TO_SON)
    
    def semi_switch_to_mother(self) -> ControlResponse:
        """半自动：换向到母道"""
        return self.send_control(CmdType.SEMI_SWITCH_TO_MOTHER)
    
    def semi_mother_move(self, x: float, y: float, z: Optional[float] = None) -> ControlResponse:
        """半自动：母道行走"""
        return self.send_control(CmdType.SEMI_MOTHER_MOVE, x=x, y=y, z=z)
    
    def semi_son_move(self, x: float, y: float, z: Optional[float] = None) -> ControlResponse:
        """半自动：子道行走"""
        return self.send_control(CmdType.SEMI_SON_MOVE, x=x, y=y, z=z)
    
    def semi_tag_forward(self, x: Optional[float] = None, y: Optional[float] = None, 
                        z: Optional[float] = None) -> ControlResponse:
        """半自动：正向寻签"""
        return self.send_control(CmdType.SEMI_TAG_FORWARD, x=x, y=y, z=z)
    
    def semi_tag_backward(self, x: Optional[float] = None, y: Optional[float] = None,
                         z: Optional[float] = None) -> ControlResponse:
        """半自动：反向寻签"""
        return self.send_control(CmdType.SEMI_TAG_BACKWARD, x=x, y=y, z=z)
    
    def semi_lift_up(self) -> ControlResponse:
        """半自动：顶升"""
        return self.send_control(CmdType.SEMI_LIFT_UP)
    
    def semi_lift_down(self) -> ControlResponse:
        """半自动：下降"""
        return self.send_control(CmdType.SEMI_LIFT_DOWN)

