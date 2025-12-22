"""
SSH/SFTP 客户端（用于 OTA 文件分发和远程执行）
"""
import os
from pathlib import Path
from typing import Optional, List, Tuple

import paramiko
from loguru import logger

from autotest.core.config import SSHConfig


class SSHClient:
    """SSH/SFTP 客户端"""
    
    def __init__(self, config: SSHConfig):
        """
        初始化 SSH 客户端
        
        Args:
            config: SSH 配置
        """
        self.config = config
        self.client: Optional[paramiko.SSHClient] = None
        self.sftp: Optional[paramiko.SFTPClient] = None
    
    def connect(self):
        """建立 SSH 连接"""
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # 优先使用密码认证（如果配置了密码）
            if self.config.password:
                logger.info(f"Connecting to {self.config.host} with password")
                self.client.connect(
                    hostname=self.config.host,
                    port=self.config.port,
                    username=self.config.username,
                    password=self.config.password,
                    timeout=10
                )
            # 如果密码未配置，尝试使用密钥认证
            elif self.config.key_file and os.path.exists(os.path.expanduser(self.config.key_file)):
                logger.info(f"Connecting to {self.config.host} with key file: {self.config.key_file}")
                self.client.connect(
                    hostname=self.config.host,
                    port=self.config.port,
                    username=self.config.username,
                    key_filename=os.path.expanduser(self.config.key_file),
                    timeout=10
                )
            else:
                raise ValueError("Neither key_file nor password is provided")
            
            self.sftp = self.client.open_sftp()
            logger.info(f"SSH connected to {self.config.host}:{self.config.port}")
        except Exception as e:
            logger.error(f"Failed to connect SSH: {e}")
            raise
    
    def disconnect(self):
        """断开 SSH 连接"""
        if self.sftp:
            self.sftp.close()
            self.sftp = None
        
        if self.client:
            self.client.close()
            self.client = None
        
        logger.info("SSH disconnected")
    
    def execute(self, command: str, timeout: int = 30) -> Tuple[int, str, str]:
        """
        执行远程命令
        
        Args:
            command: 命令
            timeout: 超时时间（秒）
        
        Returns:
            (exit_code, stdout, stderr)
        """
        if not self.client:
            raise RuntimeError("SSH not connected")
        
        logger.info(f"Executing command: {command}")
        
        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
            exit_code = stdout.channel.recv_exit_status()
            
            stdout_data = stdout.read().decode('utf-8')
            stderr_data = stderr.read().decode('utf-8')
            
            logger.info(f"Command exit code: {exit_code}")
            if stdout_data:
                logger.debug(f"stdout: {stdout_data[:500]}")
            if stderr_data:
                logger.warning(f"stderr: {stderr_data[:500]}")
            
            return exit_code, stdout_data, stderr_data
        except Exception as e:
            logger.error(f"Failed to execute command: {e}")
            raise
    
    def upload_file(self, local_path: str, remote_path: str):
        """
        上传文件
        
        Args:
            local_path: 本地文件路径
            remote_path: 远程文件路径
        """
        if not self.sftp:
            raise RuntimeError("SFTP not connected")
        
        local_file = Path(local_path)
        if not local_file.exists():
            raise FileNotFoundError(f"Local file not found: {local_path}")
        
        logger.info(f"Uploading {local_path} -> {remote_path}")
        
        try:
            # 确保远程目录存在
            remote_dir = os.path.dirname(remote_path)
            if remote_dir:
                self._ensure_remote_dir(remote_dir)
            
            self.sftp.put(local_path, remote_path)
            logger.info(f"Upload completed: {remote_path}")
        except Exception as e:
            logger.error(f"Failed to upload file: {e}")
            raise
    
    def download_file(self, remote_path: str, local_path: str):
        """
        下载文件
        
        Args:
            remote_path: 远程文件路径
            local_path: 本地文件路径
        """
        if not self.sftp:
            raise RuntimeError("SFTP not connected")
        
        logger.info(f"Downloading {remote_path} -> {local_path}")
        
        try:
            # 确保本地目录存在
            local_dir = os.path.dirname(local_path)
            if local_dir:
                os.makedirs(local_dir, exist_ok=True)
            
            self.sftp.get(remote_path, local_path)
            logger.info(f"Download completed: {local_path}")
        except Exception as e:
            logger.error(f"Failed to download file: {e}")
            raise
    
    def _ensure_remote_dir(self, remote_dir: str):
        """确保远程目录存在"""
        try:
            self.sftp.stat(remote_dir)
        except FileNotFoundError:
            # 目录不存在，创建
            logger.debug(f"Creating remote directory: {remote_dir}")
            parent_dir = os.path.dirname(remote_dir)
            if parent_dir:
                self._ensure_remote_dir(parent_dir)
            self.sftp.mkdir(remote_dir)
    
    def file_exists(self, remote_path: str) -> bool:
        """
        检查远程文件是否存在
        
        Args:
            remote_path: 远程文件路径
        
        Returns:
            是否存在
        """
        if not self.sftp:
            raise RuntimeError("SFTP not connected")
        
        try:
            self.sftp.stat(remote_path)
            return True
        except FileNotFoundError:
            return False
    
    def ota_upgrade(self, ota_file: str, remote_ota_dir: str = "/tmp/ota",
                   component: str = "sensor") -> bool:
        """
        OTA 升级
        
        Args:
            ota_file: OTA 文件路径
            remote_ota_dir: 远程 OTA 目录
            component: 组件名称
        
        Returns:
            是否成功
        """
        try:
            # 上传 OTA 文件
            remote_file = f"{remote_ota_dir}/{os.path.basename(ota_file)}"
            self.upload_file(ota_file, remote_file)
            
            # 执行升级命令（根据实际情况调整）
            upgrade_cmd = f"cd {remote_ota_dir} && chmod +x {os.path.basename(ota_file)} && ./{os.path.basename(ota_file)}"
            exit_code, stdout, stderr = self.execute(upgrade_cmd, timeout=60)
            
            if exit_code == 0:
                logger.info(f"OTA upgrade successful for {component}")
                return True
            else:
                logger.error(f"OTA upgrade failed: {stderr}")
                return False
        except Exception as e:
            logger.error(f"OTA upgrade error: {e}")
            return False
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def read_xml_tag(self, xml_path: str, tag_name: str) -> Optional[str]:
        """
        读取 XML 文件中的标签值
        
        Args:
            xml_path: XML 文件路径（远程路径）
            tag_name: 标签名称，如 "compensate_scount1"
        
        Returns:
            标签值（字符串），如果不存在则返回 None
        """
        if not self.sftp:
            raise RuntimeError("SFTP not connected")
        
        try:
            # 下载 XML 文件到临时位置
            import tempfile
            import xml.etree.ElementTree as ET
            
            with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.xml', encoding='utf-8') as tmp_file:
                tmp_path = tmp_file.name
            
            try:
                # 下载文件
                self.download_file(xml_path, tmp_path)
                
                # 解析 XML
                tree = ET.parse(tmp_path)
                root = tree.getroot()
                
                # 查找标签
                for elem in root.iter():
                    if elem.tag == tag_name:
                        value = elem.text if elem.text else ""
                        logger.info(f"Read XML tag {tag_name} = {value}")
                        return value
                
                logger.warning(f"XML tag {tag_name} not found in {xml_path}")
                return None
                    
            finally:
                # 清理临时文件
                import os
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    
        except Exception as e:
            logger.error(f"Failed to read XML tag: {e}")
            return None
    
    def update_xml_tag(self, xml_path: str, tag_name: str, new_value: str) -> bool:
        """
        更新 XML 文件中的标签值
        
        Args:
            xml_path: XML 文件路径（远程路径）
            tag_name: 标签名称，如 "compensate_scount1"
            new_value: 新值
        
        Returns:
            是否成功
        """
        if not self.sftp:
            raise RuntimeError("SFTP not connected")
        
        try:
            # 下载 XML 文件到临时位置
            import tempfile
            import xml.etree.ElementTree as ET
            
            with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.xml', encoding='utf-8') as tmp_file:
                tmp_path = tmp_file.name
            
            try:
                # 下载文件
                self.download_file(xml_path, tmp_path)
                
                # 解析 XML
                tree = ET.parse(tmp_path)
                root = tree.getroot()
                
                # 查找并更新标签
                found = False
                for elem in root.iter():
                    if elem.tag == tag_name:
                        elem.text = str(new_value)
                        found = True
                        logger.info(f"Updated XML tag {tag_name} = {new_value}")
                        break
                
                if not found:
                    # 如果标签不存在，创建它（添加到根元素）
                    new_elem = ET.SubElement(root, tag_name)
                    new_elem.text = str(new_value)
                    logger.info(f"Created XML tag {tag_name} = {new_value}")
                    found = True
                
                if found:
                    # 保存修改后的 XML
                    try:
                        # Python 3.9+ 支持 indent
                        ET.indent(tree, space="  ")
                    except AttributeError:
                        # Python < 3.9，使用基本格式
                        pass
                    tree.write(tmp_path, encoding='utf-8', xml_declaration=True)
                    
                    # 上传回远程服务器
                    self.upload_file(tmp_path, xml_path)
                    
                    logger.info(f"Successfully updated {xml_path}: {tag_name} = {new_value}")
                    return True
                else:
                    logger.error(f"Tag {tag_name} not found in {xml_path}")
                    return False
                    
            finally:
                # 清理临时文件
                import os
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    
        except Exception as e:
            logger.error(f"Failed to update XML tag: {e}")
            return False
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.disconnect()


