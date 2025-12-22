"""
WCS 流程测试（使用 RealWcsClient）
"""
import os
import json
from pathlib import Path
import pytest
import allure
from loguru import logger

from autotest.utils.timeouts import wait_seconds, wait_until


@pytest.mark.wcs
class TestWcsFlow:
    """WCS 流程测试类"""
    
    # 类变量：记录每个测试函数的执行次数
    _execution_counts = {}
    
    def _get_wcs_target_config(self, test_id: str, execution_index: int = None):
        """
        从测试计划配置或默认值获取WCS目标位置配置
        
        Args:
            test_id: 测试用例ID（如 "wcs_move"）
            execution_index: 执行索引（用于区分同一test_id的多次执行，从0开始）。如果为None，则自动从类变量获取
        
        Returns:
            tuple: (target_binno, target_storage_x, target_storage_y, area_id)
        """
        # 如果execution_index未指定，尝试从类变量获取
        if execution_index is None:
            execution_index = self._execution_counts.get(test_id, 0)
        
        # 默认值
        default_binno = "0608R"
        default_storage_x = 6
        default_storage_y = 8
        default_area_id = 1
        
        # 检查是否使用测试计划配置
        use_test_plan = os.getenv("USE_TEST_PLAN", "0") == "1"
        config_file = os.getenv("TEST_PLAN_CONFIG_FILE", "")
        
        if use_test_plan and config_file and Path(config_file).exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
                
                # 支持新格式（包含execution_order）和旧格式（直接是config字典）
                if isinstance(config_data, dict) and "configs" in config_data:
                    # 新格式：包含execution_order
                    test_plan_config = config_data.get("configs", {})
                    execution_order = config_data.get("execution_order", [])
                    
                    # 查找当前test_id和execution_index对应的配置
                    matching_executions = [e for e in execution_order if e.get("test_id") == test_id]
                    if matching_executions and execution_index < len(matching_executions):
                        target_execution = matching_executions[execution_index]
                        target_config = target_execution.get("config")
                        if target_config:
                            target_binno = target_config.get("binno", default_binno)
                            target_storage_x = target_config.get("storage_x", default_storage_x)
                            target_storage_y = target_config.get("storage_y", default_storage_y)
                            area_id = target_config.get("area_id", default_area_id)
                            logger.info(f"从测试计划读取配置（执行#{execution_index}） - {test_id}: binno={target_binno}, x={target_storage_x}, y={target_storage_y}, area_id={area_id}")
                            return target_binno, target_storage_x, target_storage_y, area_id
                    
                    # 如果找不到对应索引的配置，尝试使用test_id（可能是最后一次的配置）
                    if test_id in test_plan_config:
                        config = test_plan_config[test_id]
                        target_binno = config.get("binno", default_binno)
                        target_storage_x = config.get("storage_x", default_storage_x)
                        target_storage_y = config.get("storage_y", default_storage_y)
                        area_id = config.get("area_id", default_area_id)
                        logger.info(f"从测试计划读取配置（使用最后一次配置） - {test_id}: binno={target_binno}, x={target_storage_x}, y={target_storage_y}, area_id={area_id}")
                        return target_binno, target_storage_x, target_storage_y, area_id
                else:
                    # 旧格式：直接是config字典
                    test_plan_config = config_data
                    if test_id in test_plan_config:
                        config = test_plan_config[test_id]
                        target_binno = config.get("binno", default_binno)
                        target_storage_x = config.get("storage_x", default_storage_x)
                        target_storage_y = config.get("storage_y", default_storage_y)
                        area_id = config.get("area_id", default_area_id)
                        logger.info(f"从测试计划读取配置 - {test_id}: binno={target_binno}, x={target_storage_x}, y={target_storage_y}, area_id={area_id}")
                        return target_binno, target_storage_x, target_storage_y, area_id
            except Exception as e:
                logger.warning(f"读取测试计划配置失败，使用默认值: {e}")
        
        # 使用默认值
        logger.info(f"使用默认配置 - {test_id}: binno={default_binno}, x={default_storage_x}, y={default_storage_y}, area_id={default_area_id}")
        return default_binno, default_storage_x, default_storage_y, default_area_id
    
    @allure.feature("WCS")
    @allure.story("移动")
    @allure.title("WCS 移动任务")
    def test_wcs_move(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 移动任务"""
        target_x, target_y = 1500.0, 800.0
        
        with allure.step(f"发送 WCS 移动任务: ({target_x}, {target_y})"):
            result = wcs_client.move(x=target_x, y=target_y)
            assert result.get("success"), f"WCS 移动失败: {result}"
            allure.attach(str(result), "WCS 响应", allure.attachment_type.TEXT)
        
        with allure.step("验证任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("取放货")
    @allure.title("WCS 取货任务")
    def test_wcs_pick(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 取货任务"""
        location = "A-01-01"
        
        with allure.step(f"发送 WCS 取货任务: {location}"):
            result = wcs_client.pick(location=location)
            assert result.get("success"), f"WCS 取货失败: {result}"
            assert result.get("has_cargo") is True, "取货后应有货物"
            allure.attach(str(result), "WCS 响应", allure.attachment_type.TEXT)
        
        with allure.step("验证任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("取放货")
    @allure.title("WCS 放货任务")
    def test_wcs_unpick(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 放货任务"""
        location = "B-02-03"
        
        with allure.step(f"发送 WCS 放货任务: {location}"):
            result = wcs_client.unpick(location=location)
            assert result.get("success"), f"WCS 放货失败: {result}"
            assert result.get("has_cargo") is False, "放货后应无货物"
            allure.attach(str(result), "WCS 响应", allure.attachment_type.TEXT)
        
        with allure.step("验证任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("充电")
    @allure.title("WCS 充电任务")
    def test_wcs_charge(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 充电任务"""
        with allure.step("发送 WCS 充电任务"):
            result = wcs_client.charge()
            assert result.get("success"), f"WCS 充电失败: {result}"
            assert result.get("charging") is True, "应处于充电状态"
            allure.attach(str(result), "WCS 响应", allure.attachment_type.TEXT)
        
        with allure.step("验证任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("充电")
    @allure.title("WCS 停止充电任务")
    def test_wcs_uncharge(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 停止充电任务"""
        with allure.step("发送 WCS 停止充电任务"):
            result = wcs_client.uncharge()
            assert result.get("success"), f"WCS 停止充电失败: {result}"
            assert result.get("charging") is False, "应停止充电"
            allure.attach(str(result), "WCS 响应", allure.attachment_type.TEXT)
        
        with allure.step("验证任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("综合流程")
    @allure.title("WCS 完整作业流程")
    def test_wcs_full_workflow(self, wcs_client, main_client, influx_writer, robot_id):
        """测试 WCS 完整作业流程：移动 -> 取货 -> 移动 -> 放货"""
        with allure.step("步骤1：移动到取货位置"):
            result = wcs_client.move(x=1000.0, y=500.0)
            assert result.get("success"), f"移动失败: {result}"
        
        with allure.step("步骤2：执行取货"):
            result = wcs_client.pick(location="A-01-01")
            assert result.get("success"), f"取货失败: {result}"
            assert result.get("has_cargo") is True
        
        with allure.step("步骤3：移动到放货位置"):
            result = wcs_client.move(x=2000.0, y=1500.0)
            assert result.get("success"), f"移动失败: {result}"
        
        with allure.step("步骤4：执行放货"):
            result = wcs_client.unpick(location="B-02-03")
            assert result.get("success"), f"放货失败: {result}"
            assert result.get("has_cargo") is False
        
        with allure.step("验证最终任务状态为空闲"):
            status = wcs_client.get_task_status()
            assert status["status"] == "idle", f"任务未完成: {status}"
        
        with allure.step("获取小车最终状态"):
            state = main_client.get_state()
            allure.attach(str(state.carinfo), "车辆信息", allure.attachment_type.TEXT)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("移动")
    @allure.title("WCS 移动任务")
    def test_wcs_move(self, wcs_client, main_client, influx_writer, robot_id, config):
        """
        测试 WCS 移动任务
        1. 检测是否为联机模式，如不是，首先校准位置，等待10s，执行wcs切换联机
        2. 等待10s，执行wcs移动至目标位置
        3. 等待任务完成后，校验小车state的storage_x和storage_y
        """
        # 获取当前执行索引（用于区分同一测试的多次执行）
        test_id = "wcs_move"
        execution_index = self._execution_counts.get(test_id, 0)
        self._execution_counts[test_id] = execution_index + 1
        
        # 从测试计划配置或默认值获取目标位置
        target_binno, target_storage_x, target_storage_y, area_id = self._get_wcs_target_config(test_id, execution_index)
        
        with allure.step("步骤1：检测当前模式并切换到联机模式"):
            # 获取当前WCS状态，检查是否为联机模式
            wcs_status = wcs_client.get_rgv_status()
            current_model = wcs_status.get("model", "")
            logger.info(f"当前WCS模式: {current_model}")
            
            if current_model != "AUTOMATIC":
                logger.info("当前不是联机模式，需要先校准位置并切换到联机模式")
                
                # 获取小车当前状态，用于校准位置
                state = main_client.get_state()
                if not state.location:
                    pytest.fail("无法获取小车位置信息，无法进行校准")
                
                storage_x = state.location.storage_x
                storage_y = state.location.storage_y
                location_z = state.location.z
                
                if storage_x is None or storage_y is None or location_z is None:
                    pytest.fail(f"位置信息不完整: storage_x={storage_x}, storage_y={storage_y}, z={location_z}")
                
                # 校准位置
                with allure.step(f"校准位置: storage_x={storage_x}, storage_y={storage_y}, area_id={int(location_z)}"):
                    try:
                        correct_result = wcs_client.correct_position(
                            storage_x=storage_x,
                            storage_y=storage_y,
                            area_id=int(location_z)
                        )
                        logger.info(f"位置校准成功: {correct_result.get('mapName')}")
                        allure.attach(str(correct_result), "校准结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"位置校准失败: {e}")
                
                # 等待10秒
                wait_seconds(10, "等待校准完成")
                
                # 切换到联机模式
                with allure.step("切换到联机模式"):
                    try:
                        change_result = wcs_client.change_to_automatic()
                        logger.info(f"模式切换成功: {change_result.get('model')}")
                        allure.attach(str(change_result), "模式切换结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"切换到联机模式失败: {e}")
            else:
                logger.info("当前已经是联机模式，跳过模式切换")
        
        with allure.step(f"步骤2：等待10s后执行WCS移动至{target_binno}"):
            wait_seconds(10, "等待模式切换稳定")
            
            # 执行移动任务
            move_result = wcs_client.move(binno=target_binno, area_id=area_id)
            logger.info(f"移动任务已发送: {move_result}")
            allure.attach(str(move_result), "移动任务结果", allure.attachment_type.TEXT)
            
            # 验证任务是否成功提交
            assert move_result.get("code") == 200 or move_result.get("success") is True, f"移动任务提交失败: {move_result}"
        
        with allure.step("步骤3：等待任务完成"):
            # 等待任务完成，通过检查currentTaskStatusName是否为"空闲中"
            wait_seconds(10, "等待任务开始执行")
            def check_task_completed():
                status = wcs_client.get_rgv_status()
                task_status = status.get("currentTaskStatusName", "")
                logger.debug(f"当前任务状态: {task_status}")
                return task_status == "空闲中"
            
            try:
                wait_until(
                    condition=check_task_completed,
                    timeout=300,  # 5分钟超时
                    interval=2.0,  # 每2秒检查一次
                    error_msg="等待WCS移动任务完成超时"
                )
                logger.info("WCS移动任务已完成")
            except Exception as e:
                pytest.fail(f"等待任务完成超时: {e}")
        
        with allure.step("步骤4：校验小车state的storage_x和storage_y"):
            # 获取小车最终状态
            state = main_client.get_state()
            
            if not state.location:
                pytest.fail("无法获取小车位置信息")
            
            actual_storage_x = state.location.storage_x
            actual_storage_y = state.location.storage_y
            
            logger.info(f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}")
            logger.info(f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}")
            
            allure.attach(
                f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}\n"
                f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}",
                "位置校验结果",
                allure.attachment_type.TEXT
            )
            
            # 校验位置
            assert actual_storage_x == target_storage_x, \
                f"storage_x不匹配: 期望={target_storage_x}, 实际={actual_storage_x}"
            assert actual_storage_y == target_storage_y, \
                f"storage_y不匹配: 期望={target_storage_y}, 实际={actual_storage_y}"
            
            logger.info(f"位置校验通过: storage_x={actual_storage_x}, storage_y={actual_storage_y}")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("取货")
    @allure.title("WCS 取货测试")
    def test_wcs_pick(self, wcs_client, main_client, influx_writer, robot_id, config):
        """
        测试 WCS 取货任务
        1. 检测是否为联机模式，如不是，首先校准位置，等待10s，执行wcs切换联机
        2. 等待10s，执行wcs取货至目标位置
        3. 等待任务完成后，校验小车state的storage_x和storage_y，load为true
        """
        # 获取当前执行索引（用于区分同一测试的多次执行）
        test_id = "wcs_pick"
        execution_index = self._execution_counts.get(test_id, 0)
        self._execution_counts[test_id] = execution_index + 1
        
        # 从测试计划配置或默认值获取目标位置
        target_binno, target_storage_x, target_storage_y, area_id = self._get_wcs_target_config(test_id, execution_index)
        
        with allure.step("步骤1：检测当前模式并切换到联机模式"):
            # 获取当前WCS状态，检查是否为联机模式
            wcs_status = wcs_client.get_rgv_status()
            current_model = wcs_status.get("model", "")
            logger.info(f"当前WCS模式: {current_model}")
            
            if current_model != "AUTOMATIC":
                logger.info("当前不是联机模式，需要先校准位置并切换到联机模式")
                
                # 获取小车当前状态，用于校准位置
                state = main_client.get_state()
                if not state.location:
                    pytest.fail("无法获取小车位置信息，无法进行校准")
                
                storage_x = state.location.storage_x
                storage_y = state.location.storage_y
                location_z = state.location.z
                
                if storage_x is None or storage_y is None or location_z is None:
                    pytest.fail(f"位置信息不完整: storage_x={storage_x}, storage_y={storage_y}, z={location_z}")
                
                # 校准位置
                with allure.step(f"校准位置: storage_x={storage_x}, storage_y={storage_y}, area_id={int(location_z)}"):
                    try:
                        correct_result = wcs_client.correct_position(
                            storage_x=storage_x,
                            storage_y=storage_y,
                            area_id=int(location_z)
                        )
                        logger.info(f"位置校准成功: {correct_result.get('mapName')}")
                        allure.attach(str(correct_result), "校准结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"位置校准失败: {e}")
                
                # 等待10秒
                wait_seconds(10, "等待校准完成")
                
                # 切换到联机模式
                with allure.step("切换到联机模式"):
                    try:
                        change_result = wcs_client.change_to_automatic()
                        logger.info(f"模式切换成功: {change_result.get('model')}")
                        allure.attach(str(change_result), "模式切换结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"切换到联机模式失败: {e}")
            else:
                logger.info("当前已经是联机模式，跳过模式切换")
        
        with allure.step(f"步骤2：等待10s后执行WCS取货至{target_binno}"):
            wait_seconds(10, "等待模式切换稳定")
            
            # 执行取货任务
            pick_result = wcs_client.pick(binno=target_binno, area_id=area_id)
            logger.info(f"取货任务已发送: {pick_result}")
            allure.attach(str(pick_result), "取货任务结果", allure.attachment_type.TEXT)
            
            # 验证任务是否成功提交
            assert pick_result.get("code") == 200 or pick_result.get("success") is True, f"取货任务提交失败: {pick_result}"
        
        with allure.step("步骤3：等待任务完成"):
            # 等待任务完成，通过检查currentTaskStatusName是否为"空闲中"
            wait_seconds(10, "等待任务开始执行")
            def check_task_completed():
                status = wcs_client.get_rgv_status()
                task_status = status.get("currentTaskStatusName", "")
                logger.debug(f"当前任务状态: {task_status}")
                return task_status == "空闲中"
            
            try:
                wait_until(
                    condition=check_task_completed,
                    timeout=300,  # 5分钟超时
                    interval=2.0,  # 每2秒检查一次
                    error_msg="等待WCS取货任务完成超时"
                )
                logger.info("WCS取货任务已完成")
            except Exception as e:
                pytest.fail(f"等待任务完成超时: {e}")
        
        with allure.step("步骤4：校验小车state的storage_x、storage_y和load状态"):
            # 获取小车最终状态
            state = main_client.get_state()
            
            if not state.location:
                pytest.fail("无法获取小车位置信息")
            
            if not state.carinfo:
                pytest.fail("无法获取小车信息")
            
            actual_storage_x = state.location.storage_x
            actual_storage_y = state.location.storage_y
            actual_load = state.carinfo.load
            
            logger.info(f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}")
            logger.info(f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}")
            logger.info(f"期望负载: load=True, 实际负载: load={actual_load}")
            
            allure.attach(
                f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}\n"
                f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}\n"
                f"期望负载: load=True, 实际负载: load={actual_load}",
                "位置和负载校验结果",
                allure.attachment_type.TEXT
            )
            
            # 校验位置
            assert actual_storage_x == target_storage_x, \
                f"storage_x不匹配: 期望={target_storage_x}, 实际={actual_storage_x}"
            assert actual_storage_y == target_storage_y, \
                f"storage_y不匹配: 期望={target_storage_y}, 实际={actual_storage_y}"
            
            # 校验负载状态
            assert actual_load is True, \
                f"load状态不匹配: 期望=True, 实际={actual_load}"
            
            logger.info(f"位置和负载校验通过: storage_x={actual_storage_x}, storage_y={actual_storage_y}, load={actual_load}")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("WCS")
    @allure.story("放货")
    @allure.title("WCS 放货测试")
    def test_wcs_unpick(self, wcs_client, main_client, influx_writer, robot_id, config):
        """
        测试 WCS 放货任务
        1. 检测是否为联机模式，如不是，首先校准位置，等待10s，执行wcs切换联机
        2. 等待10s，执行wcs放货至目标位置
        3. 等待任务完成后，校验小车state的storage_x和storage_y，load为false
        """
        # 获取当前执行索引（用于区分同一测试的多次执行）
        test_id = "wcs_unpick"
        execution_index = self._execution_counts.get(test_id, 0)
        self._execution_counts[test_id] = execution_index + 1
        
        # 从测试计划配置或默认值获取目标位置
        target_binno, target_storage_x, target_storage_y, area_id = self._get_wcs_target_config(test_id, execution_index)
        
        with allure.step("步骤1：检测当前模式并切换到联机模式"):
            # 获取当前WCS状态，检查是否为联机模式
            wcs_status = wcs_client.get_rgv_status()
            current_model = wcs_status.get("model", "")
            logger.info(f"当前WCS模式: {current_model}")
            
            if current_model != "AUTOMATIC":
                logger.info("当前不是联机模式，需要先校准位置并切换到联机模式")
                
                # 获取小车当前状态，用于校准位置
                state = main_client.get_state()
                if not state.location:
                    pytest.fail("无法获取小车位置信息，无法进行校准")
                
                storage_x = state.location.storage_x
                storage_y = state.location.storage_y
                location_z = state.location.z
                
                if storage_x is None or storage_y is None or location_z is None:
                    pytest.fail(f"位置信息不完整: storage_x={storage_x}, storage_y={storage_y}, z={location_z}")
                
                # 校准位置
                with allure.step(f"校准位置: storage_x={storage_x}, storage_y={storage_y}, area_id={int(location_z)}"):
                    try:
                        correct_result = wcs_client.correct_position(
                            storage_x=storage_x,
                            storage_y=storage_y,
                            area_id=int(location_z)
                        )
                        logger.info(f"位置校准成功: {correct_result.get('mapName')}")
                        allure.attach(str(correct_result), "校准结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"位置校准失败: {e}")
                
                # 等待10秒
                wait_seconds(10, "等待校准完成")
                
                # 切换到联机模式
                with allure.step("切换到联机模式"):
                    try:
                        change_result = wcs_client.change_to_automatic()
                        logger.info(f"模式切换成功: {change_result.get('model')}")
                        allure.attach(str(change_result), "模式切换结果", allure.attachment_type.TEXT)
                    except Exception as e:
                        pytest.fail(f"切换到联机模式失败: {e}")
            else:
                logger.info("当前已经是联机模式，跳过模式切换")
        
        with allure.step(f"步骤2：等待10s后执行WCS放货至{target_binno}"):
            wait_seconds(10, "等待模式切换稳定")
            
            # 执行放货任务
            unpick_result = wcs_client.unpick(binno=target_binno, area_id=area_id)
            logger.info(f"放货任务已发送: {unpick_result}")
            allure.attach(str(unpick_result), "放货任务结果", allure.attachment_type.TEXT)
            
            # 验证任务是否成功提交
            assert unpick_result.get("code") == 200 or unpick_result.get("success") is True, f"放货任务提交失败: {unpick_result}"
        
        with allure.step("步骤3：等待任务完成"):
            # 等待任务完成，通过检查currentTaskStatusName是否为"空闲中"
            wait_seconds(10, "等待任务开始执行")
            def check_task_completed():
                status = wcs_client.get_rgv_status()
                task_status = status.get("currentTaskStatusName", "")
                logger.debug(f"当前任务状态: {task_status}")
                return task_status == "空闲中"
            
            try:
                wait_until(
                    condition=check_task_completed,
                    timeout=300,  # 5分钟超时
                    interval=2.0,  # 每2秒检查一次
                    error_msg="等待WCS放货任务完成超时"
                )
                logger.info("WCS放货任务已完成")
            except Exception as e:
                pytest.fail(f"等待任务完成超时: {e}")
        
        with allure.step("步骤4：校验小车state的storage_x、storage_y和load状态"):
            # 获取小车最终状态
            state = main_client.get_state()
            
            if not state.location:
                pytest.fail("无法获取小车位置信息")
            
            if not state.carinfo:
                pytest.fail("无法获取小车信息")
            
            actual_storage_x = state.location.storage_x
            actual_storage_y = state.location.storage_y
            actual_load = state.carinfo.load
            
            logger.info(f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}")
            logger.info(f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}")
            logger.info(f"期望负载: load=False, 实际负载: load={actual_load}")
            
            allure.attach(
                f"期望位置: storage_x={target_storage_x}, storage_y={target_storage_y}\n"
                f"实际位置: storage_x={actual_storage_x}, storage_y={actual_storage_y}\n"
                f"期望负载: load=False, 实际负载: load={actual_load}",
                "位置和负载校验结果",
                allure.attachment_type.TEXT
            )
            
            # 校验位置
            assert actual_storage_x == target_storage_x, \
                f"storage_x不匹配: 期望={target_storage_x}, 实际={actual_storage_x}"
            assert actual_storage_y == target_storage_y, \
                f"storage_y不匹配: 期望={target_storage_y}, 实际={actual_storage_y}"
            
            # 校验负载状态
            assert actual_load is False, \
                f"load状态不匹配: 期望=False, 实际={actual_load}"
            
            logger.info(f"位置和负载校验通过: storage_x={actual_storage_x}, storage_y={actual_storage_y}, load={actual_load}")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)





