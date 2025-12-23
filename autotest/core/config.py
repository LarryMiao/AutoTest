"""
配置管理模块
"""
import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class RobotConfig(BaseSettings):
    """机器人配置"""
    base_url: str = Field(default="http://10.12.13.89:9999")
    robot_id: str = Field(default="0089")

    class Config:
        env_prefix = "ROBOT_"


class InfluxDBConfig(BaseSettings):
    """InfluxDB 配置"""
    enable: bool = Field(default=True)
    url: str = Field(default="http://10.12.13.118:8086")
    org: str = Field(default="zk")
    token: str = Field(default="YOUR_TOKEN")
    bucket: str = Field(default="rgv")
    
    # v1.x 兼容
    v1_compat: bool = Field(default=False)
    host: str = Field(default="10.12.13.118")
    port: int = Field(default=8086)
    username: str = Field(default="admin")
    password: str = Field(default="11111")
    database: str = Field(default="rgv")

    class Config:
        env_prefix = "INFLUXDB_"


class MySQLConfig(BaseSettings):
    """MySQL 配置"""
    enable: bool = Field(default=True)
    host: str = Field(default="10.12.13.118")
    port: int = Field(default=3306)
    user: str = Field(default="ss")
    password: str = Field(default="2CFXyJcU@Ks0")
    db: str = Field(default="autotest")

    class Config:
        env_prefix = "MYSQL_"


class DingTalkConfig(BaseSettings):
    """钉钉配置"""
    enable: bool = Field(default=True)
    webhook: str = Field(default="")
    secret: str = Field(default="")

    class Config:
        env_prefix = "DINGTALK_"


class SSHConfig(BaseSettings):
    """SSH 配置"""
    host: str = Field(default="10.12.12.61")
    port: int = Field(default=22)
    username: str = Field(default="linaro")
    password: str = Field(default="")
    key_file: str = Field(default="~/.ssh/id_rsa")

    class Config:
        env_prefix = "SSH_"


class WCSConfig(BaseSettings):
    """WCS 配置"""
    base_url: Optional[str] = Field(default=None)
    host: str = Field(default="10.12.13.118")
    port: int = Field(default=8080)
    username: str = Field(default="zikoo")
    password: str = Field(default="Zikoo@123")

    class Config:
        env_prefix = "WCS_"


class WebConfig(BaseSettings):
    """Web 配置"""
    host: str = Field(default="localhost")
    port: int = Field(default=8000)
    base_url: Optional[str] = Field(default=None)  # 如果设置了base_url，优先使用base_url

    class Config:
        env_prefix = "WEB_"


class TestConfig(BaseSettings):
    """测试配置"""
    odom_tol_mm: int = Field(default=2)
    calib_tol_mm: int = Field(default=3)
    wait_move_sec: int = Field(default=2)
    ping_target: str = Field(default="10.12.12.1")
    ping_count: int = Field(default=30)

    class Config:
        env_prefix = "TEST_"


class VersionConfig:
    """版本配置"""
    def __init__(self, version_config_path: Optional[str] = None):
        if version_config_path is None:
            # 从项目根目录查找 version_config.yaml
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent
            default_config = project_root / "configs" / "version_config.yaml"
            self._config_path = str(default_config.resolve())
        else:
            self._config_path = version_config_path
        
        self._config_data = self._load_yaml()
        
        # 从配置文件读取版本号，如果没有则使用默认值
        self.main_version: str = self._config_data.get("main_version", "")
        self.slave_version: str = self._config_data.get("slave_version", "")
        self.tray_version: str = self._config_data.get("tray_version", "")
        self.hall_version: str = self._config_data.get("hall_version", "")
        self.led_version: str = self._config_data.get("led_version", "")
        self.obs_version: str = self._config_data.get("obs_version", "")
        self.obs1_version: str = self._config_data.get("obs1_version", "")
        self.obs2_version: str = self._config_data.get("obs2_version", "")
    
    def _load_yaml(self) -> dict:
        """加载版本配置 YAML 文件"""
        config_file = Path(self._config_path)
        if not config_file.exists():
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Version config file not found: {config_file.absolute()}")
            return {}
        
        with open(config_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            return data


class AppConfig:
    """应用配置"""
    
    def __init__(self, config_path: Optional[str] = None):
        # 如果没有指定路径，使用默认路径（相对于项目根目录）
        if config_path is None:
            # 尝试从当前文件位置推导项目根目录
            # config.py 在 autotest/core/ 目录下，所以项目根目录是上两级
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent
            default_config = project_root / "configs" / "config.yaml"
            self._config_path = str(default_config.resolve())
        else:
            self._config_path = config_path
        
        self._config_data = self._load_yaml()
        
        # 初始化各个配置项（环境变量优先级高于 YAML）
        robot_data = self._config_data.get("robot", {})
        self.robot = RobotConfig(**robot_data)
        
        influxdb_data = self._config_data.get("influxdb", {})
        self.influxdb = InfluxDBConfig(**influxdb_data)
        
        mysql_data = self._config_data.get("mysql", {})
        self.mysql = MySQLConfig(**mysql_data)
        
        dingtalk_data = self._config_data.get("dingtalk", {})
        self.dingtalk = DingTalkConfig(**dingtalk_data)
        
        ssh_data = self._config_data.get("ssh", {})
        self.ssh = SSHConfig(**ssh_data)
        
        wcs_data = self._config_data.get("wcs", {})
        self.wcs = WCSConfig(**wcs_data)
        
        web_data = self._config_data.get("web", {})
        self.web = WebConfig(**web_data)
        
        test_data = self._config_data.get("test", {})
        self.test = TestConfig(**test_data)
        
        # 加载版本配置（从独立的 version_config.yaml 文件）
        self.version = VersionConfig()
    
    def _load_yaml(self) -> dict:
        """加载 YAML 配置文件"""
        config_file = Path(self._config_path)
        if not config_file.exists():
            # 添加警告日志，方便调试
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Config file not found: {config_file.absolute()}")
            return {}
        
        with open(config_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            # 添加调试日志
            import logging
            logger = logging.getLogger(__name__)
            logger.debug(f"Loaded config from: {config_file.absolute()}, dingtalk config: {data.get('dingtalk', {})}")
            return data


# 全局配置实例
_config: Optional[AppConfig] = None


def get_config(config_path: Optional[str] = None) -> AppConfig:
    """获取配置实例（单例）"""
    global _config
    if _config is None:
        _config = AppConfig(config_path)
    return _config


def reload_config(config_path: Optional[str] = None):
    """重新加载配置"""
    global _config
    _config = AppConfig(config_path)
    return _config
