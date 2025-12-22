"""
避障测试
"""
import pytest
import allure
from loguru import logger


@pytest.mark.obstacle
class TestObstacle:
    """避障测试"""
    
    @allure.feature("避障")
    @allure.story("四面避障")
    @allure.title("1号面避障测试")
    def test_obstacle_face_1(self, main_client, influx_writer, robot_id):
        """测试 1 号面避障"""
        with allure.step("获取避障数据"):
            state = main_client.get_state()
            
            if state.obsinfo:
                distance = state.obsinfo.mom_forward
                strength = state.obsinfo.mom_forward_strength
                
                logger.info(f"1号面避障距离: {distance}")
                logger.info(f"1号面避障强度: {strength}")
                
                allure.attach(
                    f"距离: {distance}\n强度: {strength}",
                    "1号面避障数据",
                    allure.attachment_type.TEXT
                )
            else:
                logger.warning("避障信息不可用")
                pytest.skip("避障信息不可用")
        
        with allure.step("验证避障功能"):
            # 实际测试中，应该移动小车接近障碍物，然后验证是否停止或减速
            # 这里仅检查数据可用性
            if state.obsinfo and state.obsinfo.mom_forward is not None:
                assert state.obsinfo.mom_forward >= 0, "避障距离应为非负值"
            else:
                logger.warning("跳过避障功能验证（数据不可用）")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("避障")
    @allure.story("四面避障")
    @allure.title("2号面避障测试")
    def test_obstacle_face_2(self, main_client, influx_writer, robot_id):
        """测试 2 号面避障"""
        with allure.step("获取避障数据"):
            state = main_client.get_state()
            
            if state.obsinfo:
                distance = state.obsinfo.mom_backward
                strength = state.obsinfo.mom_backward_strength
                
                logger.info(f"2号面避障距离: {distance}")
                logger.info(f"2号面避障强度: {strength}")
                
                allure.attach(
                    f"距离: {distance}\n强度: {strength}",
                    "2号面避障数据",
                    allure.attachment_type.TEXT
                )
            else:
                logger.warning("避障信息不可用")
                pytest.skip("避障信息不可用")
        
        with allure.step("验证避障功能"):
            if state.obsinfo and state.obsinfo.mom_backward is not None:
                assert state.obsinfo.mom_backward >= 0, "避障距离应为非负值"
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("避障")
    @allure.story("四面避障")
    @allure.title("3号面避障测试")
    def test_obstacle_face_3(self, main_client, influx_writer, robot_id):
        """测试 3 号面避障"""
        with allure.step("获取避障数据"):
            state = main_client.get_state()
            
            if state.obsinfo:
                distance = state.obsinfo.son_forward
                strength = state.obsinfo.son_forward_strength
                
                logger.info(f"3号面避障距离: {distance}")
                logger.info(f"3号面避障强度: {strength}")
                
                allure.attach(
                    f"距离: {distance}\n强度: {strength}",
                    "3号面避障数据",
                    allure.attachment_type.TEXT
                )
            else:
                logger.warning("避障信息不可用")
                pytest.skip("避障信息不可用")
        
        with allure.step("验证避障功能"):
            if state.obsinfo and state.obsinfo.son_forward is not None:
                assert state.obsinfo.son_forward >= 0, "避障距离应为非负值"
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("避障")
    @allure.story("四面避障")
    @allure.title("4号面避障测试")
    def test_obstacle_face_4(self, main_client, influx_writer, robot_id):
        """测试 4 号面避障"""
        with allure.step("获取避障数据"):
            state = main_client.get_state()
            
            if state.obsinfo:
                distance = state.obsinfo.son_backward
                strength = state.obsinfo.son_backward_strength
                
                logger.info(f"4号面避障距离: {distance}")
                logger.info(f"4号面避障强度: {strength}")
                
                allure.attach(
                    f"距离: {distance}\n强度: {strength}",
                    "4号面避障数据",
                    allure.attachment_type.TEXT
                )
            else:
                logger.warning("避障信息不可用")
                pytest.skip("避障信息不可用")
        
        with allure.step("验证避障功能"):
            if state.obsinfo and state.obsinfo.son_backward is not None:
                assert state.obsinfo.son_backward >= 0, "避障距离应为非负值"
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("避障")
    @allure.story("探货避障")
    @allure.title("1号面探货避障测试")
    def test_tof_tray_1(self, main_client, influx_writer, robot_id):
        """测试 1 号面探货避障"""
        with allure.step("获取 TOF 数据"):
            state = main_client.get_state()
            
            if state.tofinfo:
                tray_1 = state.tofinfo.tray_1
                
                logger.info(f"1号面探货距离: {tray_1}")
                allure.attach(f"距离: {tray_1}", "1号面探货数据", allure.attachment_type.TEXT)
            else:
                logger.warning("TOF 信息不可用")
                pytest.skip("TOF 信息不可用")
        
        with allure.step("验证探货功能"):
            if state.tofinfo and state.tofinfo.tray_1 is not None:
                assert state.tofinfo.tray_1 >= 0, "探货距离应为非负值"
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("避障")
    @allure.story("探货避障")
    @allure.title("3号面探货避障测试")
    def test_tof_tray_3(self, main_client, influx_writer, robot_id):
        """测试 3 号面探货避障"""
        with allure.step("获取 TOF 数据"):
            state = main_client.get_state()
            
            if state.tofinfo:
                tray_3 = state.tofinfo.tray_3
                
                logger.info(f"3号面探货距离: {tray_3}")
                allure.attach(f"距离: {tray_3}", "3号面探货数据", allure.attachment_type.TEXT)
            else:
                logger.warning("TOF 信息不可用")
                pytest.skip("TOF 信息不可用")
        
        with allure.step("验证探货功能"):
            if state.tofinfo and state.tofinfo.tray_3 is not None:
                assert state.tofinfo.tray_3 >= 0, "探货距离应为非负值"
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)









