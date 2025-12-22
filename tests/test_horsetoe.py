"""
马蹄光电检验测试
"""
import pytest
import allure
from loguru import logger


@pytest.mark.motion
class TestHorseToe:
    """马蹄光电检验测试"""
    
    @allure.feature("马蹄光电")
    @allure.story("主道马蹄")
    @allure.title("主道马蹄光电检验")
    def test_mother_track_horsetoe(self, main_client, influx_writer, robot_id):
        """测试主道马蹄光电"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("检查主道马蹄光电状态"):
            # 马蹄光电状态通常在 carinfo 中，字段名根据实际调整
            if state.carinfo:
                # 假设有 mother_track 字段表示在主道
                on_mother = getattr(state.carinfo, "mother_track", None)
                
                if on_mother is not None:
                    logger.info(f"主道马蹄光电状态: {on_mother}")
                    allure.attach(f"主道状态: {on_mother}", "马蹄光电", allure.attachment_type.TEXT)
                else:
                    logger.warning("主道马蹄光电状态不可用")
            else:
                logger.warning("车辆信息不可用")
                pytest.skip("车辆信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("马蹄光电")
    @allure.story("子道马蹄")
    @allure.title("子道马蹄光电检验")
    def test_son_track_horsetoe(self, main_client, influx_writer, robot_id):
        """测试子道马蹄光电"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("检查子道马蹄光电状态"):
            if state.carinfo:
                # 假设有 son_track 字段表示在子道
                on_son = getattr(state.carinfo, "son_track", None)
                
                if on_son is not None:
                    logger.info(f"子道马蹄光电状态: {on_son}")
                    allure.attach(f"子道状态: {on_son}", "马蹄光电", allure.attachment_type.TEXT)
                else:
                    logger.warning("子道马蹄光电状态不可用")
            else:
                logger.warning("车辆信息不可用")
                pytest.skip("车辆信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)









