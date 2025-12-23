"""
避障阈值标定测试
"""
import pytest
import allure
from loguru import logger
from urllib.parse import urlparse

from autotest.core.asserts import assert_odometry
from autotest.utils.timeouts import wait_seconds
from autotest.clients.ssh_client import SSHClient


# 标定点坐标（示例，根据实际调整）
CALIBRATION_POINTS = {
    1: {"x": 100.0, "y": 100.0, "name": "1号面标定点"},
    2: {"x": 200.0, "y": 100.0, "name": "2号面标定点"},
    3: {"x": 300.0, "y": 100.0, "name": "3号面标定点"},
    4: {"x": 400.0, "y": 100.0, "name": "4号面标定点"},
}


@pytest.mark.calibration
class TestCalibration:
    """避障阈值标定测试"""
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("1号面避障标定")
    def test_calibration_face_1(self, main_client, influx_writer, robot_id, calib_tolerance, config):
        """测试 1 号面避障标定"""
        face = 1
        point = CALIBRATION_POINTS[face]
        
        with allure.step("切换到半自动模式"):
            main_client.set_mode_semi_auto()
            wait_seconds(1, "等待模式切换")
        
        with allure.step(f"移动到{point['name']}: ({point['x']}, {point['y']})"):
            main_client.semi_mother_move(x=point["x"], y=point["y"])
            wait_seconds(config.test.wait_move_sec, "等待移动")
            main_client.wait_driving_stopped(timeout=60)
        
        with allure.step("验证位置精度"):
            state = main_client.get_state()
            if state.location and state.location.x is not None and state.location.y is not None:
                assert_odometry(
                    state.location.x, state.location.y,
                    point["x"], point["y"],
                    tolerance_mm=calib_tolerance
                )
        
        with allure.step("读取避障/探货数据"):
            state = main_client.get_state()
            if state.obsinfo:
                obs_distance = state.obsinfo.mom_forward or 0
                obs_strength = state.obsinfo.mom_forward_strength or 8000
                
                logger.info(f"{point['name']} 避障距离: {obs_distance}")
                logger.info(f"{point['name']} 避障强度: {obs_strength}")
                
                allure.attach(
                    f"避障距离: {obs_distance}\n避障强度: {obs_strength}",
                    f"{point['name']} 数据",
                    allure.attachment_type.TEXT
                )
            else:
                logger.warning("避障信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("2号面避障标定")
    def test_calibration_face_2(self, main_client, influx_writer, robot_id, calib_tolerance, config):
        """测试 2 号面避障标定"""
        face = 2
        point = CALIBRATION_POINTS[face]
        
        with allure.step("切换到半自动模式"):
            main_client.set_mode_semi_auto()
            wait_seconds(1, "等待模式切换")
        
        with allure.step(f"移动到{point['name']}: ({point['x']}, {point['y']})"):
            main_client.semi_mother_move(x=point["x"], y=point["y"])
            wait_seconds(config.test.wait_move_sec, "等待移动")
            main_client.wait_driving_stopped(timeout=60)
        
        with allure.step("验证位置精度"):
            state = main_client.get_state()
            if state.location and state.location.x is not None and state.location.y is not None:
                assert_odometry(
                    state.location.x, state.location.y,
                    point["x"], point["y"],
                    tolerance_mm=calib_tolerance
                )
        
        with allure.step("读取避障/探货数据"):
            state = main_client.get_state()
            if state.obsinfo:
                obs_distance = state.obsinfo.mom_backward or 0
                obs_strength = state.obsinfo.mom_backward_strength or 8000
                
                logger.info(f"{point['name']} 避障距离: {obs_distance}")
                logger.info(f"{point['name']} 避障强度: {obs_strength}")
                
                allure.attach(
                    f"避障距离: {obs_distance}\n避障强度: {obs_strength}",
                    f"{point['name']} 数据",
                    allure.attachment_type.TEXT
                )
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("探货标定")
    @allure.title("探货传感器标定")
    def test_calibration_tof(self, main_client, influx_writer, robot_id):
        """测试 TOF 探货传感器标定"""
        with allure.step("获取小车状态"):
            state = main_client.get_state()
        
        with allure.step("读取 TOF 数据"):
            if state.tofinfo:
                tof_data = {
                    "tray_1": state.tofinfo.tray_1,
                    "tray_2": state.tofinfo.tray_2,
                    "tray_3": state.tofinfo.tray_3,
                    "tray_4": state.tofinfo.tray_4,
                }
                
                tof_text = "\n".join([f"{k}: {v}" for k, v in tof_data.items() if v is not None])
                logger.info(f"TOF 数据:\n{tof_text}")
                allure.attach(tof_text, "TOF 数据", allure.attachment_type.TEXT)
            else:
                logger.warning("TOF 信息不可用")
                pytest.skip("TOF 信息不可用")
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("一号面避障标定")
    def test_calibration_face_1_compensation(self, main_client, influx_writer, robot_id, config):
        """一号面避障标定：读取 scout1 和 son1，计算补偿值并更新 XML 配置文件"""
        
        with allure.step("步骤1: 切换到半自动模式"):
            response = main_client.set_mode_semi_auto()
            assert response.code == 0, f"切换到半自动模式失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=30)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤2: 半自动换向至母道"):
            response = main_client.semi_switch_to_mother()
            assert response.code == 0, f"换向至母道失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=30)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤3: 半自动母道移动至(6, 8, 1)"):
            response = main_client.semi_mother_move(x=6.0, y=8.0, z=1.0)
            assert response.code == 0, f"母道移动失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=60)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤4: 半自动换向至子道"):
            response = main_client.semi_switch_to_son()
            assert response.code == 0, f"换向至子道失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=30)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤5: 半自动子道移动至(6, 7, 1)"):
            response = main_client.semi_son_move(x=6.0, y=7.0, z=1.0)
            assert response.code == 0, f"子道移动失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=60)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤6: 获取小车状态，读取避障数据"):
            try:
                state = main_client.get_state()
            except Exception as e:
                error_msg = str(e)
                if "ConnectionRefusedError" in error_msg or "无法连接" in error_msg:
                    pytest.skip(f"无法连接到机器人API ({config.robot.base_url})，请检查机器人是否在线")
                else:
                    raise
            
            if not state.obsinfo:
                pytest.skip("避障信息不可用")
            
            # 读取 scout1 和 son1（单位：米）
            scout1_m = state.obsinfo.scout1
            son1_m = state.obsinfo.son1
            
            if scout1_m is None or son1_m is None:
                pytest.skip("scout1 或 son1 数据不可用")
            
            logger.info(f"读取到避障数据 - scout1: {scout1_m}m, son1: {son1_m}m")
            
            # 转换为毫米
            scout1_mm = scout1_m * 1000.0
            son1_mm = son1_m * 1000.0
        
        with allure.step("通过 SSH 连接机器人，读取配置文件中的当前补偿值"):
            # 从 base_url 中提取 IP 地址，或使用配置中的 SSH host
            base_url = config.robot.base_url
            parsed_url = urlparse(base_url)
            ssh_host = parsed_url.hostname or config.ssh.host
            
            logger.info(f"SSH 连接到: {ssh_host}")
            
            # 创建 SSH 客户端
            ssh_config = config.ssh
            # 如果配置中没有设置 host，使用从 base_url 提取的
            if not ssh_config.host or ssh_config.host == "10.12.12.61":
                # 临时修改 host，但最好在配置中正确设置
                from autotest.core.config import SSHConfig
                ssh_config = SSHConfig(
                    host=ssh_host,
                    port=config.ssh.port,
                    username=config.ssh.username,
                    password=config.ssh.password,
                    key_file=config.ssh.key_file
                )
            
            ssh_client = SSHClient(ssh_config)
            
            try:
                ssh_client.connect()
                
                xml_path = "/home/linaro/config/config.xml"
                
                # 检查文件是否存在
                if not ssh_client.file_exists(xml_path):
                    pytest.fail(f"配置文件不存在: {xml_path}")
                
                # 读取当前配置文件中的补偿值
                current_compensate_scout1_str = ssh_client.read_xml_tag(xml_path, "compensate_scount1")
                current_compensate_son1_str = ssh_client.read_xml_tag(xml_path, "compensate_son1")
                
                # 转换为整数（如果不存在或为空，默认为0）
                # 处理 None、空字符串、空白字符串的情况
                if not current_compensate_scout1_str or not current_compensate_scout1_str.strip():
                    current_compensate_scout1 = 0
                    logger.info(f"compensate_scount1 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_scout1 = int(current_compensate_scout1_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_scout1 = 0
                        logger.warning(f"无法解析当前 compensate_scount1 值: '{current_compensate_scout1_str}'，使用默认值 0")
                
                if not current_compensate_son1_str or not current_compensate_son1_str.strip():
                    current_compensate_son1 = 0
                    logger.info(f"compensate_son1 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_son1 = int(current_compensate_son1_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_son1 = 0
                        logger.warning(f"无法解析当前 compensate_son1 值: '{current_compensate_son1_str}'，使用默认值 0")
                
                logger.info(f"当前配置文件中的补偿值 - scout1: {current_compensate_scout1}mm, son1: {current_compensate_son1}mm")
                
                # 计算公式：新补偿值 = 期望值(2m) - (实际值 - 当前补偿) = 期望值 - 实际值 + 当前补偿
                # 解释：实际值已经应用了当前补偿，所以需要计算的是：期望值 - (实际值 - 当前补偿)
                EXPECTED_DISTANCE_MM = 2000.0
                
                # 计算新补偿值
                new_compensate_scout1 = int(round(EXPECTED_DISTANCE_MM - scout1_mm + current_compensate_scout1))
                new_compensate_son1 = int(round(EXPECTED_DISTANCE_MM - son1_mm + current_compensate_son1))

                # 补偿变更幅度校验：超出±60 判失败并记录
                def _assert_delta_within_limit(name: str, old: int, new: int, limit: int = 60):
                    delta = new - old
                    if abs(delta) > limit:
                        detail = f"{name} 补偿变更超限: 当前={old}mm, 新值={new}mm, 变更={delta}mm, 限制=±{limit}mm"
                        logger.error(detail)
                        allure.attach(detail, f"{name} 补偿超限", allure.attachment_type.TEXT)
                        pytest.fail(detail)

                _assert_delta_within_limit("scout1", current_compensate_scout1, new_compensate_scout1)
                _assert_delta_within_limit("son1", current_compensate_son1, new_compensate_son1)
                
                logger.info(f"计算新补偿值:")
                logger.info(f"  scout1: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={scout1_mm:.2f}mm + 当前补偿={current_compensate_scout1}mm = 新补偿={new_compensate_scout1}mm")
                logger.info(f"  son1: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={son1_mm:.2f}mm + 当前补偿={current_compensate_son1}mm = 新补偿={new_compensate_son1}mm")
                
                allure.attach(
                    f"scout1:\n"
                    f"  期望值: 2.0m (2000mm)\n"
                    f"  实际值: {scout1_m}m ({scout1_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_scout1}mm\n"
                    f"  新补偿: {new_compensate_scout1}mm\n"
                    f"  计算公式: 2000 - {scout1_mm:.2f} + ({current_compensate_scout1}) = {new_compensate_scout1}\n"
                    f"  等价于: 2000 - ({scout1_mm:.2f} - {current_compensate_scout1}) = {new_compensate_scout1}\n\n"
                    f"son1:\n"
                    f"  期望值: 2.0m (2000mm)\n"
                    f"  实际值: {son1_m}m ({son1_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_son1}mm\n"
                    f"  新补偿: {new_compensate_son1}mm\n"
                    f"  计算公式: 2000 - {son1_mm:.2f} + ({current_compensate_son1}) = {new_compensate_son1}\n"
                    f"  等价于: 2000 - ({son1_mm:.2f} - {current_compensate_son1}) = {new_compensate_son1}",
                    "避障标定数据",
                    allure.attachment_type.TEXT
                )
                
                # 更新 compensate_scount1（注意原拼写是 scount 不是 scout）
                logger.info(f"更新 compensate_scount1 = {new_compensate_scout1}")
                result1 = ssh_client.update_xml_tag(xml_path, "compensate_scount1", str(new_compensate_scout1))
                
                if not result1:
                    pytest.fail(f"更新 compensate_scount1 失败")
                
                # 更新 compensate_son1
                logger.info(f"更新 compensate_son1 = {new_compensate_son1}")
                result2 = ssh_client.update_xml_tag(xml_path, "compensate_son1", str(new_compensate_son1))
                
                if not result2:
                    pytest.fail(f"更新 compensate_son1 失败")
                
                logger.info("✅ XML 配置文件更新成功")
                
                allure.attach(
                    f"配置文件: {xml_path}\n"
                    f"compensate_scount1: {current_compensate_scout1}mm -> {new_compensate_scout1}mm\n"
                    f"compensate_son1: {current_compensate_son1}mm -> {new_compensate_son1}mm\n"
                    f"更新状态: 成功",
                    "XML 更新结果",
                    allure.attachment_type.TEXT
                )
                
            except Exception as e:
                logger.error(f"SSH 操作失败: {e}")
                pytest.fail(f"SSH 操作失败: {e}")
            finally:
                ssh_client.disconnect()
        wait_seconds(10)
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("二号面避障标定")
    def test_calibration_face_2_compensation(self, main_client, influx_writer, robot_id, config):
        """二号面避障标定：读取 mom2，计算补偿值并更新 XML 配置文件"""
        
        with allure.step("步骤1: 半自动子道移动至(6, 8, 1)"):
            response = main_client.semi_son_move(x=6.0, y=8.0, z=1.0)
            assert response.code == 0, f"子道移动失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=60)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤2: 半自动换向至母道"):
            response = main_client.semi_switch_to_mother()
            assert response.code == 0, f"换向至母道失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=30)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤3: 半自动母道移动至(7, 8, 1)"):
            response = main_client.semi_mother_move(x=7.0, y=8.0, z=1.0)
            assert response.code == 0, f"母道移动失败: {response.message}"
            # 发出指令后等待5s
            wait_seconds(5, "发出指令后等待5秒")
            # 开始刷新state检测driving状态，为false后
            main_client.wait_driving_stopped(timeout=60)
            # 再等待10s
            wait_seconds(10, "driving为false后等待10秒")
        
        with allure.step("步骤4: 获取小车状态，读取避障数据"):
            try:
                state = main_client.get_state()
            except Exception as e:
                error_msg = str(e)
                if "ConnectionRefusedError" in error_msg or "无法连接" in error_msg:
                    pytest.skip(f"无法连接到机器人API ({config.robot.base_url})，请检查机器人是否在线")
                else:
                    raise
            
            if not state.obsinfo:
                pytest.skip("避障信息不可用")
            
            # 读取 mom2（单位：米）
            mom2_m = state.obsinfo.mom2
            
            if mom2_m is None:
                pytest.skip("mom2 数据不可用")
            
            logger.info(f"读取到避障数据 - mom2: {mom2_m}m")
            
            # 转换为毫米
            mom2_mm = mom2_m * 1000.0
        
        with allure.step("通过 SSH 连接机器人，读取配置文件中的当前补偿值"):
            # 从 base_url 中提取 IP 地址，或使用配置中的 SSH host
            base_url = config.robot.base_url
            parsed_url = urlparse(base_url)
            ssh_host = parsed_url.hostname or config.ssh.host
            
            logger.info(f"SSH 连接到: {ssh_host}")
            
            # 创建 SSH 客户端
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
            
            try:
                ssh_client.connect()
                
                xml_path = "/home/linaro/config/config.xml"
                
                if not ssh_client.file_exists(xml_path):
                    pytest.fail(f"配置文件不存在: {xml_path}")
                
                # 读取当前配置文件中的补偿值
                current_compensate_mom2_str = ssh_client.read_xml_tag(xml_path, "compensate_mom2")
                
                # 转换为整数（如果不存在或为空，默认为0）
                if not current_compensate_mom2_str or not current_compensate_mom2_str.strip():
                    current_compensate_mom2 = 0
                    logger.info(f"compensate_mom2 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_mom2 = int(current_compensate_mom2_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_mom2 = 0
                        logger.warning(f"无法解析当前 compensate_mom2 值: '{current_compensate_mom2_str}'，使用默认值 0")
                
                logger.info(f"当前配置文件中的补偿值 - mom2: {current_compensate_mom2}mm")
                
                # 计算公式：新补偿值 = 期望值(1.5m) - (实际值 - 当前补偿) = 期望值 - 实际值 + 当前补偿
                EXPECTED_DISTANCE_MM = 1500.0
                
                # 计算新补偿值
                new_compensate_mom2 = int(round(EXPECTED_DISTANCE_MM - mom2_mm + current_compensate_mom2))

                # 补偿变更幅度校验
                delta_mom2 = new_compensate_mom2 - current_compensate_mom2
                if abs(delta_mom2) > 60:
                    detail = f"mom2 补偿变更超限: 当前={current_compensate_mom2}mm, 新值={new_compensate_mom2}mm, 变更={delta_mom2}mm, 限制=±60mm"
                    logger.error(detail)
                    allure.attach(detail, "mom2 补偿超限", allure.attachment_type.TEXT)
                    pytest.fail(detail)
                
                logger.info(f"计算新补偿值:")
                logger.info(f"  mom2: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={mom2_mm:.2f}mm + 当前补偿={current_compensate_mom2}mm = 新补偿={new_compensate_mom2}mm")
                
                allure.attach(
                    f"mom2:\n"
                    f"  期望值: 1.5m (1500mm)\n"
                    f"  实际值: {mom2_m}m ({mom2_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_mom2}mm\n"
                    f"  新补偿: {new_compensate_mom2}mm\n"
                    f"  计算公式: 1500 - {mom2_mm:.2f} + ({current_compensate_mom2}) = {new_compensate_mom2}",
                    "避障标定数据",
                    allure.attachment_type.TEXT
                )
                
                # 更新 compensate_mom2
                logger.info(f"更新 compensate_mom2 = {new_compensate_mom2}")
                result = ssh_client.update_xml_tag(xml_path, "compensate_mom2", str(new_compensate_mom2))
                
                if not result:
                    pytest.fail(f"更新 compensate_mom2 失败")
                
                logger.info("✅ XML 配置文件更新成功")
                
                allure.attach(
                    f"配置文件: {xml_path}\n"
                    f"compensate_mom2: {current_compensate_mom2}mm -> {new_compensate_mom2}mm\n"
                    f"更新状态: 成功",
                    "XML 更新结果",
                    allure.attachment_type.TEXT
                )
                
            except Exception as e:
                logger.error(f"SSH 操作失败: {e}")
                pytest.fail(f"SSH 操作失败: {e}")
            finally:
                ssh_client.disconnect()
        wait_seconds(10)
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("三号面避障标定")
    def test_calibration_face_3_compensation(self, main_client, influx_writer, robot_id, config):
        """三号面避障标定：读取 scout2 和 son2，计算补偿值并更新 XML 配置文件"""
        
        with allure.step("获取小车状态，读取避障数据"):
            try:
                state = main_client.get_state()
            except Exception as e:
                error_msg = str(e)
                if "ConnectionRefusedError" in error_msg or "无法连接" in error_msg:
                    pytest.skip(f"无法连接到机器人API ({config.robot.base_url})，请检查机器人是否在线")
                else:
                    raise
            
            if not state.obsinfo:
                pytest.skip("避障信息不可用")
            
            # 读取 scout2 和 son2（单位：米）
            scout2_m = state.obsinfo.scout2
            son2_m = state.obsinfo.son2
            
            if scout2_m is None or son2_m is None:
                pytest.skip("scout2 或 son2 数据不可用")
            
            logger.info(f"读取到避障数据 - scout2: {scout2_m}m, son2: {son2_m}m")
            
            # 转换为毫米
            scout2_mm = scout2_m * 1000.0
            son2_mm = son2_m * 1000.0
        
        with allure.step("通过 SSH 连接机器人，读取配置文件中的当前补偿值"):
            # 从 base_url 中提取 IP 地址，或使用配置中的 SSH host
            base_url = config.robot.base_url
            parsed_url = urlparse(base_url)
            ssh_host = parsed_url.hostname or config.ssh.host
            
            logger.info(f"SSH 连接到: {ssh_host}")
            
            # 创建 SSH 客户端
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
            
            try:
                ssh_client.connect()
                
                xml_path = "/home/linaro/config/config.xml"
                
                if not ssh_client.file_exists(xml_path):
                    pytest.fail(f"配置文件不存在: {xml_path}")
                
                # 读取当前配置文件中的补偿值
                current_compensate_scout2_str = ssh_client.read_xml_tag(xml_path, "compensate_scount2")
                current_compensate_son2_str = ssh_client.read_xml_tag(xml_path, "compensate_son2")
                
                # 转换为整数（如果不存在或为空，默认为0）
                if not current_compensate_scout2_str or not current_compensate_scout2_str.strip():
                    current_compensate_scout2 = 0
                    logger.info(f"compensate_scount2 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_scout2 = int(current_compensate_scout2_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_scout2 = 0
                        logger.warning(f"无法解析当前 compensate_scount2 值: '{current_compensate_scout2_str}'，使用默认值 0")
                
                if not current_compensate_son2_str or not current_compensate_son2_str.strip():
                    current_compensate_son2 = 0
                    logger.info(f"compensate_son2 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_son2 = int(current_compensate_son2_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_son2 = 0
                        logger.warning(f"无法解析当前 compensate_son2 值: '{current_compensate_son2_str}'，使用默认值 0")
                
                logger.info(f"当前配置文件中的补偿值 - scout2: {current_compensate_scout2}mm, son2: {current_compensate_son2}mm")
                
                # 计算公式：新补偿值 = 期望值(2m) - (实际值 - 当前补偿) = 期望值 - 实际值 + 当前补偿
                EXPECTED_DISTANCE_MM = 2000.0
                
                # 计算新补偿值
                new_compensate_scout2 = int(round(EXPECTED_DISTANCE_MM - scout2_mm + current_compensate_scout2))
                new_compensate_son2 = int(round(EXPECTED_DISTANCE_MM - son2_mm + current_compensate_son2))

                # 补偿变更幅度校验
                def _assert_delta_within_limit(name: str, old: int, new: int, limit: int = 60):
                    delta = new - old
                    if abs(delta) > limit:
                        detail = f"{name} 补偿变更超限: 当前={old}mm, 新值={new}mm, 变更={delta}mm, 限制=±{limit}mm"
                        logger.error(detail)
                        allure.attach(detail, f"{name} 补偿超限", allure.attachment_type.TEXT)
                        pytest.fail(detail)

                _assert_delta_within_limit("scout2", current_compensate_scout2, new_compensate_scout2)
                _assert_delta_within_limit("son2", current_compensate_son2, new_compensate_son2)
                
                logger.info(f"计算新补偿值:")
                logger.info(f"  scout2: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={scout2_mm:.2f}mm + 当前补偿={current_compensate_scout2}mm = 新补偿={new_compensate_scout2}mm")
                logger.info(f"  son2: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={son2_mm:.2f}mm + 当前补偿={current_compensate_son2}mm = 新补偿={new_compensate_son2}mm")
                
                allure.attach(
                    f"scout2:\n"
                    f"  期望值: 2.0m (2000mm)\n"
                    f"  实际值: {scout2_m}m ({scout2_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_scout2}mm\n"
                    f"  新补偿: {new_compensate_scout2}mm\n"
                    f"  计算公式: 2000 - {scout2_mm:.2f} + ({current_compensate_scout2}) = {new_compensate_scout2}\n\n"
                    f"son2:\n"
                    f"  期望值: 2.0m (2000mm)\n"
                    f"  实际值: {son2_m}m ({son2_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_son2}mm\n"
                    f"  新补偿: {new_compensate_son2}mm\n"
                    f"  计算公式: 2000 - {son2_mm:.2f} + ({current_compensate_son2}) = {new_compensate_son2}",
                    "避障标定数据",
                    allure.attachment_type.TEXT
                )
                
                # 更新 compensate_scount2（注意原拼写是 scount 不是 scout）
                logger.info(f"更新 compensate_scount2 = {new_compensate_scout2}")
                result1 = ssh_client.update_xml_tag(xml_path, "compensate_scount2", str(new_compensate_scout2))
                
                if not result1:
                    pytest.fail(f"更新 compensate_scount2 失败")
                
                # 更新 compensate_son2
                logger.info(f"更新 compensate_son2 = {new_compensate_son2}")
                result2 = ssh_client.update_xml_tag(xml_path, "compensate_son2", str(new_compensate_son2))
                
                if not result2:
                    pytest.fail(f"更新 compensate_son2 失败")
                
                logger.info("✅ XML 配置文件更新成功")
                
                allure.attach(
                    f"配置文件: {xml_path}\n"
                    f"compensate_scount2: {current_compensate_scout2}mm -> {new_compensate_scout2}mm\n"
                    f"compensate_son2: {current_compensate_son2}mm -> {new_compensate_son2}mm\n"
                    f"更新状态: 成功",
                    "XML 更新结果",
                    allure.attachment_type.TEXT
                )
                
            except Exception as e:
                logger.error(f"SSH 操作失败: {e}")
                pytest.fail(f"SSH 操作失败: {e}")
            finally:
                ssh_client.disconnect()
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)
    
    @allure.feature("标定")
    @allure.story("避障标定")
    @allure.title("四号面避障标定")
    def test_calibration_face_4_compensation(self, main_client, influx_writer, robot_id, config):
        """四号面避障标定：读取 mom1，计算补偿值并更新 XML 配置文件"""
        
        with allure.step("获取小车状态，读取避障数据"):
            try:
                state = main_client.get_state()
            except Exception as e:
                error_msg = str(e)
                if "ConnectionRefusedError" in error_msg or "无法连接" in error_msg:
                    pytest.skip(f"无法连接到机器人API ({config.robot.base_url})，请检查机器人是否在线")
                else:
                    raise
            
            if not state.obsinfo:
                pytest.skip("避障信息不可用")
            
            # 读取 mom1（单位：米）
            mom1_m = state.obsinfo.mom1
            
            if mom1_m is None:
                pytest.skip("mom1 数据不可用")
            
            logger.info(f"读取到避障数据 - mom1: {mom1_m}m")
            
            # 转换为毫米
            mom1_mm = mom1_m * 1000.0
        
        with allure.step("通过 SSH 连接机器人，读取配置文件中的当前补偿值"):
            # 从 base_url 中提取 IP 地址，或使用配置中的 SSH host
            base_url = config.robot.base_url
            parsed_url = urlparse(base_url)
            ssh_host = parsed_url.hostname or config.ssh.host
            
            logger.info(f"SSH 连接到: {ssh_host}")
            
            # 创建 SSH 客户端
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
            
            try:
                ssh_client.connect()
                
                xml_path = "/home/linaro/config/config.xml"
                
                if not ssh_client.file_exists(xml_path):
                    pytest.fail(f"配置文件不存在: {xml_path}")
                
                # 读取当前配置文件中的补偿值
                current_compensate_mom1_str = ssh_client.read_xml_tag(xml_path, "compensate_mom1")
                
                # 转换为整数（如果不存在或为空，默认为0）
                if not current_compensate_mom1_str or not current_compensate_mom1_str.strip():
                    current_compensate_mom1 = 0
                    logger.info(f"compensate_mom1 参数为空或不存在，使用默认值 0")
                else:
                    try:
                        current_compensate_mom1 = int(current_compensate_mom1_str.strip())
                    except (ValueError, TypeError):
                        current_compensate_mom1 = 0
                        logger.warning(f"无法解析当前 compensate_mom1 值: '{current_compensate_mom1_str}'，使用默认值 0")
                
                logger.info(f"当前配置文件中的补偿值 - mom1: {current_compensate_mom1}mm")
                
                # 计算公式：新补偿值 = 期望值(1.5m) - (实际值 - 当前补偿) = 期望值 - 实际值 + 当前补偿
                EXPECTED_DISTANCE_MM = 1500.0
                
                # 计算新补偿值
                new_compensate_mom1 = int(round(EXPECTED_DISTANCE_MM - mom1_mm + current_compensate_mom1))
                
                logger.info(f"计算新补偿值:")
                logger.info(f"  mom1: 期望值={EXPECTED_DISTANCE_MM}mm - 实际值={mom1_mm:.2f}mm + 当前补偿={current_compensate_mom1}mm = 新补偿={new_compensate_mom1}mm")
                
                allure.attach(
                    f"mom1:\n"
                    f"  期望值: 1.5m (1500mm)\n"
                    f"  实际值: {mom1_m}m ({mom1_mm:.2f}mm)\n"
                    f"  当前补偿: {current_compensate_mom1}mm\n"
                    f"  新补偿: {new_compensate_mom1}mm\n"
                    f"  计算公式: 1500 - {mom1_mm:.2f} + ({current_compensate_mom1}) = {new_compensate_mom1}",
                    "避障标定数据",
                    allure.attachment_type.TEXT
                )
                
                # 更新 compensate_mom1
                logger.info(f"更新 compensate_mom1 = {new_compensate_mom1}")
                result = ssh_client.update_xml_tag(xml_path, "compensate_mom1", str(new_compensate_mom1))
                
                if not result:
                    pytest.fail(f"更新 compensate_mom1 失败")
                
                logger.info("✅ XML 配置文件更新成功")
                
                allure.attach(
                    f"配置文件: {xml_path}\n"
                    f"compensate_mom1: {current_compensate_mom1}mm -> {new_compensate_mom1}mm\n"
                    f"更新状态: 成功",
                    "XML 更新结果",
                    allure.attachment_type.TEXT
                )
                
            except Exception as e:
                logger.error(f"SSH 操作失败: {e}")
                pytest.fail(f"SSH 操作失败: {e}")
            finally:
                ssh_client.disconnect()
        
        with allure.step("写入状态到 InfluxDB"):
            influx_writer.write_state(robot_id, state)

