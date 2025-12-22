"""
生产自动化测试
包含完整的生产测试流程
"""
import pytest
import allure
from loguru import logger
from pathlib import Path
import yaml
from urllib.parse import urlparse

from autotest.utils.timeouts import wait_seconds, execute_action_and_wait
from autotest.core.config import VersionConfig
from autotest.clients.ssh_client import SSHClient


@pytest.mark.production
class TestProductionAuto:
    """生产自动化测试类"""
    
    # @allure.feature("生产自动化测试")
    # @allure.story("OTA升级")
    # @allure.title("OTA升级测试")
    # def test_ota_upgrade(self, main_client, ssh_client, influx_writer, robot_id, config):
    #     """OTA升级测试"""
    #     # TODO: 待实现详细步骤
    #     with allure.step("准备OTA升级"):
    #         logger.info("准备OTA升级...")
    #         # 待实现：获取当前版本、准备OTA文件等
    #     
    #     with allure.step("执行OTA升级"):
    #         logger.info("执行OTA升级...")
    #         # 待实现：执行OTA升级流程
    #     
    #     with allure.step("验证升级结果"):
    #         logger.info("验证升级结果...")
    #         # 待实现：验证升级后的版本
    
    @allure.feature("生产自动化测试")
    @allure.story("版本检查")
    @allure.title("各软件版本检查")
    def test_software_versions(self, main_client, influx_writer, robot_id, config):
        """各软件版本检查
        
        测试步骤：
        1. 加载version_config.yaml配置文件
        2. 获取state中的实际版本信息
        3. 比较配置文件和state中的版本是否一致
        4. 验证以下版本：
           - main_version（主控版本）
           - tray_version（托盘传感器版本）
           - hall_version（霍尔传感器版本）
           - led_version（灯板版本）
           - obs_version（避障主控版本）
           - obs1_version和obs2_version（避障传感器版本，必须两个都对）
        """
        with allure.step("加载version_config.yaml配置文件"):
            version_config = VersionConfig()
            logger.info(f"已加载版本配置文件: {version_config._config_path}")
            
            # 记录配置中的版本
            config_main_version = version_config.main_version
            config_tray_version = version_config.tray_version
            config_hall_version = version_config.hall_version
            config_led_version = version_config.led_version
            config_obs_version = version_config.obs_version
            config_obs1_version = version_config.obs1_version
            config_obs2_version = version_config.obs2_version
            
            config_info = f"""
配置文件版本：
- main_version: {config_main_version}
- tray_version: {config_tray_version}
- hall_version: {config_hall_version}
- led_version: {config_led_version}
- obs_version: {config_obs_version}
- obs1_version: {config_obs1_version}
- obs2_version: {config_obs2_version}
            """
            logger.info(f"配置文件版本:\n{config_info}")
            allure.attach(config_info, "配置文件版本", allure.attachment_type.TEXT)
        
        with allure.step("获取state中的实际版本信息"):
            state = main_client.get_state()
            
            # 从state中获取版本
            actual_main_version = state.carinfo.main_version if state.carinfo else None
            actual_tray_version = state.tofinfo.tray_version if state.tofinfo else None
            actual_hall_version = state.hallinfo.hall_version if state.hallinfo else None
            actual_led_version = state.carinfo.led_version if state.carinfo else None
            actual_obs_version = state.obsinfo.obs_version if state.obsinfo else None
            actual_obs1_version = state.carinfo.obs1_version if state.carinfo else None
            actual_obs2_version = state.carinfo.obs2_version if state.carinfo else None
            
            state_info = f"""
State中的版本：
- main_version: {actual_main_version}
- tray_version: {actual_tray_version}
- hall_version: {actual_hall_version}
- led_version: {actual_led_version}
- obs_version: {actual_obs_version}
- obs1_version: {actual_obs1_version}
- obs2_version: {actual_obs2_version}
            """
            logger.info(f"State中的版本:\n{state_info}")
            allure.attach(state_info, "State中的版本", allure.attachment_type.TEXT)
        
        with allure.step("比较版本一致性"):
            errors = []
            
            # 验证main_version
            if not config_main_version:
                errors.append("配置文件中 main_version 为空，无法验证")
            elif actual_main_version is None:
                errors.append("State中 main_version 为 None，无法验证")
            elif actual_main_version != config_main_version:
                errors.append(f"main_version 不一致: 配置={config_main_version}, 实际={actual_main_version}")
            else:
                logger.info(f"✓ main_version 一致: {config_main_version}")
            
            # 验证tray_version
            if not config_tray_version:
                errors.append("配置文件中 tray_version 为空，无法验证")
            elif actual_tray_version is None:
                errors.append("State中 tray_version 为 None，无法验证")
            elif actual_tray_version != config_tray_version:
                errors.append(f"tray_version 不一致: 配置={config_tray_version}, 实际={actual_tray_version}")
            else:
                logger.info(f"✓ tray_version 一致: {config_tray_version}")
            
            # 验证hall_version
            if not config_hall_version:
                errors.append("配置文件中 hall_version 为空，无法验证")
            elif actual_hall_version is None:
                errors.append("State中 hall_version 为 None，无法验证")
            elif actual_hall_version != config_hall_version:
                errors.append(f"hall_version 不一致: 配置={config_hall_version}, 实际={actual_hall_version}")
            else:
                logger.info(f"✓ hall_version 一致: {config_hall_version}")
            
            # 验证led_version
            if not config_led_version:
                errors.append("配置文件中 led_version 为空，无法验证")
            elif actual_led_version is None:
                errors.append("State中 led_version 为 None，无法验证")
            elif actual_led_version != config_led_version:
                errors.append(f"led_version 不一致: 配置={config_led_version}, 实际={actual_led_version}")
            else:
                logger.info(f"✓ led_version 一致: {config_led_version}")
            
            # 验证obs_version（避障主控版本）
            if not config_obs_version:
                errors.append("配置文件中 obs_version 为空，无法验证")
            elif actual_obs_version is None:
                errors.append("State中 obs_version 为 None，无法验证")
            elif actual_obs_version != config_obs_version:
                errors.append(f"避障主控版本(obs_version) 不一致: 配置={config_obs_version}, 实际={actual_obs_version}")
            else:
                logger.info(f"✓ 避障主控版本(obs_version) 一致: {config_obs_version}")
            
            # 验证避障传感器版本（obs1_version和obs2_version必须都对）
            obs_sensor_errors = []
            obs1_ok = False
            obs2_ok = False
            
            # 验证obs1_version
            if config_obs1_version == "":
                # 如果配置为空字符串，则允许state中也为空或None
                if actual_obs1_version and actual_obs1_version != "":
                    obs_sensor_errors.append(f"obs1_version 不一致: 配置为空, 实际={actual_obs1_version}")
                else:
                    obs1_ok = True
                    logger.info(f"✓ obs1_version 一致: 配置为空, 实际={actual_obs1_version}")
            elif actual_obs1_version is None:
                obs_sensor_errors.append("State中 obs1_version 为 None，无法验证")
            elif actual_obs1_version != config_obs1_version:
                obs_sensor_errors.append(f"obs1_version 不一致: 配置={config_obs1_version}, 实际={actual_obs1_version}")
            else:
                obs1_ok = True
                logger.info(f"✓ obs1_version 一致: {config_obs1_version}")
            
            # 验证obs2_version
            if config_obs2_version == "":
                # 如果配置为空字符串，则允许state中也为空或None
                if actual_obs2_version and actual_obs2_version != "":
                    obs_sensor_errors.append(f"obs2_version 不一致: 配置为空, 实际={actual_obs2_version}")
                else:
                    obs2_ok = True
                    logger.info(f"✓ obs2_version 一致: 配置为空, 实际={actual_obs2_version}")
            elif actual_obs2_version is None:
                obs_sensor_errors.append("State中 obs2_version 为 None，无法验证")
            elif actual_obs2_version != config_obs2_version:
                obs_sensor_errors.append(f"obs2_version 不一致: 配置={config_obs2_version}, 实际={actual_obs2_version}")
            else:
                obs2_ok = True
                logger.info(f"✓ obs2_version 一致: {config_obs2_version}")
            
            # 避障传感器版本必须两个都对
            if obs1_ok and obs2_ok:
                logger.info(f"✓ 避障传感器版本检查通过: obs1_version和obs2_version都正确")
            else:
                if obs_sensor_errors:
                    errors.append(f"避障传感器版本检查失败: {'; '.join(obs_sensor_errors)}")
                else:
                    errors.append("避障传感器版本检查失败: obs1_version和obs2_version必须都对")
            
            # 判断测试是否通过
            if errors:
                error_msg = "版本检查失败，以下版本不一致：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                success_msg = "✓ 版本检查通过：所有版本与配置文件一致"
                logger.info(success_msg)
                allure.attach(success_msg, "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
        
        with allure.step("验证版本信息"):
            logger.info("验证版本信息...")
            # 待实现：验证版本是否符合要求
    
    @allure.feature("生产自动化测试")
    @allure.story("动作测试")
    @allure.title("子道行走动作测试")
    def test_son_track_movement(self, main_client, influx_writer, robot_id, config):
        """子道行走动作测试
        
        测试步骤：
        1. 切换到半自动模式，等待2s
        2. 发送换向至子道命令，等待2s
        3. 发送半自动子道行走指令（1，2，1），等待2s
        4. 开始每隔1s刷新state，直到 driving: false
        5. 验证三个条件：
           - s_hall_value的绝对值 < 0.002
           - storage_x == 1
           - storage_y == 2
        """
        with allure.step("切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            logger.info("已切换到半自动模式")
            wait_seconds(2, "等待模式切换完成")

        
        with allure.step("发送半自动子道行走指令（1，2，1）"):
            execute_action_and_wait(main_client, "半自动子道行走至(1,2,1)", main_client.semi_son_move, 1.0, 2.0, 1.0)
        
        with allure.step("等待行走完成（driving: false）"):
            logger.info("开始每隔1s刷新state，等待driving为false...")
            main_client.wait_driving_stopped(timeout=60, interval=1.0)
            logger.info("行走已完成，driving为false")
        
        with allure.step("验证测试结果"):
            state = main_client.get_state()
            
            # 获取需要验证的值
            s_hall_value = state.hallinfo.s_hall_value if state.hallinfo else None
            storage_x = state.location.storage_x if state.location else None
            storage_y = state.location.storage_y if state.location else None
            
            # 记录状态信息
            status_info = f"""
s_hall_value: {s_hall_value}
storage_x: {storage_x}
storage_y: {storage_y}
driving: {state.carinfo.driving if state.carinfo else None}
            """
            logger.info(f"当前状态:\n{status_info}")
            allure.attach(status_info, "状态信息", allure.attachment_type.TEXT)
            
            # 验证三个条件
            errors = []
            
            # 条件1: s_hall_value的绝对值 < 0.002
            if s_hall_value is None:
                errors.append("s_hall_value 为 None，无法验证")
            else:
                abs_s_hall = abs(s_hall_value)
                if abs_s_hall >= 0.002:
                    errors.append(f"s_hall_value的绝对值 ({abs_s_hall}) >= 0.002，不满足条件")
                else:
                    logger.info(f"✓ s_hall_value的绝对值 ({abs_s_hall}) < 0.002，满足条件")
            
            # 条件2: storage_x == 1
            if storage_x is None:
                errors.append("storage_x 为 None，无法验证")
            elif storage_x != 1:
                errors.append(f"storage_x ({storage_x}) != 1，不满足条件")
            else:
                logger.info(f"✓ storage_x ({storage_x}) == 1，满足条件")
            
            # 条件3: storage_y == 2
            if storage_y is None:
                errors.append("storage_y 为 None，无法验证")
            elif storage_y != 2:
                errors.append(f"storage_y ({storage_y}) != 2，不满足条件")
            else:
                logger.info(f"✓ storage_y ({storage_y}) == 2，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 所有验证条件均满足，测试通过")
                allure.attach("所有验证条件均满足，测试通过", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("动作测试")
    @allure.title("换向动作测试")
    def test_direction_switch(self, main_client, influx_writer, robot_id, config):
        """换向动作测试
        
        测试步骤：
        1. 母道换向动作测试：
           - 发送换向至母道命令
           - 等待2s
           - 每隔1s刷新state，直到 driving: false
           - 验证 position 数值，若与 -0.035 误差在 0.001 内则通过
           - 等待2s
        
        2. 子道换向动作测试：
           - 发送换向至子道命令
           - 等待2s
           - 每隔1s刷新state，直到 driving: false
           - 验证 position 数值，若与 0 误差在 0.001 内则通过
        """
        # 第一部分：母道换向动作测试
        with allure.step("母道换向动作测试 - 发送换向至母道命令"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)
        
        with allure.step("母道换向动作测试 - 等待换向完成（driving: false）"):
            logger.info("开始每隔1s刷新state，等待driving为false...")
            main_client.wait_driving_stopped(timeout=60, interval=1.0)
            logger.info("母道换向已完成，driving为false")
        
        with allure.step("母道换向动作测试 - 验证position数值"):
            state = main_client.get_state()
            
            # 获取position值（motor_lift的position）
            position = None
            if state.motor_lift and state.motor_lift.position is not None:
                position = state.motor_lift.position
            
            expected_position = -0.035
            tolerance = 0.001
            
            # 记录状态信息
            status_info = f"""
position: {position}
expected_position: {expected_position}
tolerance: {tolerance}
driving: {state.carinfo.driving if state.carinfo else None}
motor_lift.position: {state.motor_lift.position if state.motor_lift else None}
            """
            logger.info(f"母道换向后状态:\n{status_info}")
            allure.attach(status_info, "母道换向后状态信息", allure.attachment_type.TEXT)
            
            # 验证position
            if position is None:
                error_msg = "position 为 None，无法验证母道换向结果"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                diff = abs(position - expected_position)
                if diff <= tolerance:
                    logger.info(f"✓ 母道换向成功: position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) <= {tolerance}")
                    allure.attach(f"母道换向成功: position={position}, 期望值={expected_position}, 误差={diff}", "验证成功", allure.attachment_type.TEXT)
                else:
                    error_msg = f"母道换向失败: position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) > {tolerance}"
                    logger.error(error_msg)
                    allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                    pytest.fail(error_msg)
        
        with allure.step("母道换向动作测试 - 等待2s"):
            wait_seconds(2, "等待2秒后进行子道换向测试")
        
        # 第二部分：子道换向动作测试
        with allure.step("子道换向动作测试 - 发送换向至子道命令"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)
        
        with allure.step("子道换向动作测试 - 等待换向完成（driving: false）"):
            logger.info("开始每隔1s刷新state，等待driving为false...")
            main_client.wait_driving_stopped(timeout=60, interval=1.0)
            logger.info("子道换向已完成，driving为false")
        
        with allure.step("子道换向动作测试 - 验证position数值"):
            state = main_client.get_state()
            
            # 获取position值（motor_lift的position）
            position = None
            if state.motor_lift and state.motor_lift.position is not None:
                position = state.motor_lift.position
            
            expected_position = 0.0
            tolerance = 0.001
            
            # 记录状态信息
            status_info = f"""
position: {position}
expected_position: {expected_position}
tolerance: {tolerance}
driving: {state.carinfo.driving if state.carinfo else None}
motor_lift.position: {state.motor_lift.position if state.motor_lift else None}
            """
            logger.info(f"子道换向后状态:\n{status_info}")
            allure.attach(status_info, "子道换向后状态信息", allure.attachment_type.TEXT)
            
            # 验证position
            if position is None:
                error_msg = "position 为 None，无法验证子道换向结果"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                diff = abs(position - expected_position)
                if diff <= tolerance:
                    logger.info(f"✓ 子道换向成功: position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) <= {tolerance}")
                    allure.attach(f"子道换向成功: position={position}, 期望值={expected_position}, 误差={diff}", "验证成功", allure.attachment_type.TEXT)
                else:
                    error_msg = f"子道换向失败: position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) > {tolerance}"
                    logger.error(error_msg)
                    allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                    pytest.fail(error_msg)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("传感器测试")
    @allure.title("马蹄光电测试")
    def test_horsetoe_photoelectric(self, main_client, influx_writer, robot_id, config):
        """马蹄光电测试
        
        测试步骤：
        1. 换向至母道，等待完成后，检查lift_horseshoe_en应该为true
        2. 换向至子道，等待完成后，检查lift_horseshoe_en应该为false
        3. 两个操作结果都对则测试通过
        """
        with allure.step("切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            logger.info("已切换到半自动模式")
            wait_seconds(2, "等待模式切换完成")
        
        with allure.step("换向至母道"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)
        
        with allure.step("等待换向至母道完成（driving: false）"):
            # execute_action_and_wait已经等待完成，这里可以省略
            logger.info("换向至母道已完成，driving为false")
        
        with allure.step("验证换向至母道后lift_horseshoe_en应该为true"):
            state = main_client.get_state()
            lift_horseshoe_en = state.location.lift_horseshoe_en if state.location else None
            
            status_info = f"""
lift_horseshoe_en: {lift_horseshoe_en}
driving: {state.carinfo.driving if state.carinfo else None}
            """
            logger.info(f"换向至母道后状态:\n{status_info}")
            allure.attach(status_info, "换向至母道后状态信息", allure.attachment_type.TEXT)
            
            if lift_horseshoe_en is None:
                error_msg = "lift_horseshoe_en 为 None，无法验证"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            elif lift_horseshoe_en != True:
                error_msg = f"换向至母道后 lift_horseshoe_en ({lift_horseshoe_en}) != True，不满足条件"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info(f"✓ 换向至母道后 lift_horseshoe_en ({lift_horseshoe_en}) == True，满足条件")
                allure.attach(f"换向至母道后 lift_horseshoe_en={lift_horseshoe_en}，满足条件", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("换向至子道"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)
        
        with allure.step("等待换向至子道完成（driving: false）"):
            # execute_action_and_wait已经等待完成，这里可以省略
            logger.info("换向至子道已完成，driving为false")
        
        with allure.step("验证换向至子道后lift_horseshoe_en应该为false"):
            state = main_client.get_state()
            lift_horseshoe_en = state.location.lift_horseshoe_en if state.location else None
            
            status_info = f"""
lift_horseshoe_en: {lift_horseshoe_en}
driving: {state.carinfo.driving if state.carinfo else None}
            """
            logger.info(f"换向至子道后状态:\n{status_info}")
            allure.attach(status_info, "换向至子道后状态信息", allure.attachment_type.TEXT)
            
            if lift_horseshoe_en is None:
                error_msg = "lift_horseshoe_en 为 None，无法验证"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            elif lift_horseshoe_en != False:
                error_msg = f"换向至子道后 lift_horseshoe_en ({lift_horseshoe_en}) != False，不满足条件"
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info(f"✓ 换向至子道后 lift_horseshoe_en ({lift_horseshoe_en}) == False，满足条件")
                allure.attach(f"换向至子道后 lift_horseshoe_en={lift_horseshoe_en}，满足条件", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("验证测试结果"):
            # 如果执行到这里，说明两个验证都通过了
            success_msg = "✓ 马蹄光电测试通过：换向至母道后lift_horseshoe_en为true，换向至子道后lift_horseshoe_en为false"
            logger.info(success_msg)
            allure.attach(success_msg, "测试成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("动作测试")
    @allure.title("母道行走动作测试")
    def test_mother_track_movement(self, main_client, influx_writer, robot_id, config):
        """母道行走动作测试
        
        测试步骤：
        1. 切换到半自动模式，等待2s
        2. 发送换向至母道命令，等待2s
        3. 发送半自动母道行走指令（2，2，1），等待2s
        4. 开始每隔1s刷新state，直到 driving: false
        5. 验证三个条件：
           - m_hall_value的绝对值 < 0.002
           - storage_x == 2
           - storage_y == 2
        """
        
        with allure.step("发送换向至母道命令"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)
        
        with allure.step("等待换向完成（driving: false）"):
            # execute_action_and_wait已经等待完成，这里可以省略
            logger.info("换向至母道已完成，driving为false")
        
        with allure.step("发送半自动母道行走指令（2，2，1）"):
            execute_action_and_wait(main_client, "半自动母道行走至(2,2,1)", main_client.semi_mother_move, 2.0, 2.0, 1.0)
        
        with allure.step("验证测试结果"):
            state = main_client.get_state()
            
            # 获取需要验证的值
            m_hall_value = state.hallinfo.m_hall_value if state.hallinfo else None
            storage_x = state.location.storage_x if state.location else None
            storage_y = state.location.storage_y if state.location else None
            
            # 记录状态信息
            status_info = f"""
m_hall_value: {m_hall_value}
storage_x: {storage_x}
storage_y: {storage_y}
driving: {state.carinfo.driving if state.carinfo else None}
            """
            logger.info(f"当前状态:\n{status_info}")
            allure.attach(status_info, "状态信息", allure.attachment_type.TEXT)
            
            # 验证三个条件
            errors = []
            
            # 条件1: m_hall_value的绝对值 < 0.002
            if m_hall_value is None:
                errors.append("m_hall_value 为 None，无法验证")
            else:
                abs_m_hall = abs(m_hall_value)
                if abs_m_hall >= 0.002:
                    errors.append(f"m_hall_value的绝对值 ({abs_m_hall}) >= 0.002，不满足条件")
                else:
                    logger.info(f"✓ m_hall_value的绝对值 ({abs_m_hall}) < 0.002，满足条件")
            
            # 条件2: storage_x == 2
            if storage_x is None:
                errors.append("storage_x 为 None，无法验证")
            elif storage_x != 2:
                errors.append(f"storage_x ({storage_x}) != 2，不满足条件")
            else:
                logger.info(f"✓ storage_x ({storage_x}) == 2，满足条件")
            
            # 条件3: storage_y == 2
            if storage_y is None:
                errors.append("storage_y 为 None，无法验证")
            elif storage_y != 2:
                errors.append(f"storage_y ({storage_y}) != 2，不满足条件")
            else:
                logger.info(f"✓ storage_y ({storage_y}) == 2，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 所有验证条件均满足，测试通过")
                allure.attach("所有验证条件均满足，测试通过", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("动作测试")
    @allure.title("顶升下降动作测试")
    def test_lift_up_down(self, main_client, influx_writer, robot_id, config):
        """顶升下降动作测试
        
        测试步骤分为三个子项：
        1. 子道顶升动作测试：
           - 发送换向至子道命令，等待2s
           - 每隔1s刷新state，直到 driving: false
           - 发送半自动顶升命令，等待2s
           - 每隔1s刷新state，直到 driving: false
           - 验证：position 与 0.035 误差在 0.001 内，且 load 为 true
           - 等待2s
        
        2. 顶升换向母道动作测试：
           - 发送换向至母道命令，等待2s
           - 每隔1s刷新state，直到 driving: false
           - 验证：position 与 -0.035 误差在 0.001 内，且 load 为 true
           - 等待2s
        
        3. 子道下降动作测试：
           - 发送换向至子道命令，等待2s
           - 每隔1s刷新state，直到 driving: false
           - 发送半自动下降命令，等待2s
           - 每隔1s刷新state，直到 driving: false
           - 验证：position 与 0 误差在 0.001 内，且 load 为 false
        """
        # 第一部分：子道顶升动作测试
        with allure.step("1. 子道顶升动作测试 - 发送换向至子道命令"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)
        
        with allure.step("1. 子道顶升动作测试 - 等待换向完成（driving: false）"):
            # execute_action_and_wait已经等待完成，这里可以省略
            logger.info("换向至子道已完成，driving为false")
        
        with allure.step("1. 子道顶升动作测试 - 发送半自动顶升命令"):
            execute_action_and_wait(main_client, "半自动顶升", main_client.semi_lift_up)
        
        with allure.step("1. 子道顶升动作测试 - 验证position和load"):
            state = main_client.get_state()
            
            # 获取position值（顶升电机的position）
            position = None
            if state.motor_lift and state.motor_lift.position is not None:
                position = state.motor_lift.position
            
            # 获取load值
            load = state.carinfo.load if state.carinfo else None
            
            expected_position = 0.035
            tolerance = 0.001
            expected_load = True
            
            # 记录状态信息
            status_info = f"""
position: {position}
expected_position: {expected_position}
tolerance: {tolerance}
load: {load}
expected_load: {expected_load}
driving: {state.carinfo.driving if state.carinfo else None}
motor_lift.position: {state.motor_lift.position if state.motor_lift else None}
            """
            logger.info(f"子道顶升后状态:\n{status_info}")
            allure.attach(status_info, "子道顶升后状态信息", allure.attachment_type.TEXT)
            
            # 验证
            errors = []
            
            # 验证position
            if position is None:
                errors.append("position 为 None，无法验证")
            else:
                diff = abs(position - expected_position)
                if diff <= tolerance:
                    logger.info(f"✓ position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) <= {tolerance}")
                else:
                    errors.append(f"position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) > {tolerance}")
            
            # 验证load
            if load is None:
                errors.append("load 为 None，无法验证")
            elif load != expected_load:
                errors.append(f"load ({load}) != {expected_load}，不满足条件")
            else:
                logger.info(f"✓ load ({load}) == {expected_load}，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "子道顶升测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 子道顶升测试通过：所有验证条件均满足")
                allure.attach("子道顶升测试通过：所有验证条件均满足", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("1. 子道顶升动作测试 - 等待2s"):
            wait_seconds(2, "等待2秒后进行顶升换向母道测试")
        
        # 第二部分：顶升换向母道动作测试
        with allure.step("2. 顶升换向母道动作测试 - 发送换向至母道命令"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)
        
        with allure.step("2. 顶升换向母道动作测试 - 等待换向完成（driving: false）"):
            logger.info("开始每隔1s刷新state，等待driving为false...")
            main_client.wait_driving_stopped(timeout=60, interval=1.0)
            logger.info("换向至母道已完成，driving为false")
        
        with allure.step("2. 顶升换向母道动作测试 - 验证position和load"):
            state = main_client.get_state()
            
            # 获取position值（motor_lift的position）
            position = None
            if state.motor_lift and state.motor_lift.position is not None:
                position = state.motor_lift.position
            
            # 获取load值
            load = state.carinfo.load if state.carinfo else None
            
            expected_position = -0.035
            tolerance = 0.001
            expected_load = True
            
            # 记录状态信息
            status_info = f"""
position: {position}
expected_position: {expected_position}
tolerance: {tolerance}
load: {load}
expected_load: {expected_load}
driving: {state.carinfo.driving if state.carinfo else None}
motor_lift.position: {state.motor_lift.position if state.motor_lift else None}
            """
            logger.info(f"顶升换向母道后状态:\n{status_info}")
            allure.attach(status_info, "顶升换向母道后状态信息", allure.attachment_type.TEXT)
            
            # 验证
            errors = []
            
            # 验证position
            if position is None:
                errors.append("position 为 None，无法验证")
            else:
                diff = abs(position - expected_position)
                if diff <= tolerance:
                    logger.info(f"✓ position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) <= {tolerance}")
                else:
                    errors.append(f"position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) > {tolerance}")
            
            # 验证load
            if load is None:
                errors.append("load 为 None，无法验证")
            elif load != expected_load:
                errors.append(f"load ({load}) != {expected_load}，不满足条件")
            else:
                logger.info(f"✓ load ({load}) == {expected_load}，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "顶升换向母道测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 顶升换向母道测试通过：所有验证条件均满足")
                allure.attach("顶升换向母道测试通过：所有验证条件均满足", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("2. 顶升换向母道动作测试 - 等待2s"):
            wait_seconds(2, "等待2秒后进行子道下降测试")
        
        # 第三部分：子道下降动作测试
        with allure.step("3. 子道下降动作测试 - 发送换向至子道命令"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)
        
        with allure.step("3. 子道下降动作测试 - 等待换向完成（driving: false）"):
            logger.info("开始每隔1s刷新state，等待driving为false...")
            main_client.wait_driving_stopped(timeout=60, interval=1.0)
            logger.info("换向至子道已完成，driving为false")
        
        with allure.step("3. 子道下降动作测试 - 发送半自动下降命令"):
            execute_action_and_wait(main_client, "半自动下降", main_client.semi_lift_down)
        
        with allure.step("3. 子道下降动作测试 - 验证position和load"):
            state = main_client.get_state()
            
            # 获取position值（顶升电机的position）
            position = None
            if state.motor_lift and state.motor_lift.position is not None:
                position = state.motor_lift.position
            
            # 获取load值
            load = state.carinfo.load if state.carinfo else None
            
            expected_position = 0.0
            tolerance = 0.001
            expected_load = False
            
            # 记录状态信息
            status_info = f"""
position: {position}
expected_position: {expected_position}
tolerance: {tolerance}
load: {load}
expected_load: {expected_load}
driving: {state.carinfo.driving if state.carinfo else None}
motor_lift.position: {state.motor_lift.position if state.motor_lift else None}
            """
            logger.info(f"子道下降后状态:\n{status_info}")
            allure.attach(status_info, "子道下降后状态信息", allure.attachment_type.TEXT)
            
            # 验证
            errors = []
            
            # 验证position
            if position is None:
                errors.append("position 为 None，无法验证")
            else:
                diff = abs(position - expected_position)
                if diff <= tolerance:
                    logger.info(f"✓ position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) <= {tolerance}")
                else:
                    errors.append(f"position ({position}) 与期望值 ({expected_position}) 的误差 ({diff}) > {tolerance}")
            
            # 验证load
            if load is None:
                errors.append("load 为 None，无法验证")
            elif load != expected_load:
                errors.append(f"load ({load}) != {expected_load}，不满足条件")
            else:
                logger.info(f"✓ load ({load}) == {expected_load}，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "子道下降测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 子道下降测试通过：所有验证条件均满足")
                allure.attach("子道下降测试通过：所有验证条件均满足", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("安全功能")
    @allure.title("ROBOX急停功能测试")
    def test_robox_emergency_stop(self, main_client, influx_writer, robot_id, config):
        """ROBOX急停功能测试
        
        测试步骤：
        1. 换向至母道
        2. 等待2s后，刷新状态，确保换向完成
        3. 发送母道半自动行走指令（1，2，1）
        4. 等待2s后，发送急停指令
        5. 2s后刷新state检验以下几项：
           - driving应该为false
           - estop应该为true
           - 两项都符合则为通过
        """
        
        # with allure.step("半自动切换至子道"):
        #     execute_action_and_wait(main_client, "半自动切换至子道", main_client.semi_switch_to_son)

        # with allure.step("半自动子道行走至(2,6,1)"):
        #     execute_action_and_wait(main_client, "半自动子道行走至(2,6,1)", main_client.semi_son_move, 2.0, 6.0, 1.0)

        with allure.step("半自动切换母道"):
            execute_action_and_wait(main_client, "半自动切换母道", main_client.semi_switch_to_mother)

        with allure.step("半自动母道行走(1,2,1)"):
            execute_action_and_wait(main_client, "半自动母道行走(1,6,1)", main_client.semi_mother_move, 1.0, 2.0, 1.0)

        with allure.step("发送母道半自动行走指令（2，2，1）"):
            main_client.semi_mother_move(2.0, 2.0, 1.0)
            wait_seconds(1, "等待1s")

        with allure.step("发送急停指令"):
            response = main_client.estop()
            assert response.code == 0, f"急停指令失败: {response.message}"
            logger.info("已发送急停指令")
            wait_seconds(2, "等待急停生效")
        
        with allure.step("刷新state并验证急停效果"):
            state = main_client.get_state()
            
            # 获取需要验证的值
            driving = state.carinfo.driving if state.carinfo else None
            estop = state.carinfo.estop if state.carinfo else None
            
            # 记录状态信息
            status_info = f"""
driving: {driving}
estop: {estop}
            """
            logger.info(f"急停后状态:\n{status_info}")
            allure.attach(status_info, "急停后状态信息", allure.attachment_type.TEXT)
            
            # 验证两个条件
            errors = []
            
            # 条件1: driving应该为false
            if driving is None:
                errors.append("driving 为 None，无法验证")
            elif driving != False:
                errors.append(f"driving ({driving}) != False，不满足条件")
            else:
                logger.info(f"✓ driving ({driving}) == False，满足条件")
            
            # 条件2: estop应该为true
            if estop is None:
                errors.append("estop 为 None，无法验证")
            elif estop != True:
                errors.append(f"estop ({estop}) != True，不满足条件")
            else:
                logger.info(f"✓ estop ({estop}) == True，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "ROBOX急停测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ ROBOX急停测试通过：所有验证条件均满足")
                allure.attach("ROBOX急停测试通过：所有验证条件均满足", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("传感器测试")
    @allure.title("IMU测试")
    def test_imu(self, main_client, influx_writer, robot_id, config):
        """IMU测试
        
        测试步骤：
        1. 半自动母道行走至（4，2，1），等待2s后，刷新state至运动结束
        2. 发送指令换向至子道，等待30s，检查state，error_code包含90591，"fatal": true，用例视为成功
        3. 然后进行恢复操作（reset），不记录结果，仅执行
        4. 用例执行完成后，复位，等待5s
        5. 发送指令换向至母道，等待30s
        6. 复位，等待5s
        """
        with allure.step("复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(2, "等待2s")

        with allure.step("半自动反向寻签"):
            response = main_client.semi_tag_backward(x=0.0, y=0.0)
            assert response.code == 0, f"反向寻签指令失败: {response.message}"
            logger.info("已发送半自动反向寻签指令")
            wait_seconds(2, "等待寻签开始")
            logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
            main_client.wait_driving_stopped(timeout=150, interval=1.0)
            logger.info("寻签已完成，driving为false")
            wait_seconds(10, "等待10s")

        with allure.step("复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(2, "等待2s")

        with allure.step("半自动母道行走至（5，2，1）"):
            execute_action_and_wait(main_client, "半自动母道行走至(5,2,1)", main_client.semi_mother_move, 5.0, 2.0, 1.0)
        
        with allure.step("发送指令换向至子道"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)

        with allure.step("半自动子道移动至(5,10,1)"):
            execute_action_and_wait(main_client, "半自动子道移动至(5,10,1)", main_client.semi_son_move, 5.0, 10.0, 1.0)

        with allure.step("换向至母道"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)

        with allure.step("半自动母道行走至（6，10，1）"):
            execute_action_and_wait(main_client, "半自动母道行走至(6,10,1)", main_client.semi_mother_move, 6.0, 10.0, 1.0)

        with allure.step("发送指令换向至子道"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)
            wait_seconds(20, "等待20s")


        with allure.step("检查state，验证error_code包含90591且fatal为true"):
            state = main_client.get_state()
            
            # 获取需要验证的值
            error_codes = state.carinfo.error_code if state.carinfo and state.carinfo.error_code else []
            fatal = state.carinfo.fatal if state.carinfo else None
            
            # 记录状态信息
            status_info = f"""
error_code: {error_codes}
fatal: {fatal}
            """
            logger.info(f"换向至子道后状态:\n{status_info}")
            allure.attach(status_info, "换向至子道后状态信息", allure.attachment_type.TEXT)
            
            # 验证两个条件
            errors = []
            
            # 条件1: error_code包含90591
            if not error_codes:
                errors.append("error_code 为空，不包含90591")
            elif 90591 not in error_codes:
                errors.append(f"error_code ({error_codes}) 不包含90591")
            else:
                logger.info(f"✓ error_code ({error_codes}) 包含90591，满足条件")
            
            # 条件2: fatal应该为true
            if fatal is None:
                errors.append("fatal 为 None，无法验证")
            elif fatal != True:
                errors.append(f"fatal ({fatal}) != True，不满足条件")
            else:
                logger.info(f"✓ fatal ({fatal}) == True，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = "IMU测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ IMU测试通过：error_code包含90591且fatal为true")
                allure.attach("IMU测试通过：error_code包含90591且fatal为true", "验证成功", allure.attachment_type.TEXT)
        
        with allure.step("执行恢复操作（reset），不记录结果，仅执行"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已执行恢复操作（reset），不记录结果")
            wait_seconds(5, "等待恢复完成")
        
        with allure.step("用例执行完成后，复位，等待5s"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(5, "等待复位完成")
        
        with allure.step("发送指令换向至母道，等待30s"):
            execute_action_and_wait(main_client, "换向至母道", main_client.semi_switch_to_mother)
            wait_seconds(30, "等待30s")

        with allure.step("复位，等待5s"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(5, "等待复位完成")

        with allure.step("写入最终状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("充电功能")
    @allure.title("自动充电功能测试")
    def test_auto_charging(self, main_client, influx_writer, robot_id, config):
        """自动充电功能测试"""
        # TODO: 待实现详细步骤
        with allure.step("切换到自动模式"):
            logger.info("切换到自动模式...")
            # 待实现：切换到自动模式
        
        with allure.step("触发自动充电"):
            logger.info("触发自动充电...")
            # 待实现：触发自动充电流程
        
        with allure.step("验证充电状态"):
            logger.info("验证充电状态...")
            # 待实现：验证充电是否正常进行
        
        with allure.step("验证充电完成"):
            logger.info("验证充电完成...")
            # 待实现：验证充电是否完成
    
    @allure.feature("生产自动化测试")
    @allure.story("标定")
    @allure.title("避障传感器标定")
    def test_obstacle_sensor_calibration(self, main_client, influx_writer, robot_id, config):
        """避障传感器标定
        
        测试步骤：
        1. 进行1号面避障标定
        2. 进行4号面避障标定
        3. 进行3号面避障标定
        4. 进行2号面避障标定
        5. 检验跌落数据
        6、写入重启
        """
        def perform_calibration(face_num):
            """执行X号面避障标定，包括读取数据、计算补偿值并更新XML配置文件"""
            logger.info(f"进行{face_num}号面避障标定")
            
            # 获取当前状态，读取避障数据
            state = main_client.get_state()
            if not state.obsinfo:
                logger.warning(f"{face_num}号面避障标定 - 避障信息不可用")
                allure.attach(f"{face_num}号面避障标定 - 避障信息不可用", f"{face_num}号面标定", allure.attachment_type.TEXT)
                return
            
            # 根据面号读取对应的避障数据和期望值
            obs_data = {}
            strength_data = {}
            expected_distance_mm = 0
            xml_tags = []
            
            if face_num == 1:
                # 1号面：scout1 和 son1，期望值2.0m
                obs_data['scout1'] = state.obsinfo.scout1
                obs_data['son1'] = state.obsinfo.son1
                strength_data['scout1_strength'] = state.obsinfo.scout1_strength  # 1号面探货强度
                strength_data['son1_strength'] = state.obsinfo.son1_strength  # 1号面避障强度
                expected_distance_mm = 2000.0
                xml_tags = [('compensate_scount1', 'scout1'), ('compensate_son1', 'son1')]
            elif face_num == 2:
                # 2号面：mom2，期望值2m
                obs_data['mom2'] = state.obsinfo.mom2
                strength_data['mom1_strength'] = state.obsinfo.mom1_strength  # 2号面强度（注意：mom1_strength对应2号面）
                expected_distance_mm = 2000.0
                xml_tags = [('compensate_mom2', 'mom2')]
            elif face_num == 3:
                # 3号面：scout2 和 son2，期望值2.0m
                obs_data['scout2'] = state.obsinfo.scout2
                obs_data['son2'] = state.obsinfo.son2
                strength_data['scout2_strength'] = state.obsinfo.scout2_strength  # 3号面探货强度
                strength_data['son2_strength'] = state.obsinfo.son2_strength  # 3号面探货强度
                expected_distance_mm = 2000.0
                xml_tags = [('compensate_scount2', 'scout2'), ('compensate_son2', 'son2')]
            elif face_num == 4:
                # 4号面：mom1，期望值2m
                obs_data['mom1'] = state.obsinfo.mom1
                strength_data['mom2_strength'] = state.obsinfo.mom2_strength  # 4号面强度（注意：mom2_strength对应4号面）
                expected_distance_mm = 2000.0
                xml_tags = [('compensate_mom1', 'mom1')]
            else:
                logger.warning(f"未知的面号: {face_num}")
                return
            
            # 检查数据是否可用
            for key, value in obs_data.items():
                if value is None:
                    logger.warning(f"{face_num}号面避障标定 - {key} 数据不可用")
                    return
            
            # 检查强度是否满足要求（不能低于8000）
            strength_errors = []
            for strength_key, strength_value in strength_data.items():
                if strength_value is None:
                    strength_errors.append(f"{strength_key} 为 None，无法验证")
                elif strength_value < 8000:
                    strength_errors.append(f"{strength_key} ({strength_value}) < 8000，不满足要求")
                else:
                    logger.info(f"✓ {strength_key} ({strength_value}) >= 8000，满足要求")
            
            if strength_errors:
                error_msg = f"{face_num}号面避障标定失败，强度检查不通过：\n" + "\n".join(f"  - {e}" for e in strength_errors)
                logger.error(error_msg)
                allure.attach(error_msg, f"{face_num}号面强度检查失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            
            # 记录读取到的数据（包括强度）
            data_info = f"{face_num}号面避障标定数据:\n"
            for key, value in obs_data.items():
                data_info += f"{key}: {value}m ({value * 1000:.2f}mm)\n"
            data_info += "\n强度数据:\n"
            for key, value in strength_data.items():
                data_info += f"{key}: {value}\n"
            logger.info(data_info)
            allure.attach(data_info, f"{face_num}号面标定数据", allure.attachment_type.TEXT)
            
            # 通过SSH连接机器人，读取和更新XML配置文件
            try:
                # 从 base_url 中提取 IP 地址
                base_url = config.robot.base_url
                parsed_url = urlparse(base_url)
                ssh_host = parsed_url.hostname or config.ssh.host
                
                logger.info(f"SSH 连接到: {ssh_host}")
                
                # 创建 SSH 客户端
                ssh_config = config.ssh
                if not ssh_config.host :
                    from autotest.core.config import SSHConfig
                    ssh_config = SSHConfig(
                        host=ssh_host,
                        port=config.ssh.port,
                        username=config.ssh.username,
                        password=config.ssh.password,
                        key_file=config.ssh.key_file
                    )
                
                ssh_client = SSHClient(ssh_config)
                ssh_client.connect()
                
                try:
                    xml_path = "/home/linaro/config/config.xml"
                    
                    if not ssh_client.file_exists(xml_path):
                        pytest.fail(f"配置文件不存在: {xml_path}")
                    
                    # 读取当前补偿值并计算新补偿值
                    update_info = f"{face_num}号面补偿值更新:\n"
                    
                    for xml_tag, obs_key in xml_tags:
                        obs_value_m = obs_data[obs_key]
                        obs_value_mm = obs_value_m * 1000.0
                        
                        # 读取当前补偿值
                        current_compensate_str = ssh_client.read_xml_tag(xml_path, xml_tag)
                        if not current_compensate_str or not current_compensate_str.strip():
                            current_compensate = 0
                            logger.info(f"{xml_tag} 参数为空或不存在，使用默认值 0")
                        else:
                            try:
                                current_compensate = int(current_compensate_str.strip())
                            except (ValueError, TypeError):
                                current_compensate = 0
                                logger.warning(f"无法解析当前 {xml_tag} 值: '{current_compensate_str}'，使用默认值 0")
                        
                        # 计算新补偿值：新补偿值 = 期望值 - 实际值 + 当前补偿值
                        new_compensate = int(round(expected_distance_mm - obs_value_mm + current_compensate))
                        
                        logger.info(f"计算 {xml_tag}: 期望值={expected_distance_mm}mm - 实际值={obs_value_mm:.2f}mm + 当前补偿={current_compensate}mm = 新补偿={new_compensate}mm")
                        
                        update_info += f"\n{xml_tag}:\n"
                        update_info += f"  期望值: {expected_distance_mm/1000:.1f}m ({expected_distance_mm}mm)\n"
                        update_info += f"  实际值: {obs_value_m:.3f}m ({obs_value_mm:.2f}mm)\n"
                        update_info += f"  当前补偿: {current_compensate}mm\n"
                        update_info += f"  新补偿: {new_compensate}mm\n"
                        update_info += f"  计算公式: {expected_distance_mm} - {obs_value_mm:.2f} + {current_compensate} = {new_compensate}\n"
                        
                        # 更新XML配置文件
                        logger.info(f"更新 {xml_tag} = {new_compensate}")
                        result = ssh_client.update_xml_tag(xml_path, xml_tag, str(new_compensate))
                        
                        if not result:
                            pytest.fail(f"更新 {xml_tag} 失败")
                        
                        update_info += f"  更新状态: 成功\n"
                    
                    logger.info(f"✅ {face_num}号面 XML 配置文件更新成功")
                    allure.attach(
                        f"配置文件: {xml_path}\n{update_info}",
                        f"{face_num}号面 XML 更新结果",
                        allure.attachment_type.TEXT
                    )
                    
                finally:
                    ssh_client.disconnect()
                    
            except Exception as e:
                logger.error(f"{face_num}号面避障标定 SSH 操作失败: {e}")
                allure.attach(f"SSH 操作失败: {e}", f"{face_num}号面标定错误", allure.attachment_type.TEXT)
                pytest.fail(f"{face_num}号面避障标定失败: {e}")
        
        with allure.step("切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            logger.info("已切换到半自动模式")
            wait_seconds(2, "等待模式切换完成")

        # 步骤1: 半自动母道移动至(5,2,1)，半自动切换至子道，半自动子道移动至（3，9，1），进行1号面避障标定
        with allure.step("步骤1: 移动到1号面标定点并执行标定"):
            execute_action_and_wait(main_client, "半自动母道移动至(5,10,1)", main_client.semi_mother_move, 5.0, 10.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换至子道", main_client.semi_switch_to_son)
            execute_action_and_wait(main_client, "半自动子道移动至(5,6,1)", main_client.semi_son_move, 5.0, 6.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换至母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道移动至(6,6,1)", main_client.semi_mother_move, 6.0, 6.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换至子道", main_client.semi_switch_to_son)
            execute_action_and_wait(main_client, "半自动子道移动至(6,5,1)", main_client.semi_son_move, 6.0, 5.0,
                                    1.0)
            perform_calibration(1)

        # 步骤2: 半自动子道移动至（3，6，1），半自动切换至母道，半自动母道移动至(1,6,1)，半自动切换至子道，半自动子道移动至（1，3，1），进行3号面避障标定
        with allure.step("步骤2: 移动到3号面标定点并执行标定"):
            execute_action_and_wait(main_client, "半自动子道移动至(6,3,1)", main_client.semi_son_move, 6.0, 3.0,
                                    1.0)
            perform_calibration(3)

        # 步骤3: 进行2号面避障标定
        with allure.step("步骤3: 进行2号面避障标定"):
            execute_action_and_wait(main_client, "半自动子道行驶至(6,2,1)", main_client.semi_son_move, 6.0, 2.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换至母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道移动至(4,2,1)", main_client.semi_mother_move, 4.0, 2.0,
                                    1.0)
            perform_calibration(2)
        

        

        # 步骤4: 半自动子道行驶至（1，2，1），半自动切换至母道，进行4号面避障标定
        with allure.step("步骤4: 移动到4号面标定点并执行标定"):
            execute_action_and_wait(main_client, "半自动母道移动至(3,2,1)", main_client.semi_mother_move, 3.0, 2.0,
                                    1.0)
            perform_calibration(4)
        
        # 步骤5: 换向至子道，检测track1和track2
        with allure.step("步骤5: 换向至子道并检测track1和track2"):
            execute_action_and_wait(main_client, "半自动母道移动至(1,2,1)", main_client.semi_mother_move, 1.0, 2.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换至子道", main_client.semi_switch_to_son)
            
            # 检测track1和track2
            state = main_client.get_state()
            if not state.obsinfo:
                pytest.fail("避障信息不可用，无法检测track1和track2")
            
            track1 = state.obsinfo.track1
            track1_strength = state.obsinfo.track1_strength
            track2 = state.obsinfo.track2
            track2_strength = state.obsinfo.track2_strength
            
            track_info = f"""
track1: {track1}m, 强度: {track1_strength}
track2: {track2}m, 强度: {track2_strength}
            """
            logger.info(f"Track检测数据:\n{track_info}")
            allure.attach(track_info, "Track检测数据", allure.attachment_type.TEXT)
            
            # 验证track1和track2
            errors = []
            
            # 验证track1
            if track1 is None:
                errors.append("track1 为 None，无法验证")
            elif track1 < 0.2 or track1 > 0.5:
                errors.append(f"track1 ({track1}) 不在0.2-0.5之间")
            else:
                logger.info(f"✓ track1 ({track1}) 在0.2-0.5之间，满足条件")
            
            if track1_strength is None:
                errors.append("track1_strength 为 None，无法验证")
            elif track1_strength < 8000:
                errors.append(f"track1_strength ({track1_strength}) < 8000，不满足要求")
            else:
                logger.info(f"✓ track1_strength ({track1_strength}) >= 8000，满足要求")
            
            # 验证track2
            if track2 is None:
                errors.append("track2 为 None，无法验证")
            elif track2 < 0.2 or track2 > 0.5:
                errors.append(f"track2 ({track2}) 不在0.2-0.5之间")
            else:
                logger.info(f"✓ track2 ({track2}) 在0.2-0.5之间，满足条件")
            
            if track2_strength is None:
                errors.append("track2_strength 为 None，无法验证")
            elif track2_strength < 8000:
                errors.append(f"track2_strength ({track2_strength}) < 8000，不满足要求")
            else:
                logger.info(f"✓ track2_strength ({track2_strength}) >= 8000，满足要求")
            
            if errors:
                error_msg = "Track检测失败：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, "Track检测失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ Track检测通过：track1和track2都在0.2-0.5之间，强度都大于8000")
                allure.attach("Track检测通过", "Track检测成功", allure.attachment_type.TEXT)
        
        # 步骤6: reboot，等待60s，然后每隔1s尝试刷新state，最多尝试60次
        with allure.step("步骤6: 执行reboot并等待系统恢复"):
            # 通过SSH执行reboot命令
            try:
                base_url = config.robot.base_url
                parsed_url = urlparse(base_url)
                ssh_host = parsed_url.hostname or config.ssh.host
                
                logger.info(f"SSH 连接到: {ssh_host} 执行reboot")
                
                ssh_config = config.ssh
                if not ssh_config.host or ssh_config.host == "10.12.12.61":
                    from autotest.core.config import SSHConfig
                    ssh_config = SSHConfig(
                        host=ssh_host,
                        port=config.ssh.port,
                        username=config.ssh.username,
                        password=config.ssh.password,
                        key_file=config.ssh.key_file
                    )
                
                ssh_client = SSHClient(ssh_config)
                ssh_client.connect()
                
                try:
                    # 执行reboot命令（后台执行，避免连接断开导致命令中断）
                    logger.info("执行reboot命令...")
                    exit_code, stdout, stderr = ssh_client.execute("nohup reboot &", timeout=5)
                    logger.info(f"reboot命令已发送，退出码: {exit_code}")
                finally:
                    ssh_client.disconnect()
                    
            except Exception as e:
                logger.warning(f"SSH执行reboot失败: {e}，尝试使用reset命令")
                # 如果SSH失败，尝试使用reset命令
                try:
                    response = main_client.reset()
                    logger.info("已发送reset命令")
                except Exception as e2:
                    logger.error(f"reset命令也失败: {e2}")
                    pytest.fail(f"无法执行reboot或reset: {e}, {e2}")
            
            # 等待60秒
            logger.info("等待60秒...")
            wait_seconds(60, "等待系统重启")
            
            # 开始每隔1s尝试刷新state，最多尝试60次
            logger.info("开始每隔1s尝试刷新state，最多尝试60次...")
            max_attempts = 60
            success = False
            
            for attempt in range(1, max_attempts + 1):
                try:
                    state = main_client.get_state()
                    # 如果能成功获取state，说明系统已恢复
                    if state is not None:
                        logger.info(f"✓ 第{attempt}次尝试：成功刷新state，系统已恢复")
                        success = True
                        break
                except Exception as e:
                    logger.info(f"第{attempt}次尝试：刷新state失败: {e}，继续尝试...")
                    wait_seconds(1, f"等待1秒后重试（{attempt}/{max_attempts}）")
            
            if not success:
                error_msg = f"标定完成验证失败：尝试{max_attempts}次后仍无法刷新state"
                logger.error(error_msg)
                allure.attach(error_msg, "标定完成验证失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info("✓ 标定完成：系统已恢复，可以正常刷新state")
                allure.attach("标定完成：系统已恢复", "标定完成验证成功", allure.attachment_type.TEXT)
        
        with allure.step("写入最终状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("避障测试")
    @allure.title("行走避障测试")
    def test_walking_obstacle(self, main_client, influx_writer, robot_id, config):
        """行走避障测试
        
        测试步骤：
        1. 3号面避障测试：切换至半自动模式，子道行走至（1，6，1），子道行走至（1，1，1），检查fatal和90513故障
        2. 2号面避障测试：复位，正向寻签，复位，子道行走至（1，2，1），切换母道，母道行走（3，2，1），检查fatal和90514故障
        3. 1号面避障测试：复位，反向寻签，复位，母道行走（2，2，1），切换子道，子道行走至（2，6，1），切换母道，母道行走（3，6，1），切换子道，子道行走至（3，11，1），检查fatal和90512故障
        4. 4号面避障测试：复位，反向寻签，复位，子道行走至（3，2，1），切换母道，母道行走（4，2，1），母道行走（2，2，1），检查fatal和90515故障
        5. 复位，正向寻签，等待5s，然后复位，等待2s
        """
        def check_obstacle_result(face_num, expected_error_code):
            """检查避障测试结果：fatal和error_code"""
            wait_seconds(5, "等待5s后刷新state")
            state = main_client.get_state()
            
            fatal = state.carinfo.fatal if state.carinfo else None
            error_codes = state.carinfo.error_code if state.carinfo and state.carinfo.error_code else []
            
            status_info = f"""
fatal: {fatal}
error_code: {error_codes}
expected_error_code: {expected_error_code}
            """
            logger.info(f"{face_num}号面避障测试结果:\n{status_info}")
            allure.attach(status_info, f"{face_num}号面避障测试结果", allure.attachment_type.TEXT)
            
            # 验证两个条件
            errors = []
            
            # 条件1: fatal应该为true
            if fatal is None:
                errors.append("fatal 为 None，无法验证")
            elif fatal != True:
                errors.append(f"fatal ({fatal}) != True，不满足条件")
            else:
                logger.info(f"✓ fatal ({fatal}) == True，满足条件")
            
            # 条件2: error_code应该包含expected_error_code
            if not error_codes:
                errors.append(f"error_code 为空，不包含 {expected_error_code}")
            elif expected_error_code not in error_codes:
                errors.append(f"error_code ({error_codes}) 不包含 {expected_error_code}")
            else:
                logger.info(f"✓ error_code ({error_codes}) 包含 {expected_error_code}，满足条件")
            
            # 判断测试是否通过
            if errors:
                error_msg = f"{face_num}号面避障测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, f"{face_num}号面避障测试失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info(f"✓ {face_num}号面避障测试成功：fatal为true且error_code包含{expected_error_code}")
                allure.attach(f"{face_num}号面避障测试成功", f"{face_num}号面避障测试成功", allure.attachment_type.TEXT)
        
        # 步骤1: 3号面避障测试
        with allure.step("步骤1: 3号面避障测试"):
            with allure.step("切换到半自动模式"):
                response = main_client.set_mode_semi_auto()
                assert response.code == 0, f"切换到半自动模式失败: {response.message}"
                logger.info("已切换到半自动模式")
                wait_seconds(2, "等待模式切换完成")
            execute_action_and_wait(main_client, "半自动切换至母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道移动至(6,2,1)", main_client.semi_mother_move, 6.0, 2.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换子道", main_client.semi_switch_to_son)
            execute_action_and_wait(main_client, "半自动子道行走至(6,4,1)", main_client.semi_son_move, 6.0, 4.0, 1.0)
            execute_action_and_wait(main_client, "半自动子道行走至(6,1,1)", main_client.semi_son_move, 6.0, 1.0, 1.0)
            check_obstacle_result(5, 90513)

        # 步骤2: 1号面避障测试
        with allure.step("步骤2: 1号面避障测试"):
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(5, "等待复位完成")

            with allure.step("半自动正向寻签"):
                response = main_client.semi_tag_forward(x=0.0, y=0.0)
                assert response.code == 0, f"正向寻签指令失败: {response.message}"
                logger.info("已发送半自动正向寻签指令")
                wait_seconds(2, "等待寻签开始")
                logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
                main_client.wait_driving_stopped(timeout=150, interval=1.0)
                logger.info("寻签已完成，driving为false")
                wait_seconds(10, "等待10s")

            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(2, "等待2s")


            execute_action_and_wait(main_client, "半自动子道行走至(6,7,1)", main_client.semi_son_move, 6.0, 7.0,
                                    1.0)

            check_obstacle_result(1, 90512)

        
        # 步骤3: 4号面避障测试
        with allure.step("步骤3: 4号面避障测试"):
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(5, "等待复位完成")
            
            with allure.step("半自动反向寻签"):
                response = main_client.semi_tag_backward(x=0.0, y=0.0)
                assert response.code == 0, f"反向寻签指令失败: {response.message}"
                logger.info("已发送半自动反向寻签指令")
                wait_seconds(2, "等待寻签开始")
                logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
                main_client.wait_driving_stopped(timeout=150, interval=1.0)
                logger.info("寻签已完成，driving为false")
                wait_seconds(10, "等待10s")
            
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(2, "等待2s")
            wait_seconds(2, "等待2s")
            execute_action_and_wait(main_client, "半自动子道行走至(6,6,1)", main_client.semi_son_move, 6.0, 6.0, 1.0)
            execute_action_and_wait(main_client, "半自动切换母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道行走(2,6,1)", main_client.semi_mother_move, 2.0, 6.0, 1.0)
            check_obstacle_result(4, 90515)

        # 步骤4: 2号面避障测试
        with allure.step("步骤4: 2号面避障测试"):
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(5, "等待复位完成")

            with allure.step("半自动正向寻签"):
                response = main_client.semi_tag_forward(x=0.0, y=0.0)
                assert response.code == 0, f"正向寻签指令失败: {response.message}"
                logger.info("已发送半自动正向寻签指令")
                wait_seconds(2, "等待寻签开始")
                logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
                main_client.wait_driving_stopped(timeout=150, interval=1.0)
                logger.info("寻签已完成，driving为false")
                wait_seconds(10, "等待10s")

            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(2, "等待2s")


            execute_action_and_wait(main_client, "半自动母道行走(5,6,1)", main_client.semi_mother_move, 5.0, 6.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换子道", main_client.semi_switch_to_son)
            execute_action_and_wait(main_client, "半自动子道行走至(5,2,1)", main_client.semi_son_move, 5.0, 2.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道行走(1,2,1)", main_client.semi_mother_move, 1.0, 2.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换子道", main_client.semi_switch_to_son)
            execute_action_and_wait(main_client, "半自动子道行走至(1,6,1)", main_client.semi_son_move, 1.0, 6.0,
                                    1.0)
            execute_action_and_wait(main_client, "半自动切换母道", main_client.semi_switch_to_mother)
            execute_action_and_wait(main_client, "半自动母道行走(5,6,1)", main_client.semi_mother_move, 5.0, 6.0,
                                    1.0)
            check_obstacle_result(2, 90514)

        # 步骤5: 复位，正向寻签，等待5s，然后复位，等待2s
        with allure.step("步骤5: 复位和正向寻签"):
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(5, "等待复位完成")

            with allure.step("半自动反向寻签"):
                response = main_client.semi_tag_backward(x=0.0, y=0.0)
                assert response.code == 0, f"反向寻签指令失败: {response.message}"
                logger.info("已发送半自动反向寻签指令")
                wait_seconds(2, "等待寻签开始")
                logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
                main_client.wait_driving_stopped(timeout=150, interval=1.0)
                logger.info("寻签已完成，driving为false")
                wait_seconds(10, "等待10s")
            
            with allure.step("复位"):
                response = main_client.reset()
                assert response.code == 0, f"复位指令失败: {response.message}"
                logger.info("已发送复位指令")
                wait_seconds(2, "等待2s")
        
        with allure.step("写入最终状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("避障测试")
    @allure.title("探货避障测试")
    def test_probe_obstacle(self, main_client, influx_writer, robot_id, config):
        """探货避障测试
        
        测试步骤：
        1. 3号面探货避障测试：
           - 切换到半自动模式
           - 半自动母道移动至 (1,6,1)
           - 换向至子道
           - 半自动顶升
           - 半自动子道移动至 (1,3,1)
        
        2. 1号面探货避障测试：
           - 复位
           - 半自动正向寻签，等待完成
           - 再次复位
           - 半自动下降
           - 半自动子道移动至 (1,2,1)
           - 半自动顶升
           - 半自动子道移动至 (1,6,1)
        """

        def check_obsGoods_result(face_num, expected_error_code):
            """检查避障测试结果：fatal和error_code"""
            wait_seconds(5, "等待5s后刷新state")
            state = main_client.get_state()

            fatal = state.carinfo.fatal if state.carinfo else None
            error_codes = state.carinfo.error_code if state.carinfo and state.carinfo.error_code else []

            status_info = f"""
        fatal: {fatal}
        error_code: {error_codes}
        expected_error_code: {expected_error_code}
                    """
            logger.info(f"{face_num}号面探货避障测试结果:\n{status_info}")
            allure.attach(status_info, f"{face_num}号面探货避障测试结果", allure.attachment_type.TEXT)

            # 验证两个条件
            errors = []

            # 条件1: fatal应该为true
            if fatal is None:
                errors.append("fatal 为 None，无法验证")
            elif fatal != True:
                errors.append(f"fatal ({fatal}) != True，不满足条件")
            else:
                logger.info(f"✓ fatal ({fatal}) == True，满足条件")

            # 条件2: error_code应该包含expected_error_code
            if not error_codes:
                errors.append(f"error_code 为空，不包含 {expected_error_code}")
            elif expected_error_code not in error_codes:
                errors.append(f"error_code ({error_codes}) 不包含 {expected_error_code}")
            else:
                logger.info(f"✓ error_code ({error_codes}) 包含 {expected_error_code}，满足条件")

            # 判断测试是否通过
            if errors:
                error_msg = f"{face_num}号面探货避障测试失败，以下条件不满足：\n" + "\n".join(
                    f"  - {e}" for e in errors)
                logger.error(error_msg)
                allure.attach(error_msg, f"{face_num}号面探货避障测试失败", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                logger.info(f"✓ {face_num}号面探货避障测试成功：fatal为true且error_code包含{expected_error_code}")
                allure.attach(f"{face_num}号面探货避障测试成功", f"{face_num}号面探货避障测试成功",
                              allure.attachment_type.TEXT)
        # 步骤1：3号面探货避障测试
        with allure.step("步骤1：3号面探货避障测试 - 切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            logger.info("已切换到半自动模式")
            wait_seconds(2, "等待模式切换完成")

        with allure.step("步骤1：3号面探货避障测试 - 半自动母道移动至(1,6,1)"):
            execute_action_and_wait(main_client, "半自动母道移动至(1,6,1)", main_client.semi_mother_move, 1.0, 6.0, 1.0)

        with allure.step("步骤1：3号面探货避障测试 - 换向至子道"):
            execute_action_and_wait(main_client, "换向至子道", main_client.semi_switch_to_son)

        with allure.step("步骤1：3号面探货避障测试 - 半自动顶升"):
            execute_action_and_wait(main_client, "半自动顶升", main_client.semi_lift_up)

        with allure.step("步骤1：3号面探货避障测试 - 半自动子道移动至(1,3,1)"):
            execute_action_and_wait(main_client, "半自动子道移动至(1,3,1)", main_client.semi_son_move, 1.0, 3.0, 1.0)
        check_obsGoods_result(3,90511)


        # 步骤2：1号面探货避障测试
        with allure.step("步骤2：1号面探货避障测试 - 复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(5, "等待复位完成")

        with allure.step("步骤2：1号面探货避障测试 - 半自动正向寻签并等待完成"):
            response = main_client.semi_tag_forward(x=0.0, y=0.0)
            assert response.code == 0, f"正向寻签指令失败: {response.message}"
            logger.info("已发送半自动正向寻签指令")
            wait_seconds(2, "等待寻签开始")
            logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
            main_client.wait_driving_stopped(timeout=150, interval=1.0)
            logger.info("寻签已完成，driving为false")
            wait_seconds(5, "等待5s")

        with allure.step("步骤2：1号面探货避障测试 - 再次复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已再次发送复位指令")
            wait_seconds(5, "等待复位完成")

        with allure.step("步骤2：1号面探货避障测试 - 半自动下降"):
            execute_action_and_wait(main_client, "半自动下降", main_client.semi_lift_down)

        with allure.step("步骤2：1号面探货避障测试 - 半自动子道移动至(1,2,1)"):
            execute_action_and_wait(main_client, "半自动子道移动至(1,2,1)", main_client.semi_son_move, 1.0, 2.0, 1.0)

        with allure.step("步骤2：1号面探货避障测试 - 半自动顶升"):
            execute_action_and_wait(main_client, "半自动顶升", main_client.semi_lift_up)

        with allure.step("步骤2：1号面探货避障测试 - 半自动子道移动至(1,6,1)"):
            execute_action_and_wait(main_client, "半自动子道移动至(1,6,1)", main_client.semi_son_move, 1.0, 6.0, 1.0)

        check_obsGoods_result(1, 90510)

        with allure.step("复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(5, "等待复位完成")

        with allure.step("半自动反向寻签"):
            response = main_client.semi_tag_backward(x=0.0, y=0.0)
            assert response.code == 0, f"反向寻签指令失败: {response.message}"
            logger.info("已发送半自动反向寻签指令")
            wait_seconds(2, "等待寻签开始")
            logger.info("开始每隔1s刷新state，等待寻签完成（driving: false）...")
            main_client.wait_driving_stopped(timeout=150, interval=1.0)
            logger.info("寻签已完成，driving为false")
            wait_seconds(10, "等待10s")

        with allure.step("复位"):
            response = main_client.reset()
            assert response.code == 0, f"复位指令失败: {response.message}"
            logger.info("已发送复位指令")
            wait_seconds(5, "等待复位完成")

        with allure.step("半自动下降"):
            execute_action_and_wait(main_client, "半自动下降", main_client.semi_lift_down)

        # 写入最终状态到 InfluxDB
        with allure.step("写入最终状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("生产自动化测试")
    @allure.story("负载测试")
    @allure.title("负载循环测试")
    def test_load_cycle(self, main_client, influx_writer, robot_id, config):
        """负载循环测试
        
        测试步骤：
        1. 切换到半自动模式
        2. 执行200个循环，每个循环包含：
           - 半自动顶升
           - 半自动子道行走至(1,2,1)
           - 半自动切换母道
           - 半自动母道行走（3，2，1）
           - 半自动切换子道
           - 半自动切换母道
           - 半自动母道行走（1，2，1）
           - 半自动切换子道
           - 半自动子道行走至(1,7,1)
           - 半自动下降
        3. 每个动作指令发出后2s开始检测state，driving为false时，再发下一条指令
        4. 期间每1s检测state，如果fatal=true，用例失败
        5. 如果200个循环执行完，没有fatal则说明执行成功
        """
        
        def execute_action(action_name, action_func, *args, **kwargs):
            """执行单个动作并等待完成"""
            logger.info(f"执行动作: {action_name}")
            response = action_func(*args, **kwargs)
            assert response.code == 0, f"{action_name}失败: {response.message}"
            wait_seconds(2, f"等待{action_name}开始")
            logger.info(f"开始每隔1s刷新state，等待{action_name}完成（driving: false）...")
            main_client.wait_driving_stopped(timeout=150, interval=1.0)
            logger.info(f"{action_name}已完成，driving为false")
        
        def check_fatal():
            """检查fatal状态"""
            state = main_client.get_state()
            fatal = state.carinfo.fatal if state.carinfo else None
            if fatal is True:
                error_msg = f"检测到fatal=true，负载循环测试失败"
                logger.error(error_msg)
                allure.attach(f"fatal: {fatal}", "Fatal状态", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            return fatal
        
        def execute_one_cycle(cycle_num):
            """执行一个完整的循环"""
            logger.info(f"========== 开始执行第 {cycle_num} 个循环 ==========")

            execute_action("半自动子道行走至(1,7,1)", main_client.semi_son_move, 1.0, 7.0, 1.0)

            # 1. 半自动顶升
            execute_action("半自动顶升", main_client.semi_lift_up)
            check_fatal()
            
            # 2. 半自动子道行走至(1,2,1)
            execute_action("半自动子道行走至(1,6,1)", main_client.semi_son_move, 1.0, 6.0, 1.0)
            check_fatal()
            
            # 3. 半自动切换母道
            execute_action("半自动切换母道", main_client.semi_switch_to_mother)
            check_fatal()
            
            # 4. 半自动母道行走（4，2，1）
            execute_action("半自动母道行走（2，6，1）", main_client.semi_mother_move, 2.0, 6.0, 1.0)
            check_fatal()
            
            # 5. 半自动切换子道
            execute_action("半自动切换子道", main_client.semi_switch_to_son)
            check_fatal()

            # 2. 半自动子道行走至(1,2,1)
            execute_action("半自动子道行走至(2,9,1)", main_client.semi_son_move, 2.0, 9.0, 1.0)
            check_fatal()

            execute_action("半自动子道行走至(2,6,1)", main_client.semi_son_move, 2.0, 6.0, 1.0)
            check_fatal()
            
            # 6. 半自动切换母道
            execute_action("半自动切换母道", main_client.semi_switch_to_mother)
            check_fatal()
            
            # 7. 半自动母道行走（1，6，1）
            execute_action("半自动母道行走（1，6，1）", main_client.semi_mother_move, 1.0, 6.0, 1.0)
            check_fatal()
            wait_seconds(2, f"等待开始")

            # 8. 半自动切换子道
            
            execute_action("半自动切换子道", main_client.semi_switch_to_son)
            check_fatal()
            
            # 9. 半自动子道行走至(1,7,1)
            execute_action("半自动子道行走至(1,7,1)", main_client.semi_son_move, 1.0, 7.0, 1.0)
            check_fatal()
            
            # 10. 半自动下降
            execute_action("半自动下降", main_client.semi_lift_down)
            check_fatal()
            
            logger.info(f"========== 第 {cycle_num} 个循环执行完成 ==========")
        
        with allure.step("执行200个负载循环"):
            total_cycles = 200
            logger.info(f"开始执行{total_cycles}个负载循环...")
            
            for cycle_num in range(1, total_cycles + 1):
                try:
                    with allure.step(f"执行第 {cycle_num}/{total_cycles} 个循环"):
                        execute_one_cycle(cycle_num)
                        
                        # 每10个循环记录一次进度
                        if cycle_num % 10 == 0:
                            logger.info(f"✓ 已完成 {cycle_num}/{total_cycles} 个循环")
                            allure.attach(f"已完成 {cycle_num}/{total_cycles} 个循环", "循环进度", allure.attachment_type.TEXT)
                            
                            # 写入状态到InfluxDB（每10个循环记录一次）
                            state = main_client.get_state()
                            influx_writer.write_state(robot_id, state)
                except Exception as e:
                    error_msg = f"第 {cycle_num} 个循环执行失败: {str(e)}"
                    logger.error(error_msg)
                    allure.attach(error_msg, "循环执行失败", allure.attachment_type.TEXT)
                    raise
        
        with allure.step("验证循环结果"):
            # 最终检查fatal状态
            state = main_client.get_state()
            fatal = state.carinfo.fatal if state.carinfo else None
            
            if fatal is True:
                error_msg = "负载循环测试失败：最终检查时fatal=true"
                logger.error(error_msg)
                allure.attach(f"fatal: {fatal}", "最终Fatal状态", allure.attachment_type.TEXT)
                pytest.fail(error_msg)
            else:
                success_msg = f"✓ 负载循环测试成功：完成{total_cycles}个循环，fatal={fatal}"
                logger.info(success_msg)
                allure.attach(success_msg, "测试成功", allure.attachment_type.TEXT)
        
        with allure.step("写入最终状态到 InfluxDB"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)
    
#     @allure.feature("生产自动化测试")
#     @allure.story("寻签功能")
#     @allure.title("半自动寻签测试")
#     def test_semi_auto_tag_search(self, main_client, influx_writer, robot_id, config):
#         """半自动寻签测试
#
#         测试步骤：
#         1. 发送复位指令
#         2. 等待5s后，发送半自动反向寻签指令
#         3. 2s后开始刷新state，直到driving为false
#         4. 再次发送复位指令
#         5. 等待5s后，刷新state
#         6. 检验以下条件（全部满足视为通过）：
#            - fatal: false
#            - initialization: 1
#            - is_localized: true
#            - m_hall_value的绝对值小于0.002
#         """
#         with allure.step("发送复位指令"):
#             response = main_client.reset()
#             assert response.code == 0, f"复位指令失败: {response.message}"
#             logger.info("已发送复位指令")
#             wait_seconds(5, "等待复位完成")
#
#         with allure.step("发送半自动反向寻签指令"):
#             response = main_client.semi_tag_backward(x=0.0, y=0.0)
#             assert response.code == 0, f"反向寻签指令失败: {response.message}"
#             logger.info("已发送半自动反向寻签指令")
#             wait_seconds(2, "等待寻签开始")
#
#         with allure.step("等待寻签完成（driving: false）"):
#             logger.info("开始每隔1s刷新state，等待driving为false...")
#             main_client.wait_driving_stopped(timeout=150, interval=1.0)
#             logger.info("寻签已完成，driving为false")
#
#         with allure.step("再次发送复位指令"):
#             response = main_client.reset()
#             assert response.code == 0, f"复位指令失败: {response.message}"
#             logger.info("已再次发送复位指令")
#             wait_seconds(5, "等待复位完成")
#
#         with allure.step("刷新state并验证测试结果"):
#             state = main_client.get_state()
#
#             # 获取需要验证的值
#             fatal = state.carinfo.fatal if state.carinfo else None
#             initialization = state.carinfo.initialization if state.carinfo else None
#             is_localized = state.carinfo.is_localized if state.carinfo else None
#             m_hall_value = state.hallinfo.m_hall_value if state.hallinfo else None
#
#             # 记录状态信息
#             status_info = f"""
# fatal: {fatal}
# initialization: {initialization}
# is_localized: {is_localized}
# m_hall_value: {m_hall_value}
#             """
#             logger.info(f"复位后状态:\n{status_info}")
#             allure.attach(status_info, "复位后状态信息", allure.attachment_type.TEXT)
#
#             # 验证四个条件
#             errors = []
#
#             # 条件1: fatal应该为false
#             if fatal is None:
#                 errors.append("fatal 为 None，无法验证")
#             elif fatal != False:
#                 errors.append(f"fatal ({fatal}) != False，不满足条件")
#             else:
#                 logger.info(f"✓ fatal ({fatal}) == False，满足条件")
#
#             # 条件2: initialization应该为1
#             if initialization is None:
#                 errors.append("initialization 为 None，无法验证")
#             elif initialization != 1:
#                 errors.append(f"initialization ({initialization}) != 1，不满足条件")
#             else:
#                 logger.info(f"✓ initialization ({initialization}) == 1，满足条件")
#
#             # 条件3: is_localized应该为true
#             if is_localized is None:
#                 errors.append("is_localized 为 None，无法验证")
#             elif is_localized != True:
#                 errors.append(f"is_localized ({is_localized}) != True，不满足条件")
#             else:
#                 logger.info(f"✓ is_localized ({is_localized}) == True，满足条件")
#
#             # 条件4: m_hall_value的绝对值 < 0.002
#             if m_hall_value is None:
#                 errors.append("m_hall_value 为 None，无法验证")
#             else:
#                 abs_m_hall = abs(m_hall_value)
#                 if abs_m_hall >= 0.002:
#                     errors.append(f"m_hall_value的绝对值 ({abs_m_hall}) >= 0.002，不满足条件")
#                 else:
#                     logger.info(f"✓ m_hall_value的绝对值 ({abs_m_hall}) < 0.002，满足条件")
#
#             # 判断测试是否通过
#             if errors:
#                 error_msg = "半自动寻签测试失败，以下条件不满足：\n" + "\n".join(f"  - {e}" for e in errors)
#                 logger.error(error_msg)
#                 allure.attach(error_msg, "验证失败", allure.attachment_type.TEXT)
#                 pytest.fail(error_msg)
#             else:
#                 logger.info("✓ 半自动寻签测试通过：所有验证条件均满足")
#                 allure.attach("半自动寻签测试通过：所有验证条件均满足", "验证成功", allure.attachment_type.TEXT)
#
#         with allure.step("写入状态到 InfluxDB"):
#             influx_writer.write_state(robot_id, state)
#
    
    @allure.feature("生产自动化测试")
    @allure.story("完整测试流程")
    @allure.title("完整生产自动化测试流程")
    def test_full_production_workflow(self, main_client, influx_writer, robot_id, config):
        """完整生产自动化测试流程
        
        按照顺序执行所有生产自动化测试用例：
        1. 各软件版本检查
        2. 子道行走动作测试
        3. 换向动作测试
        4. 马蹄光电测试
        5. 母道行走动作测试
        6. 顶升下降动作测试
        7. ROBOX急停功能测试
        8. IMU测试
        9. 避障传感器标定
        10. 行走避障测试
        11. 负载循环测试
        
        注意：此测试用例会按顺序执行所有测试，耗时较长
        """
        with allure.step("执行完整生产自动化测试流程"):
            logger.info("=" * 80)
            logger.info("开始执行完整生产自动化测试流程")
            logger.info("=" * 80)
            
            # 记录开始时间
            import time
            start_time = time.time()
            
            # 按顺序执行所有测试
            test_results = []
            
            try:
                # 1. 各软件版本检查
                with allure.step("1. 各软件版本检查"):
                    logger.info("=" * 60)
                    logger.info("执行测试：各软件版本检查")
                    logger.info("=" * 60)
                    try:
                        self.test_software_versions(main_client, influx_writer, robot_id, config)
                        test_results.append(("各软件版本检查", "通过"))
                        logger.info("✓ 各软件版本检查：通过")
                    except Exception as e:
                        test_results.append(("各软件版本检查", f"失败: {str(e)}"))
                        logger.error(f"✗ 各软件版本检查：失败 - {e}")
                        raise
                
                # 2. 子道行走动作测试
                with allure.step("2. 子道行走动作测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：子道行走动作测试")
                    logger.info("=" * 60)
                    try:
                        self.test_son_track_movement(main_client, influx_writer, robot_id, config)
                        test_results.append(("子道行走动作测试", "通过"))
                        logger.info("✓ 子道行走动作测试：通过")
                    except Exception as e:
                        test_results.append(("子道行走动作测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 子道行走动作测试：失败 - {e}")
                        raise
                
                # 3. 换向动作测试
                with allure.step("3. 换向动作测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：换向动作测试")
                    logger.info("=" * 60)
                    try:
                        self.test_direction_switch(main_client, influx_writer, robot_id, config)
                        test_results.append(("换向动作测试", "通过"))
                        logger.info("✓ 换向动作测试：通过")
                    except Exception as e:
                        test_results.append(("换向动作测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 换向动作测试：失败 - {e}")
                        raise
                
                # 4. 马蹄光电测试
                with allure.step("4. 马蹄光电测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：马蹄光电测试")
                    logger.info("=" * 60)
                    try:
                        self.test_horsetoe_photoelectric(main_client, influx_writer, robot_id, config)
                        test_results.append(("马蹄光电测试", "通过"))
                        logger.info("✓ 马蹄光电测试：通过")
                    except Exception as e:
                        test_results.append(("马蹄光电测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 马蹄光电测试：失败 - {e}")
                        raise
                
                # 5. 母道行走动作测试
                with allure.step("5. 母道行走动作测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：母道行走动作测试")
                    logger.info("=" * 60)
                    try:
                        self.test_mother_track_movement(main_client, influx_writer, robot_id, config)
                        test_results.append(("母道行走动作测试", "通过"))
                        logger.info("✓ 母道行走动作测试：通过")
                    except Exception as e:
                        test_results.append(("母道行走动作测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 母道行走动作测试：失败 - {e}")
                        raise
                
                # 6. 顶升下降动作测试
                with allure.step("6. 顶升下降动作测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：顶升下降动作测试")
                    logger.info("=" * 60)
                    try:
                        self.test_lift_up_down(main_client, influx_writer, robot_id, config)
                        test_results.append(("顶升下降动作测试", "通过"))
                        logger.info("✓ 顶升下降动作测试：通过")
                    except Exception as e:
                        test_results.append(("顶升下降动作测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 顶升下降动作测试：失败 - {e}")
                        raise
                
                # 7. ROBOX急停功能测试
                with allure.step("7. ROBOX急停功能测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：ROBOX急停功能测试")
                    logger.info("=" * 60)
                    try:
                        self.test_robox_emergency_stop(main_client, influx_writer, robot_id, config)
                        test_results.append(("ROBOX急停功能测试", "通过"))
                        logger.info("✓ ROBOX急停功能测试：通过")
                    except Exception as e:
                        test_results.append(("ROBOX急停功能测试", f"失败: {str(e)}"))
                        logger.error(f"✗ ROBOX急停功能测试：失败 - {e}")
                        raise
                
                # 8. IMU测试
                with allure.step("8. IMU测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：IMU测试")
                    logger.info("=" * 60)
                    try:
                        self.test_imu(main_client, influx_writer, robot_id, config)
                        test_results.append(("IMU测试", "通过"))
                        logger.info("✓ IMU测试：通过")
                    except Exception as e:
                        test_results.append(("IMU测试", f"失败: {str(e)}"))
                        logger.error(f"✗ IMU测试：失败 - {e}")
                        raise
                
                # 9. 避障传感器标定
                with allure.step("9. 避障传感器标定"):
                    logger.info("=" * 60)
                    logger.info("执行测试：避障传感器标定")
                    logger.info("=" * 60)
                    try:
                        self.test_obstacle_sensor_calibration(main_client, influx_writer, robot_id, config)
                        test_results.append(("避障传感器标定", "通过"))
                        logger.info("✓ 避障传感器标定：通过")
                    except Exception as e:
                        test_results.append(("避障传感器标定", f"失败: {str(e)}"))
                        logger.error(f"✗ 避障传感器标定：失败 - {e}")
                        raise
                
                # 10. 行走避障测试
                with allure.step("10. 行走避障测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：行走避障测试")
                    logger.info("=" * 60)
                    try:
                        self.test_walking_obstacle(main_client, influx_writer, robot_id, config)
                        test_results.append(("行走避障测试", "通过"))
                        logger.info("✓ 行走避障测试：通过")
                    except Exception as e:
                        test_results.append(("行走避障测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 行走避障测试：失败 - {e}")
                        raise
                
                # 11. 负载循环测试
                with allure.step("11. 负载循环测试"):
                    logger.info("=" * 60)
                    logger.info("执行测试：负载循环测试")
                    logger.info("=" * 60)
                    try:
                        self.test_load_cycle(main_client, influx_writer, robot_id, config)
                        test_results.append(("负载循环测试", "通过"))
                        logger.info("✓ 负载循环测试：通过")
                    except Exception as e:
                        test_results.append(("负载循环测试", f"失败: {str(e)}"))
                        logger.error(f"✗ 负载循环测试：失败 - {e}")
                        raise
                
            except Exception as e:
                # 记录失败信息
                logger.error(f"完整测试流程执行失败: {e}")
                raise
            
            finally:
                # 计算总耗时
                end_time = time.time()
                total_time = end_time - start_time
                hours = int(total_time // 3600)
                minutes = int((total_time % 3600) // 60)
                seconds = int(total_time % 60)
                
                # 生成测试结果摘要
                logger.info("=" * 80)
                logger.info("完整生产自动化测试流程执行完成")
                logger.info("=" * 80)
                logger.info(f"总耗时: {hours}小时 {minutes}分钟 {seconds}秒")
                logger.info("测试结果摘要:")
                for test_name, result in test_results:
                    status_icon = "✓" if result == "通过" else "✗"
                    logger.info(f"  {status_icon} {test_name}: {result}")
                
                # 统计通过和失败的测试数量
                passed_count = sum(1 for _, result in test_results if result == "通过")
                failed_count = len(test_results) - passed_count
                
                summary_info = f"""
完整测试流程执行摘要：
- 总测试数: {len(test_results)}
- 通过: {passed_count}
- 失败: {failed_count}
- 总耗时: {hours}小时 {minutes}分钟 {seconds}秒

详细结果:
{chr(10).join(f"  {'✓' if result == '通过' else '✗'} {name}: {result}" for name, result in test_results)}
                """
                logger.info(summary_info)
                allure.attach(summary_info, "完整测试流程执行摘要", allure.attachment_type.TEXT)
                
                # 如果有失败的测试，抛出异常
                if failed_count > 0:
                    error_msg = f"完整测试流程执行失败：{failed_count}个测试失败"
                    logger.error(error_msg)
                    pytest.fail(error_msg)
                else:
                    success_msg = f"✓ 完整测试流程执行成功：所有{passed_count}个测试均通过"
                    logger.info(success_msg)
                    allure.attach(success_msg, "测试成功", allure.attachment_type.TEXT)

