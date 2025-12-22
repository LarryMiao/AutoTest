"""
网络质量测试
"""
import subprocess
import re
import platform

import pytest
import allure
from loguru import logger


@pytest.mark.network
@pytest.mark.smoke
class TestNetwork:
    """网络质量测试"""
    
    @allure.feature("网络质量")
    @allure.story("Ping 测试")
    @allure.title("网络 RTT 和丢包率测试")
    def test_network_quality(self, config, influx_writer, robot_id):
        """测试网络质量（RTT 和丢包率）"""
        target = config.test.ping_target
        count = config.test.ping_count
        
        with allure.step(f"Ping {target} {count} 次"):
            try:
                # 根据操作系统选择 ping 命令
                system = platform.system().lower()
                if system == "windows":
                    cmd = ["ping", "-n", str(count), target]
                else:
                    cmd = ["ping", "-c", str(count), target]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=count + 10
                )
                
                stdout = result.stdout
                allure.attach(stdout, "Ping 输出", allure.attachment_type.TEXT)
                logger.debug(f"Ping output:\n{stdout}")
            except subprocess.TimeoutExpired:
                logger.error("Ping 命令超时")
                pytest.fail("Ping 命令超时")
            except Exception as e:
                logger.error(f"Ping 命令失败: {e}")
                pytest.fail(f"Ping 命令失败: {e}")
        
        with allure.step("解析 Ping 结果"):
            avg_rtt_ms, loss_pct = self._parse_ping_output(stdout, system)
            
            logger.info(f"平均 RTT: {avg_rtt_ms:.2f} ms")
            logger.info(f"丢包率: {loss_pct:.2f}%")
            
            allure.attach(
                f"平均 RTT: {avg_rtt_ms:.2f} ms\n丢包率: {loss_pct:.2f}%",
                "网络质量统计",
                allure.attachment_type.TEXT
            )
        
        with allure.step("断言网络质量"):
            # RTT 应小于 100ms
            assert avg_rtt_ms < 100, f"RTT 过高: {avg_rtt_ms:.2f} ms"
            
            # 丢包率应小于 5%
            assert loss_pct < 5.0, f"丢包率过高: {loss_pct:.2f}%"
        
        with allure.step("写入网络数据到 InfluxDB"):
            influx_writer.write_network(robot_id, avg_rtt_ms, loss_pct)
    
    def _parse_ping_output(self, output: str, system: str) -> tuple:
        """
        解析 Ping 输出
        
        Returns:
            (avg_rtt_ms, loss_pct)
        """
        avg_rtt_ms = 0.0
        loss_pct = 0.0
        
        if system == "windows":
            # Windows 格式
            # 丢失 = 0 (0% 丢失)
            loss_match = re.search(r'(\d+)%\s*(?:丢失|loss)', output, re.IGNORECASE)
            if loss_match:
                loss_pct = float(loss_match.group(1))
            
            # 平均 = 1ms
            rtt_match = re.search(r'平均\s*=\s*(\d+)ms', output)
            if not rtt_match:
                rtt_match = re.search(r'Average\s*=\s*(\d+)ms', output, re.IGNORECASE)
            if rtt_match:
                avg_rtt_ms = float(rtt_match.group(1))
        else:
            # Linux/Mac 格式
            # 30 packets transmitted, 30 received, 0% packet loss
            loss_match = re.search(r'(\d+(?:\.\d+)?)%\s+packet\s+loss', output)
            if loss_match:
                loss_pct = float(loss_match.group(1))
            
            # rtt min/avg/max/mdev = 1.234/2.345/3.456/0.567 ms
            rtt_match = re.search(r'rtt\s+min/avg/max/mdev\s+=\s+[\d.]+/([\d.]+)/', output)
            if not rtt_match:
                # 或者 round-trip min/avg/max = 1.234/2.345/3.456 ms
                rtt_match = re.search(r'round-trip.*=\s+[\d.]+/([\d.]+)/', output)
            if rtt_match:
                avg_rtt_ms = float(rtt_match.group(1))
        
        return avg_rtt_ms, loss_pct









