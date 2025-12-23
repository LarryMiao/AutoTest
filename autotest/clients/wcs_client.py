"""
WCS 客户端（适配层，先实现 Mock）
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import time

import requests
from loguru import logger


class WcsClient(ABC):
    """WCS 客户端抽象基类"""
    
    @abstractmethod
    def move(self, x: float, y: float, z: Optional[float] = None) -> Dict[str, Any]:
        """移动到指定位置"""
        pass
    
    @abstractmethod
    def pick(self, location: str) -> Dict[str, Any]:
        """取货"""
        pass
    
    @abstractmethod
    def unpick(self, location: str) -> Dict[str, Any]:
        """放货"""
        pass
    
    @abstractmethod
    def charge(self) -> Dict[str, Any]:
        """充电"""
        pass
    
    @abstractmethod
    def uncharge(self) -> Dict[str, Any]:
        """停止充电"""
        pass
    
    @abstractmethod
    def get_task_status(self) -> Dict[str, Any]:
        """获取任务状态"""
        pass


class NoopWcsClient(WcsClient):
    """空操作 WCS 客户端（不执行任何操作）"""
    
    def move(self, x: float, y: float, z: Optional[float] = None) -> Dict[str, Any]:
        logger.info(f"[NoopWCS] Move to ({x}, {y}, {z})")
        return {"success": True, "message": "Noop"}
    
    def pick(self, location: str) -> Dict[str, Any]:
        logger.info(f"[NoopWCS] Pick at {location}")
        return {"success": True, "message": "Noop"}
    
    def unpick(self, location: str) -> Dict[str, Any]:
        logger.info(f"[NoopWCS] Unpick at {location}")
        return {"success": True, "message": "Noop"}
    
    def charge(self) -> Dict[str, Any]:
        logger.info("[NoopWCS] Charge")
        return {"success": True, "message": "Noop"}
    
    def uncharge(self) -> Dict[str, Any]:
        logger.info("[NoopWCS] Uncharge")
        return {"success": True, "message": "Noop"}
    
    def get_task_status(self) -> Dict[str, Any]:
        return {"status": "idle", "task_id": None}


class MockWcsClient(WcsClient):
    """Mock WCS 客户端（模拟工作流与状态机）"""
    
    def __init__(self, mock_delay: float = 0.5):
        """
        初始化 Mock 客户端
        
        Args:
            mock_delay: 模拟延迟（秒）
        """
        self.mock_delay = mock_delay
        self._task_status = "idle"
        self._current_task = None
        logger.info("MockWcsClient initialized")
    
    def _simulate_task(self, task_name: str, duration: float = None):
        """模拟任务执行"""
        if duration is None:
            duration = self.mock_delay
        
        self._task_status = "running"
        self._current_task = task_name
        logger.info(f"[MockWCS] Task started: {task_name}")
        
        time.sleep(duration)
        
        self._task_status = "idle"
        self._current_task = None
        logger.info(f"[MockWCS] Task completed: {task_name}")
    
    def move(self, x: float, y: float, z: Optional[float] = None) -> Dict[str, Any]:
        """模拟移动"""
        logger.info(f"[MockWCS] Move to ({x}, {y}, {z})")
        self._simulate_task(f"move_to_{x}_{y}_{z}", duration=1.0)
        return {
            "success": True,
            "message": "Move completed",
            "position": {"x": x, "y": y, "z": z}
        }
    
    def pick(self, location: str) -> Dict[str, Any]:
        """模拟取货"""
        logger.info(f"[MockWCS] Pick at {location}")
        self._simulate_task(f"pick_{location}", duration=0.8)
        return {
            "success": True,
            "message": "Pick completed",
            "location": location,
            "has_cargo": True
        }
    
    def unpick(self, location: str) -> Dict[str, Any]:
        """模拟放货"""
        logger.info(f"[MockWCS] Unpick at {location}")
        self._simulate_task(f"unpick_{location}", duration=0.8)
        return {
            "success": True,
            "message": "Unpick completed",
            "location": location,
            "has_cargo": False
        }
    
    def charge(self) -> Dict[str, Any]:
        """模拟充电"""
        logger.info("[MockWCS] Start charging")
        self._simulate_task("charge", duration=0.5)
        return {
            "success": True,
            "message": "Charging started",
            "charging": True
        }
    
    def uncharge(self) -> Dict[str, Any]:
        """模拟停止充电"""
        logger.info("[MockWCS] Stop charging")
        self._simulate_task("uncharge", duration=0.3)
        return {
            "success": True,
            "message": "Charging stopped",
            "charging": False
        }
    
    def get_task_status(self) -> Dict[str, Any]:
        """获取任务状态"""
        return {
            "status": self._task_status,
            "task_id": self._current_task
        }


# 真实 WCS 客户端
class RealWcsClient(WcsClient):
    """真实 WCS 客户端"""
    
    def __init__(self, host: str, port: int, username: str, password: str,
                 robot_id: Optional[str] = None, timeout: int = 30, base_url: Optional[str] = None):
        """
        初始化 WCS 客户端
        
        Args:
            host: WCS 服务器地址
            port: WCS 服务器端口
            username: 登录用户名
            password: 登录密码
            robot_id: 机器人ID，用于手动任务接口（可选，可从config中获取）
            timeout: 请求超时时间（秒）
            base_url: 完整 WCS 地址（如 http://10.12.13.118:8080），提供则优先使用
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.robot_id = robot_id
        self.timeout = timeout
        self.base_url = base_url.rstrip("/") if base_url else f"http://{host}:{port}"
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[float] = None
        self._token_type: str = ""
        
        logger.info(f"RealWcsClient initialized: {self.base_url}, username={username}, robot_id={robot_id}")
        # 初始化时自动登录
        self.login()

    def _build_url(self, path: str) -> str:
        """构造完整 URL"""
        if path.startswith("http://") or path.startswith("https://"):
            return path
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.base_url}{path}"
    
    def login(self) -> bool:
        """
        登录 WCS 获取 access_token
        
        Returns:
            是否登录成功
        """
        login_url = self._build_url("/wcs/login")
        login_data = {
            "username": self.username,
            "password": self.password
        }
        
        try:
            logger.info(f"Logging in to WCS: {login_url}")
            response = requests.post(
                login_url,
                json=login_data,
                timeout=self.timeout,
                proxies={'http': None, 'https': None}
            )
            response.raise_for_status()
            
            result = response.json()
            self._access_token = result.get("access_token")
            self._token_type = (result.get("token_type") or "").strip()
            expires_in = result.get("expires_in", 99999)
            
            if self._access_token:
                # 计算token过期时间（提前5分钟刷新）
                self._token_expires_at = time.time() + expires_in - 300
                logger.info(f"WCS login successful, token expires in {expires_in}s")
                return True
            else:
                logger.error(f"WCS login failed: access_token not found in response")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"WCS login failed: {e}")
            return False
    
    def _ensure_token_valid(self):
        """确保token有效，如果过期则重新登录"""
        if not self._access_token or (self._token_expires_at and time.time() >= self._token_expires_at):
            logger.info("WCS token expired or missing, re-login...")
            self.login()
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头，包含Authorization"""
        self._ensure_token_valid()
        token = self._access_token or ""
        if token and self._token_type and not token.startswith(f"{self._token_type} "):
            token = f"{self._token_type} {token}"
        return {
            "Authorization": token,
            "Content-Type": "application/json"
        }
    
    def move(self, binno: str, area_id: int, robot_id: Optional[str] = None) -> Dict[str, Any]:
        """
        移动到指定位置（通过调用add_manual_task实现）
        
        Args:
            binno: 货位编号，例如 "0105R"
            area_id: 区域ID，例如 2
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
        
        Returns:
            包含任务执行结果的字典，例如:
            {
                "success": True,
                "message": "Move command sent",
                "task_id": "task_12345"
            }
        
        Example:
            >>> result = wcs_client.move(binno="0105R", area_id=2)
            >>> print(result["task_id"])
        """
        logger.info(f"Moving to binno={binno}, area_id={area_id}")
        return self.add_manual_task(action="move", binno=binno, area_id=area_id, robot_id=robot_id)
    
    def pick(self, binno: str, area_id: int, robot_id: Optional[str] = None) -> Dict[str, Any]:
        """
        取货（通过调用add_manual_task实现）
        
        Args:
            binno: 货位编号，例如 "0105R", "A01-01" 等
            area_id: 区域ID，例如 2
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
        
        Returns:
            包含取货任务结果的字典，例如:
            {
                "success": True,
                "message": "Pick command sent",
                "task_id": "task_12346"
            }
        
        Example:
            >>> result = wcs_client.pick(binno="0105R", area_id=2)
            >>> assert result["success"] == True
        """
        logger.info(f"Picking from binno={binno}, area_id={area_id}")
        return self.add_manual_task(action="pick", binno=binno, area_id=area_id, robot_id=robot_id)
    
    def unpick(self, binno: str, area_id: int, robot_id: Optional[str] = None) -> Dict[str, Any]:
        """
        放货（通过调用add_manual_task实现）
        
        Args:
            binno: 货位编号，例如 "0105R", "B02-03" 等
            area_id: 区域ID，例如 2
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
        
        Returns:
            包含放货任务结果的字典，例如:
            {
                "success": True,
                "message": "Unpick command sent",
                "task_id": "task_12347"
            }
        
        Example:
            >>> result = wcs_client.unpick(binno="B02-03", area_id=2)
            >>> assert result["success"] == True
        """
        logger.info(f"Unpicking to binno={binno}, area_id={area_id}")
        return self.add_manual_task(action="unpick", binno=binno, area_id=area_id, robot_id=robot_id)
    
    def charge(self) -> Dict[str, Any]:
        """
        开始充电
        
        Returns:
            包含充电任务结果的字典，例如:
            {
                "success": True,
                "message": "Charge command sent",
                "charging": True,
                "task_id": "task_12348"
            }
        
        Example:
            >>> result = wcs_client.charge()
            >>> if result["success"]:
            ...     print("充电任务已提交")
        """
        # 自动确保token有效
        headers = self._get_headers()
        
        # TODO: 实现真实的充电API调用
        # 示例代码结构:
        # url = f"{self.base_url}/wcs/charge"  # 根据实际API调整
        # response = requests.post(url, headers=headers, timeout=self.timeout, proxies={'http': None, 'https': None})
        # response.raise_for_status()
        # return response.json()
        
        logger.warning("RealWcsClient.charge not fully implemented yet, using mock response")
        return {"success": True, "message": "Charge command sent", "charging": True}
    
    def uncharge(self) -> Dict[str, Any]:
        """
        停止充电
        
        Returns:
            包含停止充电任务结果的字典，例如:
            {
                "success": True,
                "message": "Uncharge command sent",
                "charging": False,
                "task_id": "task_12349"
            }
        
        Example:
            >>> result = wcs_client.uncharge()
            >>> assert result["charging"] == False
        """
        # 自动确保token有效
        headers = self._get_headers()
        
        # TODO: 实现真实的停止充电API调用
        # 示例代码结构:
        # url = f"{self.base_url}/wcs/uncharge"  # 根据实际API调整
        # response = requests.post(url, headers=headers, timeout=self.timeout, proxies={'http': None, 'https': None})
        # response.raise_for_status()
        # return response.json()
        
        logger.warning("RealWcsClient.uncharge not fully implemented yet, using mock response")
        return {"success": True, "message": "Uncharge command sent", "charging": False}
    
    def get_task_status(self) -> Dict[str, Any]:
        """
        获取当前任务状态
        
        Returns:
            包含任务状态信息的字典，例如:
            {
                "status": "running",  # idle, running, completed, failed
                "task_id": "task_12345",
                "progress": 75.5,     # 百分比 (0-100)
                "message": "Moving to target position"
            }
        
        Example:
            >>> status = wcs_client.get_task_status()
            >>> print(f"当前状态: {status['status']}, 进度: {status.get('progress', 0)}%")
        """
        # 自动确保token有效
        headers = self._get_headers()
        
        # TODO: 实现真实的获取任务状态API调用
        # 示例代码结构:
        # url = f"{self.base_url}/wcs/task/status"  # 根据实际API调整
        # response = requests.get(url, headers=headers, timeout=self.timeout, proxies={'http': None, 'https': None})
        # response.raise_for_status()
        # return response.json()
        
        logger.warning("RealWcsClient.get_task_status not fully implemented yet, using mock response")
        return {"status": "idle", "task_id": None, "progress": 0}
    
    def get_rgv_status(self) -> Dict[str, Any]:
        """
        获取RGV状态信息（固定使用areaId=1获取所有车辆信息，然后匹配初始化时的robot_id）
        
        Returns:
            包含RGV状态信息的字典，例如:
            {
                "robot_id": "0017",
                "currentTaskStatusName": "执行中",  # 或 "空闲中"
                "charging": False,  # True表示充电中，False表示未充电
                "status": "告警中",  # 状态描述
                "working": True,    # 是否工作中
                "battery": 49.0,     # 电池电量
                "x": 9698,          # X坐标
                "y": 10350,         # Y坐标
                "currentNodeName": "0708R"  # 当前节点名称
            }
        
        Raises:
            ValueError: 如果初始化时没有提供robot_id，或未找到对应的RGV
            requests.exceptions.RequestException: 如果API调用失败
        
        Example:
            >>> status = wcs_client.get_rgv_status()
            >>> print(f"任务状态: {status['currentTaskStatusName']}, 充电中: {status['charging']}")
        """
        # 使用初始化时的robot_id
        if not self.robot_id:
            raise ValueError("robot_id must be provided in __init__ to match RGV status")
        rgv_id = self.robot_id
        
        # 自动确保token有效
        headers = self._get_headers()
        
        # 构建请求体，固定使用areaId=1
        url = self._build_url("/wcs/engineer/device/manage/rgv/info/page")
        payload = {
            "areaId": 1
        }
        
        try:
            logger.info(f"Getting RGV status: area_id=1, robot_id={rgv_id}")
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                proxies={'http': None, 'https': None}
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 检查响应格式
            if result.get("code") != 200:
                raise ValueError(f"WCS API returned error code: {result.get('code')}, message: {result.get('message')}")
            
            data = result.get("data", {})
            rgv_list = data.get("rgv", [])
            
            # 将robot_id转换为数字（去掉前导0）
            # 例如 "0017" -> 17, "0045" -> 45
            try:
                target_id = int(rgv_id.lstrip('0') or '0')
            except (ValueError, AttributeError):
                target_id = None
                logger.warning(f"Failed to convert robot_id '{rgv_id}' to integer, will try string matching")
            
            # 查找匹配的RGV
            matched_rgv = None
            for rgv in rgv_list:
                rgv_name = rgv.get("name", "")
                rgv_id_num = rgv.get("id")
                
                # 优先通过name匹配（精确匹配robot_id）
                if rgv_name == rgv_id:
                    matched_rgv = rgv
                    break
                # 或者通过id匹配（去掉前导0后比较）
                elif target_id is not None and rgv_id_num == target_id:
                    matched_rgv = rgv
                    break
            
            if not matched_rgv:
                available_ids = [f"{r.get('name', 'N/A')}(id:{r.get('id')})" for r in rgv_list]
                raise ValueError(f"RGV with robot_id '{rgv_id}' not found in area 1. Available RGV: {available_ids}")
            
            # 提取关键信息
            status_info = {
                "robot_id": rgv_id,
                "currentTaskStatusName": matched_rgv.get("currentTaskStatusName", "未知"),
                "charging": matched_rgv.get("charging", False),
                "status": matched_rgv.get("status", "未知"),
                "working": matched_rgv.get("working", False),
                "battery": matched_rgv.get("battery", 0.0),
                "x": matched_rgv.get("x", 0),
                "y": matched_rgv.get("y", 0),
                "currentNodeName": matched_rgv.get("currentNodeName", ""),
                "taskId": matched_rgv.get("taskId", ""),
                "model": matched_rgv.get("model", ""),
                "connection": matched_rgv.get("connection", False),
                "errorInfo": matched_rgv.get("errorInfo", {})
            }
            
            logger.info(f"RGV status retrieved: {status_info['currentTaskStatusName']}, charging={status_info['charging']}")
            return status_info
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get RGV status: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    logger.error(f"Error response: {error_detail}")
                except:
                    logger.error(f"Error response text: {e.response.text}")
            raise
    
    def correct_position(self, storage_x: int, storage_y: int, area_id: int, robot_id: Optional[str] = None) -> Dict[str, Any]:
        """
        校准位置（通过调用WCS校准接口实现）
        
        Args:
            storage_x: 存储X坐标，例如 7
            storage_y: 存储Y坐标，例如 8
            area_id: 区域ID，对应location.z，例如 1
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
        
        Returns:
            包含校准结果的字典，例如:
            {
                "code": 200,
                "message": "请求成功",
                "msg": "请求成功",
                "mapName": "0708S"  # 或 "0708R"，取决于哪个成功
            }
        
        Raises:
            ValueError: 如果robot_id未提供或校准失败
            requests.exceptions.RequestException: 如果API调用失败
        
        Example:
            >>> result = wcs_client.correct_position(storage_x=7, storage_y=8, area_id=1)
            >>> assert result["code"] == 200
        """
        # 使用传入的robot_id或实例的robot_id
        rgv_id_str = robot_id or self.robot_id
        if not rgv_id_str:
            raise ValueError("robot_id must be provided either in __init__ or as parameter")
        
        # 将robot_id转换为数字（去掉前导0）
        # 例如 "0045" -> 45, "0017" -> 17
        try:
            rgv_id = int(rgv_id_str.lstrip('0') or '0')
        except (ValueError, AttributeError):
            raise ValueError(f"Invalid robot_id format: {rgv_id_str}, expected format like '0045' or '0017'")
        
        # 自动确保token有效
        headers = self._get_headers()
        
        # 构建mapName，格式：{storage_x:02d}{storage_y:02d}S 或 R
        map_name_template = f"{storage_x:02d}{storage_y:02d}"
        
        last_error = None
        last_result = None
        
        # 先尝试S，如果成功就返回，否则再试R
        for suffix in ['S', 'R']:
            map_name = f"{map_name_template}{suffix}"
            url = self._build_url("/wcs/engineer/device/manage/position/correction")
            payload = {
                "rgvId": rgv_id,
                "areaId": area_id,
                "mapName": map_name
            }
            
            try:
                logger.info(f"Correcting position: rgv_id={rgv_id}, area_id={area_id}, map_name={map_name}")
                response = requests.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                    proxies={'http': None, 'https': None}
                )
                response.raise_for_status()
                
                result = response.json()
                
                # 判断是否成功：code=200 且 (message="请求成功" 或 msg="请求成功")
                code = result.get("code")
                message = result.get("message", "")
                msg = result.get("msg", "")
                
                if code == 200 and (message == "请求成功" or msg == "请求成功"):
                    logger.info(f"Position correction successful with map_name={map_name}")
                    result["mapName"] = map_name
                    return result
                else:
                    # 保存失败结果，继续尝试下一个后缀
                    last_result = result
                    logger.warning(f"Position correction failed with map_name={map_name}: code={code}, message={message}, msg={msg}")
                    # 继续尝试下一个后缀
                    continue
                    
            except requests.exceptions.RequestException as e:
                # 保存异常信息
                last_error = e
                logger.warning(f"Position correction request failed with map_name={map_name}: {e}")
                # 继续尝试下一个后缀
                continue
        
        # 如果两个后缀都失败了，抛出异常
        error_msg = f"Position correction failed for both 'S' and 'R' suffixes"
        if last_result:
            code = last_result.get("code", "N/A")
            message = last_result.get("message", last_result.get("msg", "N/A"))
            error_msg += f". Last result: code={code}, message={message}"
        elif last_error:
            error_msg += f". Last error: {last_error}"
        
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    def change_model(self, model: str, robot_id: Optional[str] = None, verify: bool = True) -> Dict[str, Any]:
        """
        切换WCS模式
        
        Args:
            model: 模式类型，"SEMIAUTOMATIC"（单机模式）或 "AUTOMATIC"（联机模式）
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
            verify: 是否验证模式切换成功（默认True，等待10秒后校验）
        
        Returns:
            包含切换结果的字典，例如:
            {
                "success": True,
                "model": "SEMIAUTOMATIC",
                "verified": True  # 如果verify=True，表示校验成功
            }
        
        Raises:
            ValueError: 如果robot_id未提供、模式切换失败或验证失败
            requests.exceptions.RequestException: 如果API调用失败
        
        Example:
            >>> result = wcs_client.change_model(model="SEMIAUTOMATIC")
            >>> assert result["success"] == True
        """
        # 验证模式参数
        if model not in ["SEMIAUTOMATIC", "AUTOMATIC"]:
            raise ValueError(f"Invalid model: {model}, must be 'SEMIAUTOMATIC' or 'AUTOMATIC'")
        
        # 使用传入的robot_id或实例的robot_id
        rgv_id_str = robot_id or self.robot_id
        if not rgv_id_str:
            raise ValueError("robot_id must be provided either in __init__ or as parameter")
        
        # 将robot_id转换为数字（去掉前导0）
        try:
            rgv_id = int(rgv_id_str.lstrip('0') or '0')
        except (ValueError, AttributeError):
            raise ValueError(f"Invalid robot_id format: {rgv_id_str}, expected format like '0045' or '0017'")
        
        # 自动确保token有效
        headers = self._get_headers()
        
        # 构建请求体
        url = self._build_url("/wcs/engineer/device/manage/model/change")
        payload = {
            "rgvId": rgv_id,
            "model": model
        }
        
        try:
            logger.info(f"Changing model: rgv_id={rgv_id}, model={model}")
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                proxies={'http': None, 'https': None}
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 检查响应是否成功
            code = result.get("code")
            if code == 200:
                logger.info(f"Model change request sent successfully: {model}")
            else:
                message = result.get("message", result.get("msg", ""))
                raise ValueError(f"Model change failed: code={code}, message={message}")
            
            # 如果不需要验证，直接返回
            if not verify:
                return {"success": True, "model": model, "verified": False}
            
            # 等待10秒后校验模式是否切换成功
            logger.info("Waiting 10 seconds before verifying model change...")
            time.sleep(10)
            
            # 通过get_rgv_status校验模式（固定使用areaId=1）
            status = self.get_rgv_status()
            actual_model = status.get("model", "")
            
            if actual_model == model:
                logger.info(f"Model change verified successfully: {model}")
                return {
                    "success": True,
                    "model": model,
                    "verified": True,
                    "actual_model": actual_model
                }
            else:
                error_msg = f"Model change verification failed: expected {model}, but got {actual_model}"
                logger.error(error_msg)
                raise ValueError(error_msg)
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to change model: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    logger.error(f"Error response: {error_detail}")
                except:
                    logger.error(f"Error response text: {e.response.text}")
            raise
    
    def change_to_semi_automatic(self, robot_id: Optional[str] = None, verify: bool = True) -> Dict[str, Any]:
        """
        切换到单机模式（SEMIAUTOMATIC）
        
        Args:
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
            verify: 是否验证模式切换成功（默认True，等待10秒后校验）
        
        Returns:
            包含切换结果的字典
        
        Example:
            >>> result = wcs_client.change_to_semi_automatic()
            >>> assert result["success"] == True
        """
        return self.change_model(model="SEMIAUTOMATIC", robot_id=robot_id, verify=verify)
    
    def change_to_automatic(self, robot_id: Optional[str] = None, verify: bool = True) -> Dict[str, Any]:
        """
        切换到联机模式（AUTOMATIC）
        
        Args:
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
            verify: 是否验证模式切换成功（默认True，等待10秒后校验）
        
        Returns:
            包含切换结果的字典
        
        Example:
            >>> result = wcs_client.change_to_automatic()
            >>> assert result["success"] == True
        """
        return self.change_model(model="AUTOMATIC", robot_id=robot_id, verify=verify)
    
    def add_manual_task(self, action: str, binno: str, area_id: int, robot_id: Optional[str] = None) -> Dict[str, Any]:
        """
        添加手动任务
        
        Args:
            action: 动作类型，例如 "move", "pick", "unpick" 等
            binno: 货位编号，例如 "0105R"
            area_id: 区域ID，例如 2
            robot_id: 机器人ID，如果不提供则使用初始化时的robot_id
        
        Returns:
            包含任务创建结果的字典，例如:
            {
                "success": True,
                "message": "Manual task added",
                "task_id": "task_12350",
                "rgvId": "0032",
                "action": "move"
            }
        
        Example:
            >>> result = wcs_client.add_manual_task(
            ...     action="move",
            ...     binno="0105R",
            ...     area_id=2
            ... )
            >>> assert result["success"] == True
        """
        # 使用传入的robot_id或实例的robot_id
        rgv_id = robot_id or self.robot_id
        if not rgv_id:
            raise ValueError("robot_id must be provided either in __init__ or as parameter")
        
        # 自动确保token有效
        headers = self._get_headers()
        
        # 构建请求体
        url = self._build_url("/wcs/engineer/device/manage/rgv/add/manual/task")
        payload = {
            "rgvId": rgv_id,
            "action": action,
            "binno": binno,
            "areaId": area_id,
            "floor": area_id  # floor 与 areaId 保持一致
        }
        
        try:
            logger.info(f"Adding manual task: action={action}, binno={binno}, area_id={area_id}, rgv_id={rgv_id}")
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                proxies={'http': None, 'https': None}
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Manual task added successfully: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to add manual task: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    logger.error(f"Error response: {error_detail}")
                except:
                    logger.error(f"Error response text: {e.response.text}")
            raise
