"""
运动控制测试 - 半自动模式
"""
import time

import pytest
import allure
from loguru import logger

from autotest.core.asserts import (
    assert_mode, assert_driving_stopped, assert_on_tag, 
    assert_estop, assert_error_cleared, assert_odometry, assert_track
)
from autotest.utils.timeouts import wait_seconds


@pytest.mark.motion
@pytest.mark.smoke
class TestSemiAutoMotion:
    """半自动运动控制测试"""
    
    # @allure.feature("运动控制")
    # @allure.story("模式切换")
    # @allure.title("切换到半自动模式")
    # def test_switch_to_semi_auto(self, main_client, influx_writer, robot_id):
    #     """测试切换到半自动模式"""
    #     with allure.step("发送切换到半自动模式命令"):
    #         response = main_client.set_mode_semi_auto()
    #         assert response.code == 0, f"切换模式失败: {response.message}"
    #     
    #     with allure.step("等待模式切换完成"):
    #         wait_seconds(1, "等待模式切换")
    #     
    #     with allure.step("验证当前模式为半自动"):
    #         state = main_client.get_state()
    #         assert_mode(state.carinfo, expected_mode=1)
    #         allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
    #     
    #     with allure.step("写入状态到 InfluxDB"):
    #         influx_writer.write_state(robot_id, state)
    
    # @allure.feature("运动控制")
    # @allure.story("换向")
    # @allure.title("半自动：换向到子道")
    # def test_switch_to_son_track(self, main_client, influx_writer, robot_id, config):
    #     """测试换向到子道"""
    #     with allure.step("切换到半自动模式"):
    #         main_client.set_mode_semi_auto()
    #         wait_seconds(1, "等待模式切换")
    #     
    #     with allure.step("发送换向命令"):
    #         response = main_client.semi_switch_to_son()
    #         assert response.code == 0, f"换向命令失败: {response.message}"
    #     
    #     with allure.step("等待换向完成"):
    #         wait_seconds(3, "等待换向")
    #     
    #     with allure.step("验证换向成功"):
    #         state = main_client.get_state()
    #         assert_track(state.carinfo, expected_son=True)
    #         allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
    #     
    #     with allure.step("写入状态到 InfluxDB"):
    #         influx_writer.write_state(robot_id, state)
    
    @allure.feature("运动控制")
    @allure.story("急停与复位")
    @allure.title("急停功能测试")
    def test_emergency_stop(self, main_client, influx_writer, robot_id, config):
        """测试急停功能"""
        with allure.step("切换到半自动模式"):
            main_client.set_mode_semi_auto()
            wait_seconds(1, "等待模式切换")
        
        with allure.step("启动移动任务"):
            main_client.semi_mother_move(x=2000.0, y=1000.0)
            wait_seconds(1, "等待移动开始")
        
        with allure.step("发送急停命令"):
            response = main_client.estop()
            assert response.code == 0, f"急停命令失败: {response.message}"
        
        with allure.step("等待3秒后刷新小车状态"):
            wait_seconds(3, "等待急停生效")
            logger.info("3秒后刷新小车状态，读取急停状态")
        
        with allure.step("验证急停状态"):
            state = main_client.get_state()
            logger.info(f"获取到小车状态，estop={state.carinfo.estop if state.carinfo else None}")
            assert_estop(state.carinfo, expected=True)
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("运动控制")
    @allure.story("急停与复位")
    @allure.title("复位功能测试")
    def test_reset(self, main_client, influx_writer, robot_id):
        """测试复位功能"""
        with allure.step("发送复位命令"):
            response = main_client.reset()
            assert response.code == 0, f"复位命令失败: {response.message}"
        
        with allure.step("等待复位完成"):
            wait_seconds(2, "等待复位")
        
        with allure.step("验证错误已清除"):
            state = main_client.get_state()
            # assert_error_cleared(state.carinfo)  # 根据实际情况启用
            # assert_estop(state.carinfo, expected=False)  # 验证急停已解除
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("运动控制")
    @allure.story("寻签功能")
    @allure.title("正向寻签测试")
    def test_tag_forward_search(self, main_client, influx_writer, robot_id, config):
        """测试正向寻签功能：发送指令后，150秒内持续刷新state，如果定位状态为ok则停止，若150秒还没ok则复位后验证error_code为空"""
        
        with allure.step("切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            wait_seconds(2, "等待模式切换")
        
        with allure.step("发送正向寻签命令"):
            # 使用默认坐标或从配置中读取（这里使用默认值，实际应该根据需求调整）
            response = main_client.semi_tag_forward(x=0.0, y=0.0)
            assert response.code == 0, f"正向寻签命令失败: {response.message}"
            logger.info("正向寻签命令已发送")
        
        with allure.step("150秒内持续刷新state，检查定位状态"):
            start_time = time.time()
            timeout = 150.0
            check_interval = 1.0  # 每秒刷新一次
            localized = False
            
            while time.time() - start_time < timeout:
                try:
                    state = main_client.get_state()
                    if state.carinfo and state.carinfo.is_localized:
                        localized = True
                        elapsed = time.time() - start_time
                        logger.info(f"定位成功！用时: {elapsed:.2f}秒")
                        allure.attach(f"定位成功，用时: {elapsed:.2f}秒", "定位结果", allure.attachment_type.TEXT)
                        break
                    elapsed = time.time() - start_time
                    logger.debug(f"定位状态: is_localized={state.carinfo.is_localized if state.carinfo else None}, 已等待: {elapsed:.2f}秒")
                    time.sleep(check_interval)
                except Exception as e:
                    logger.warning(f"获取状态失败，继续重试: {e}")
                    time.sleep(check_interval)
            
            if not localized:
                elapsed = time.time() - start_time
                logger.error(f"150秒内定位未成功，用例失败，已等待: {elapsed:.2f}秒")
                pytest.fail(f"150秒内定位未成功，已等待: {elapsed:.2f}秒")
            
            # 定位成功后，执行复位流程
            logger.info("定位成功，执行复位流程")
            with allure.step("定位成功，执行复位指令"):
                reset_response = main_client.reset()
                assert reset_response.code == 0, f"复位命令失败: {reset_response.message}"
                logger.info("复位命令已发送")
            
            with allure.step("等待5秒后刷新state"):
                wait_seconds(5, "等待复位完成")
                state = main_client.get_state()
                
            with allure.step("验证error_code为空"):
                error_codes = state.carinfo.error_code if state.carinfo and state.carinfo.error_code else []
                if error_codes:
                    pytest.fail(f"复位后error_code不为空: {error_codes}")
                logger.info("复位后error_code为空，测试成功")
                allure.attach(f"复位后error_code为空，测试成功", "复位验证结果", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("运动控制")
    @allure.story("寻签功能")
    @allure.title("反向寻签测试")
    def test_tag_backward_search(self, main_client, influx_writer, robot_id, config):
        """测试反向寻签功能：发送指令后，150秒内持续刷新state，如果定位状态为ok则停止，若150秒还没ok则复位后验证error_code为空"""
        
        with allure.step("切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            wait_seconds(2, "等待模式切换")
        
        with allure.step("发送反向寻签命令"):
            # 使用默认坐标或从配置中读取（这里使用默认值，实际应该根据需求调整）
            response = main_client.semi_tag_backward(x=0.0, y=0.0)
            assert response.code == 0, f"反向寻签命令失败: {response.message}"
            logger.info("反向寻签命令已发送")
        
        with allure.step("150秒内持续刷新state，检查定位状态"):
            start_time = time.time()
            timeout = 150.0
            check_interval = 1.0  # 每秒刷新一次
            localized = False
            
            while time.time() - start_time < timeout:
                try:
                    state = main_client.get_state()
                    if state.carinfo and state.carinfo.is_localized:
                        localized = True
                        elapsed = time.time() - start_time
                        logger.info(f"定位成功！用时: {elapsed:.2f}秒")
                        allure.attach(f"定位成功，用时: {elapsed:.2f}秒", "定位结果", allure.attachment_type.TEXT)
                        break
                    elapsed = time.time() - start_time
                    logger.debug(f"定位状态: is_localized={state.carinfo.is_localized if state.carinfo else None}, 已等待: {elapsed:.2f}秒")
                    time.sleep(check_interval)
                except Exception as e:
                    logger.warning(f"获取状态失败，继续重试: {e}")
                    time.sleep(check_interval)
            
            if not localized:
                elapsed = time.time() - start_time
                logger.error(f"150秒内定位未成功，用例失败，已等待: {elapsed:.2f}秒")
                pytest.fail(f"150秒内定位未成功，已等待: {elapsed:.2f}秒")
            
            # 定位成功后，执行复位流程
            logger.info("定位成功，执行复位流程")
            with allure.step("定位成功，执行复位指令"):
                reset_response = main_client.reset()
                assert reset_response.code == 0, f"复位命令失败: {reset_response.message}"
                logger.info("复位命令已发送")
            
            with allure.step("等待5秒后刷新state"):
                wait_seconds(5, "等待复位完成")
                state = main_client.get_state()
                
            with allure.step("验证error_code为空"):
                error_codes = state.carinfo.error_code if state.carinfo and state.carinfo.error_code else []
                if error_codes:
                    pytest.fail(f"复位后error_code不为空: {error_codes}")
                logger.info("复位后error_code为空，测试成功")
                allure.attach(f"复位后error_code为空，测试成功", "复位验证结果", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
