"""
WiFi信号监控器 - 后台ping监控
"""
import threading
import subprocess
import platform
import re
import time
from typing import List, Optional, Dict
from collections import deque
from loguru import logger


class PingMonitor:
    """Ping监控器，在后台持续ping目标IP"""
    
    def __init__(self, target_ip: str, interval: float = 0.5):
        """
        初始化Ping监控器
        
        Args:
            target_ip: 目标IP地址
            interval: ping间隔（秒），默认0.5秒
        """
        self.target_ip = target_ip
        self.interval = interval
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        self.ping_results: deque = deque(maxlen=10000)  # 最多保存10000个结果
        self.system = platform.system().lower()
        
    def start(self):
        """启动ping监控线程"""
        if self.running:
            logger.warning("Ping监控器已在运行")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._ping_loop, daemon=True)
        self.thread.start()
        logger.info(f"Ping监控器已启动，目标: {self.target_ip}, 间隔: {self.interval}秒")
    
    def stop(self):
        """停止ping监控线程"""
        if not self.running:
            return
        
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        logger.info("Ping监控器已停止")
    
    def _ping_loop(self):
        """Ping循环，在后台线程中运行"""
        while self.running:
            try:
                start_time = time.time()
                latency = self._single_ping()
                elapsed = time.time() - start_time
                
                with self.lock:
                    self.ping_results.append({
                        "timestamp": start_time,
                        "latency": latency,
                        "success": latency is not None
                    })
                
                # 计算需要等待的时间，确保间隔为interval
                sleep_time = max(0, self.interval - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
            except Exception as e:
                logger.error(f"Ping监控器错误: {e}")
                time.sleep(self.interval)
    
    def _single_ping(self) -> Optional[float]:
        """
        执行单次ping
        
        Returns:
            延迟时间（毫秒），失败返回None
        """
        try:
            if self.system == "windows":
                cmd = ["ping", "-n", "1", "-w", "1000", self.target_ip]
            else:
                cmd = ["ping", "-c", "1", "-W", "1", self.target_ip]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0:
                # 解析ping输出获取延迟
                latency = self._parse_ping_latency(result.stdout)
                return latency
            else:
                return None
        except subprocess.TimeoutExpired:
            return None
        except Exception as e:
            logger.debug(f"Ping失败: {e}")
            return None
    
    def _parse_ping_latency(self, output: str) -> Optional[float]:
        """
        从ping输出中解析延迟时间
        
        Returns:
            延迟（毫秒），解析失败返回None
        """
        try:
            if self.system == "windows":
                # Windows格式: 来自 10.12.12.1 的回复: 字节=32 时间=1ms TTL=64
                match = re.search(r'时间[=<](\d+)ms', output)
                if not match:
                    match = re.search(r'时间[=<](\d+)', output)
                if match:
                    return float(match.group(1))
            else:
                # Linux/Mac格式: 64 bytes from 10.12.12.1: icmp_seq=0 ttl=64 time=1.234 ms
                match = re.search(r'time=([\d.]+)\s*ms', output)
                if match:
                    return float(match.group(1))
        except Exception as e:
            logger.debug(f"解析ping延迟失败: {e}")
        
        return None
    
    def get_statistics(self) -> Dict:
        """
        获取ping统计信息
        
        Returns:
            包含统计信息的字典
        """
        with self.lock:
            if not self.ping_results:
                return {
                    "total_count": 0,
                    "success_count": 0,
                    "fail_count": 0,
                    "success_rate": 0.0,
                    "avg_latency_ms": 0.0,
                    "min_latency_ms": 0.0,
                    "max_latency_ms": 0.0,
                    "latencies": []
                }
            
            latencies = [r["latency"] for r in self.ping_results if r["success"] and r["latency"] is not None]
            success_count = len(latencies)
            total_count = len(self.ping_results)
            fail_count = total_count - success_count
            
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
                min_latency = min(latencies)
                max_latency = max(latencies)
            else:
                avg_latency = 0.0
                min_latency = 0.0
                max_latency = 0.0
            
            success_rate = (success_count / total_count * 100) if total_count > 0 else 0.0
            
            return {
                "total_count": total_count,
                "success_count": success_count,
                "fail_count": fail_count,
                "success_rate": success_rate,
                "avg_latency_ms": avg_latency,
                "min_latency_ms": min_latency,
                "max_latency_ms": max_latency,
                "latencies": latencies
            }
    
    def clear_results(self):
        """清空ping结果"""
        with self.lock:
            self.ping_results.clear()


class SSHPingMonitor(PingMonitor):
    """通过SSH在远端设备上执行ping的监控器"""

    def __init__(self, ssh_client, target_ip: str, interval: float = 0.5):
        super().__init__(target_ip=target_ip, interval=interval)
        self.ssh_client = ssh_client
        self.system = "linux"  # 远端大概率为Linux，按Linux解析

    def _single_ping(self) -> Optional[float]:
        try:
            # -c 1 发送1个包，-W 1 等待1秒
            cmd = f"ping -c 1 -W 1 {self.target_ip}"
            exit_code, stdout, stderr = self.ssh_client.execute(cmd, timeout=3)
            if exit_code == 0:
                return self._parse_ping_latency(stdout)
            return None
        except Exception as e:
            logger.debug(f"SSH ping失败: {e}")
            return None
