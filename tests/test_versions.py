"""
版本检验测试
"""
import pytest
import allure
from loguru import logger

from autotest.core.asserts import assert_version


@pytest.mark.version
@pytest.mark.smoke
class TestVersions:
    """版本检验测试"""
    
    @allure.feature("版本检验")
    @allure.story("主控版本")
    @allure.title("主控版本检验")
    def test_main_version(self, main_client, influx_writer, robot_id, config):
        """测试主控版本"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证主控版本"):
            if state.carinfo and state.carinfo.main_version:
                actual_version = state.carinfo.main_version
                expected_version = config.version.main_version
                
                logger.info(f"主控版本 - 期望: {expected_version}, 实际: {actual_version}")
                allure.attach(f"主控版本 - 期望: {expected_version}\n实际: {actual_version}", "版本信息", allure.attachment_type.TEXT)
                
                if expected_version:
                    assert_version(actual_version, expected_version, component="主控")
                else:
                    logger.warning("配置文件中未设置主控版本期望值，跳过版本校验")
            else:
                logger.warning("主控版本信息不可用")
                pytest.skip("主控版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("从控版本")
    @allure.title("从控版本检验")
    def test_slave_version(self, main_client, influx_writer, robot_id, config):
        """测试从控版本"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证从控版本"):
            if state.carinfo and state.carinfo.slave_version:
                actual_version = state.carinfo.slave_version
                expected_version = config.version.slave_version
                
                logger.info(f"从控版本 - 期望: {expected_version}, 实际: {actual_version}")
                allure.attach(f"从控版本 - 期望: {expected_version}\n实际: {actual_version}", "版本信息", allure.attachment_type.TEXT)
                
                if expected_version:
                    assert_version(actual_version, expected_version, component="从控")
                else:
                    logger.warning("配置文件中未设置从控版本期望值，跳过版本校验")
            else:
                logger.warning("从控版本信息不可用")
                pytest.skip("从控版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("传感器版本")
    @allure.title("托盘传感器版本检验")
    def test_tray_version(self, main_client, influx_writer, robot_id, config):
        """测试托盘传感器版本（tray_version）"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证托盘传感器版本"):
            if state.tofinfo and state.tofinfo.tray_version:
                actual_version = state.tofinfo.tray_version
                expected_version = config.version.tray_version
                
                logger.info(f"托盘传感器版本 - 期望: {expected_version}, 实际: {actual_version}")
                allure.attach(f"托盘传感器版本 - 期望: {expected_version}\n实际: {actual_version}", "版本信息", allure.attachment_type.TEXT)
                
                if expected_version:
                    assert_version(actual_version, expected_version, component="托盘传感器")
                else:
                    logger.warning("配置文件中未设置托盘传感器版本期望值，跳过版本校验")
            else:
                logger.warning("托盘传感器版本信息不可用")
                pytest.skip("托盘传感器版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("传感器版本")
    @allure.title("Hall 传感器版本检验")
    def test_hall_version(self, main_client, influx_writer, robot_id, config):
        """测试 Hall 传感器版本（hall_version）"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证 Hall 传感器版本"):
            if state.hallinfo and state.hallinfo.hall_version:
                actual_version = state.hallinfo.hall_version
                expected_version = config.version.hall_version
                
                logger.info(f"Hall 传感器版本 - 期望: {expected_version}, 实际: {actual_version}")
                allure.attach(f"Hall 传感器版本 - 期望: {expected_version}\n实际: {actual_version}", "版本信息", allure.attachment_type.TEXT)
                
                if expected_version:
                    assert_version(actual_version, expected_version, component="Hall传感器")
                else:
                    logger.warning("配置文件中未设置Hall传感器版本期望值，跳过版本校验")
            else:
                logger.warning("Hall 传感器版本信息不可用")
                pytest.skip("Hall 传感器版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("传感器版本")
    @allure.title("TOF 传感器版本检验（兼容旧字段）")
    @pytest.mark.skip(reason="已合并为托盘传感器版本检验，仅保留托盘传感器版本检验")
    def test_tof_version(self, main_client, influx_writer, robot_id):
        """测试 TOF 传感器版本（使用旧的version字段，向后兼容）"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证 TOF 版本"):
            # 优先使用 tray_version，如果没有则使用 version（向后兼容）
            actual_version = None
            if state.tofinfo:
                actual_version = state.tofinfo.tray_version or (state.tofinfo.version if hasattr(state.tofinfo, 'version') else None)
            
            if actual_version:
                logger.info(f"TOF 版本: {actual_version}")
                allure.attach(f"TOF 版本: {actual_version}", "版本信息", allure.attachment_type.TEXT)
            else:
                logger.warning("TOF 版本信息不可用")
                pytest.skip("TOF 版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("传感器版本")
    @allure.title("避障传感器版本检验")
    def test_obs_version(self, main_client, influx_writer, robot_id):
        """测试避障传感器版本"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证避障传感器版本"):
            if state.obsinfo and state.obsinfo.version:
                actual_version = state.obsinfo.version
                
                logger.info(f"避障传感器版本: {actual_version}")
                allure.attach(f"避障传感器版本: {actual_version}", "版本信息", allure.attachment_type.TEXT)
            else:
                logger.warning("避障传感器版本信息不可用")
                pytest.skip("避障传感器版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("地图版本")
    @allure.title("地图版本检验")
    def test_map_version(self, main_client, influx_writer, robot_id):
        """测试地图版本"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("验证地图版本"):
            if state.carinfo and state.carinfo.map_version:
                actual_version = state.carinfo.map_version
                
                logger.info(f"地图版本: {actual_version}")
                allure.attach(f"地图版本: {actual_version}", "版本信息", allure.attachment_type.TEXT)
            else:
                logger.warning("地图版本信息不可用")
                pytest.skip("地图版本信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("版本检验")
    @allure.story("程序节点校验")
    @allure.title("程序节点校验")
    def test_all_versions(self, main_client, config):
        """综合检查所有组件版本"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        versions_info = []
        
        with allure.step("收集所有版本信息"):
            if state.carinfo:
                if state.carinfo.main_version:
                    versions_info.append(f"主控: {state.carinfo.main_version}")
                if state.carinfo.slave_version:
                    versions_info.append(f"从控: {state.carinfo.slave_version}")
                if state.carinfo.map_version:
                    versions_info.append(f"地图: {state.carinfo.map_version}")
            
            if state.tofinfo:
                if state.tofinfo.tray_version:
                    versions_info.append(f"托盘传感器: {state.tofinfo.tray_version}")
                elif hasattr(state.tofinfo, 'version') and state.tofinfo.version:
                    versions_info.append(f"TOF: {state.tofinfo.version}")
            
            if state.obsinfo and state.obsinfo.version:
                versions_info.append(f"避障: {state.obsinfo.version}")
            
            if state.hallinfo:
                if state.hallinfo.hall_version:
                    versions_info.append(f"Hall传感器: {state.hallinfo.hall_version}")
                elif hasattr(state.hallinfo, 'version') and state.hallinfo.version:
                    versions_info.append(f"Hall: {state.hallinfo.version}")
        
        with allure.step("展示版本汇总"):
            versions_text = "\n".join(versions_info) if versions_info else "无版本信息"
            logger.info(f"版本汇总:\n{versions_text}")
            allure.attach(versions_text, "版本汇总", allure.attachment_type.TEXT)
        
        assert len(versions_info) > 0, "未获取到任何版本信息"






