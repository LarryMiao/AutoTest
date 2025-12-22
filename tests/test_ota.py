"""
OTA 升级测试
"""
import pytest
import allure
from loguru import logger

from autotest.utils.timeouts import wait_seconds


@pytest.mark.ota
class TestOTA:
    """OTA 升级测试"""
    
    @allure.feature("OTA")
    @allure.story("传感器升级")
    @allure.title("模拟 Hall 传感器 OTA 升级")
    def test_ota_hall_sensor(self, ssh_client, main_client, config):
        """测试 Hall 传感器 OTA 升级（模拟）"""
        # 注意：这是一个示例，实际 OTA 文件路径需要根据现场调整
        ota_file = "ota_files/hall_sensor_v1.1.0.bin"
        expected_version = "1.1.0"
        
        with allure.step("获取升级前版本"):
            state = main_client.get_state()
            old_version = state.hallinfo.version if state.hallinfo else "unknown"
            logger.info(f"升级前 Hall 版本: {old_version}")
            allure.attach(f"升级前版本: {old_version}", "版本信息", allure.attachment_type.TEXT)
        
        with allure.step("执行 OTA 升级（模拟）"):
            # 由于没有真实的 OTA 文件，这里仅模拟流程
            logger.info(f"模拟 Hall 传感器 OTA 升级: {ota_file}")
            # ssh_client.connect()
            # success = ssh_client.ota_upgrade(ota_file, component="hall")
            # ssh_client.disconnect()
            # assert success, "OTA 升级失败"
            
            # 模拟升级成功
            allure.attach("模拟 OTA 升级成功", "升级结果", allure.attachment_type.TEXT)
        
        with allure.step("等待设备重启"):
            wait_seconds(3, "等待设备重启（模拟）")
        
        with allure.step("验证升级后版本"):
            # state = main_client.get_state()
            # new_version = state.hallinfo.version if state.hallinfo else "unknown"
            # logger.info(f"升级后 Hall 版本: {new_version}")
            # assert new_version == expected_version, f"版本不匹配: {new_version} != {expected_version}"
            logger.info("版本验证跳过（模拟）")
    
    @allure.feature("OTA")
    @allure.story("传感器升级")
    @allure.title("模拟避障传感器 OTA 升级")
    def test_ota_obstacle_sensor(self, ssh_client, main_client):
        """测试避障传感器 OTA 升级（模拟）"""
        ota_file = "ota_files/obstacle_sensor_v1.5.1.bin"
        
        with allure.step("获取升级前版本"):
            state = main_client.get_state()
            old_version = state.obsinfo.version if state.obsinfo else "unknown"
            logger.info(f"升级前避障版本: {old_version}")
            allure.attach(f"升级前版本: {old_version}", "版本信息", allure.attachment_type.TEXT)
        
        with allure.step("执行 OTA 升级（模拟）"):
            logger.info(f"模拟避障传感器 OTA 升级: {ota_file}")
            allure.attach("模拟 OTA 升级成功", "升级结果", allure.attachment_type.TEXT)
        
        with allure.step("等待设备重启"):
            wait_seconds(3, "等待设备重启（模拟）")
        
        with allure.step("验证升级后版本"):
            logger.info("版本验证跳过（模拟）")
    
    @allure.feature("OTA")
    @allure.story("传感器升级")
    @allure.title("模拟 TOF 传感器 OTA 升级")
    def test_ota_tof_sensor(self, ssh_client, main_client):
        """测试 TOF 传感器 OTA 升级（模拟）"""
        ota_file = "ota_files/tof_sensor_v2.0.2.bin"
        
        with allure.step("获取升级前版本"):
            state = main_client.get_state()
            old_version = state.tofinfo.version if state.tofinfo else "unknown"
            logger.info(f"升级前 TOF 版本: {old_version}")
            allure.attach(f"升级前版本: {old_version}", "版本信息", allure.attachment_type.TEXT)
        
        with allure.step("执行 OTA 升级（模拟）"):
            logger.info(f"模拟 TOF 传感器 OTA 升级: {ota_file}")
            allure.attach("模拟 OTA 升级成功", "升级结果", allure.attachment_type.TEXT)
        
        with allure.step("等待设备重启"):
            wait_seconds(3, "等待设备重启（模拟）")
        
        with allure.step("验证升级后版本"):
            logger.info("版本验证跳过（模拟）")
    
    @allure.feature("OTA")
    @allure.story("Hall 标定")
    @allure.title("Hall 升级后零偏标定")
    def test_hall_calibration_after_ota(self, main_client, config):
        """测试 Hall 升级后零偏标定"""
        with allure.step("切换到手动模式"):
            main_client.set_mode_manual()
            wait_seconds(1, "等待模式切换")
        
        with allure.step("移动到标定区（模拟）"):
            logger.info("模拟移动到标定区")
            wait_seconds(2, "移动到标定区")
        
        with allure.step("执行零偏标定（模拟）"):
            logger.info("模拟执行 Hall 零偏标定")
            wait_seconds(2, "零偏标定")
        
        with allure.step("切换到半自动模式"):
            main_client.set_mode_semi_auto()
            wait_seconds(1, "等待模式切换")
        
        with allure.step("执行寻签测试"):
            response = main_client.semi_tag_forward()
            assert response.code == 0, f"寻签失败: {response.message}"
            
            wait_seconds(config.test.wait_move_sec, "等待寻签")
            main_client.wait_driving_stopped(timeout=30)
            
            state = main_client.get_state()
            logger.info(f"寻签后状态: on_tag={state.carinfo.on_tag if state.carinfo else 'N/A'}")









