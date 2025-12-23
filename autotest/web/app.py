"""
Web 可视化控制台（FastAPI + 后台任务）
"""
import asyncio
import subprocess
import time
import os
import shutil
import re
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import threading
import json
import yaml
import uuid

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from loguru import logger
import requests

from autotest.core.config import get_config, reload_config
from autotest.core.mysql import MySQLClient
from autotest.core.notifier import DingTalkNotifier

app = FastAPI(
    title="RGV 自动化测试 Web 控制台",
    description="可视化配置、启动测试并查看实时状态",
    version="1.0.0"
)

# 挂载 reports 目录为静态文件服务（使用绝对路径）
project_root = Path(__file__).parent.parent.parent
reports_dir = project_root / "reports"
# 确保使用绝对路径的字符串形式
reports_dir_str = str(reports_dir.resolve())
app.mount("/reports", StaticFiles(directory=reports_dir_str), name="reports")
logger.info(f"Mounted reports directory: {reports_dir.resolve()}")

# 车辆配置存储
vehicle_store_path = project_root / "configs" / "vehicles.json"
vehicle_lock = threading.Lock()

# 全局变量：测试运行状态
test_runs: Dict[int, Dict[str, Any]] = {}
current_run_id = 0
current_process = None


class TestConfig(BaseModel):
    """测试配置"""
    base_url: Optional[str] = None
    robot_id: Optional[str] = None
    selected_tests: List[str] = []  # 选择的测试用例
    use_test_plan: bool = False  # 是否使用测试计划（test_plan.yaml）
    test_plan_path: Optional[str] = None  # 测试计划文件路径（可选，默认使用configs/test_plan.yaml）
    enable_allure: bool = True
    enable_influxdb: bool = True
    enable_mysql: bool = True
    enable_dingtalk: bool = False
    rerun_failed: bool = False  # 是否仅重跑上次失败用例（pytest --lf）
    vehicle_id: Optional[str] = None  # 关联的车辆ID
    host: Optional[str] = None
    ssh_username: Optional[str] = None
    ssh_password: Optional[str] = None


class TestRunStatus(BaseModel):
    """测试运行状态"""
    run_id: int
    status: str  # running, completed, failed, stopped
    start_time: str
    end_time: Optional[str] = None
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    current_test: Optional[str] = None
    progress: float = 0.0
    logs: List[str] = []


# OTA 类型映射（参考用户提供的传感器编号）
OTATYPE_MAP: Dict[int, str] = {
    20000: "避障传感器站1",
    20001: "避障传感器站2",
    20002: "托盘传感器站1",
    20003: "避障传感器站2",
    20004: "霍尔传感器",
    20005: "灯板传感器",
    20006: "北极星站1",
    20007: "北极星站2",
}


def _load_vehicle_store() -> Dict[str, Any]:
    """加载车辆存储文件，若不存在则使用当前配置初始化"""
    with vehicle_lock:
        if not vehicle_store_path.exists():
            current_cfg = get_config()
            default_vehicle = {
                "vehicle_id": f"{current_cfg.robot.robot_id}@{current_cfg.ssh.host}",
                "host": current_cfg.ssh.host,
                "robot_id": current_cfg.robot.robot_id,
                "ssh_username": current_cfg.ssh.username,
                "ssh_password": current_cfg.ssh.password,
                "base_url": current_cfg.robot.base_url,
            }
            vehicle_store_path.parent.mkdir(parents=True, exist_ok=True)
            with open(vehicle_store_path, "w", encoding="utf-8") as f:
                json.dump({"vehicles": [default_vehicle], "active_vehicle_id": default_vehicle["vehicle_id"]}, f, ensure_ascii=False, indent=2)

        with open(vehicle_store_path, "r", encoding="utf-8") as f:
            data = json.load(f) or {}
            if "vehicles" not in data:
                data["vehicles"] = []
            return data


def _save_vehicle_store(data: Dict[str, Any]):
    with vehicle_lock:
        vehicle_store_path.parent.mkdir(parents=True, exist_ok=True)
        with open(vehicle_store_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def _apply_vehicle_to_config(vehicle: VehicleConfig):
    """将车辆配置写入全局config.yaml，保持与现有流程兼容"""
    config_file = project_root / "configs" / "config.yaml"
    if not config_file.exists():
        raise HTTPException(status_code=404, detail="配置文件不存在")

    with open(config_file, "r", encoding="utf-8") as f:
        config_dict = yaml.safe_load(f) or {}

    if "robot" not in config_dict:
        config_dict["robot"] = {}
    if "ssh" not in config_dict:
        config_dict["ssh"] = {}

    base_url = vehicle.base_url or f"http://{vehicle.host}:9999"
    config_dict["robot"]["base_url"] = base_url
    config_dict["robot"]["robot_id"] = vehicle.robot_id
    config_dict["ssh"]["host"] = vehicle.host
    if vehicle.ssh_username is not None:
        config_dict["ssh"]["username"] = vehicle.ssh_username
    if vehicle.ssh_password is not None:
        config_dict["ssh"]["password"] = vehicle.ssh_password

    with open(config_file, "w", encoding="utf-8") as f:
        yaml.dump(config_dict, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    reload_config(str(config_file))


class OTAStartRequest(BaseModel):
    """OTA 启动请求"""
    otatype: int
    otapath: Optional[str] = None


class VehicleConfig(BaseModel):
    """单车配置"""
    vehicle_id: Optional[str] = None
    host: str
    robot_id: str
    ssh_username: Optional[str] = None
    ssh_password: Optional[str] = None
    base_url: Optional[str] = None


class VehicleSelectRequest(BaseModel):
    vehicle_id: str


def _get_robot_endpoint(path: str) -> str:
    """根据配置拼接机器人后端完整URL"""
    cfg = get_config()
    base_url = cfg.robot.base_url
    robot_id = cfg.robot.robot_id
    if not base_url or not robot_id:
        raise HTTPException(status_code=400, detail="配置缺失：请先在控制台设置 Host 与 车号")
    return f"{base_url}/api/v1/robots/{robot_id}{path}"


@app.post("/api/ota/start")
def start_ota(req: OTAStartRequest):
    """触发机器人OTA升级（代理到机器人 /api/v1/robots/{id}/ota）"""
    try:
        # 记录类型信息（若为已知类型则记录名称）
        sensor_desc = OTATYPE_MAP.get(req.otatype, "未知类型")
        logger.info(f"OTA start requested: otatype={req.otatype} ({sensor_desc}), otapath={req.otapath}")

        url = _get_robot_endpoint("/ota")
        headers = {"Content-Type": "application/json"}
        payload: Dict[str, Any] = {"otatype": req.otatype}
        if req.otapath:
            payload["otapath"] = req.otapath

        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        # 透传返回
        try:
            data = resp.json()
        except Exception:
            data = {"text": resp.text}

        if not resp.ok:
            logger.error(f"OTA start failed [{resp.status_code}]: {data}")
            raise HTTPException(status_code=resp.status_code, detail=data)

        return {"success": True, "message": "OTA 指令已下发", "data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OTA start exception: {e}")
        raise HTTPException(status_code=500, detail=f"OTA 启动失败: {str(e)}")


@app.get("/api/ota/status")
def get_ota_status(otatype: int):
    """查询机器人OTA进度（代理到机器人 /api/v1/robots/{id}/otares）
    
    注意：原生接口使用 GET 且携带 JSON Body；此处按原始行为转发。
    """
    try:
        sensor_desc = OTATYPE_MAP.get(otatype, "未知类型")
        logger.info(f"OTA status requested: otatype={otatype} ({sensor_desc})")

        url = _get_robot_endpoint("/otares")
        headers = {"Content-Type": "application/json"}
        # 模拟 curl -X GET -d '{}' 行为：将 JSON 写入请求体
        body = json.dumps({"otatype": otatype})

        resp = requests.request("GET", url, headers=headers, data=body, timeout=10)
        try:
            data = resp.json()
        except Exception:
            data = {"text": resp.text}

        if not resp.ok:
            logger.error(f"OTA status failed [{resp.status_code}]: {data}")
            raise HTTPException(status_code=resp.status_code, detail=data)

        return {"success": True, "data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OTA status exception: {e}")
        raise HTTPException(status_code=500, detail=f"获取OTA进度失败: {str(e)}")


def run_test_task(run_id: int, config: TestConfig):
    """后台运行测试任务"""
    global test_runs, current_process
    
    try:
        # 更新状态为运行中
        test_runs[run_id]["status"] = "running"
        test_runs[run_id]["start_time"] = datetime.now().isoformat()
        
        # 获取项目根目录（统一使用绝对路径）
        project_root = Path(__file__).parent.parent.parent
        logger.info(f"Project root: {project_root.absolute()}")
        
        # 构建 pytest 命令
        cmd = ["pytest", "-v", "--tb=short"]
        
        # 设置环境变量确保 UTF-8 编码（提前定义，供所有分支使用）
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        # 若前端传入 base_url/robot_id，写入环境变量以隔离多车测试
        if config.base_url:
            env['ROBOT_BASE_URL'] = config.base_url
        if config.robot_id:
            env['ROBOT_ROBOT_ID'] = config.robot_id
        
        # Allure 报告
        logger.info(f"Allure reporting enabled: {config.enable_allure}")
        test_runs[run_id]["logs"].append(f"Allure 报告: {'启用' if config.enable_allure else '禁用'}")
        
        if config.enable_allure:
            # 为当前 run 使用独立的 allure-results 目录，避免并发冲突
            allure_results_dir = project_root / "reports" / f"allure-results-run-{run_id}"
            if allure_results_dir.exists():
                shutil.rmtree(allure_results_dir)
                logger.info(f"Cleared existing allure-results directory for run {run_id}")
            allure_results_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Allure results directory: {allure_results_dir.absolute()}")
            
            # 使用绝对路径传递给 pytest
            cmd.extend(["--alluredir", str(allure_results_dir)])
            test_runs[run_id]["allure_results_dir"] = str(allure_results_dir)
            test_runs[run_id]["logs"].append(f"已配置 Allure 报告目录: {allure_results_dir.absolute()}")
        else:
            logger.info("Allure reporting is disabled, skipping report generation")
            test_runs[run_id]["logs"].append("Allure 报告已禁用，跳过报告生成")
        
        # 选择测试用例
        if config.use_test_plan:
            # 使用测试计划
            plan_file = config.test_plan_path
            if not plan_file:
                plan_file = project_root / "configs" / "test_plan.yaml"
            else:
                plan_file = Path(plan_file)
            
            if not plan_file.exists():
                raise FileNotFoundError(f"测试计划文件不存在: {plan_file}")
            
            logger.info(f"Loading test plan from: {plan_file}")
            test_runs[run_id]["logs"].append(f"📋 加载测试计划: {plan_file}")
            
            # 读取测试计划
            with open(plan_file, "r", encoding="utf-8") as f:
                plan_data = yaml.safe_load(f) or {}
            
            plan_tests = plan_data.get("tests", [])
            if not plan_tests:
                raise ValueError("测试计划中没有定义测试用例")
            
            logger.info(f"测试计划包含 {len(plan_tests)} 个测试用例")
            test_runs[run_id]["logs"].append(f"📋 测试计划包含 {len(plan_tests)} 个测试用例")
            
            # 将测试计划中的测试转换为 pytest 参数
            test_files = []
            # 存储测试配置到临时JSON文件，供测试函数读取
            current_allure_dir = Path(test_runs[run_id].get("allure_results_dir", project_root / "reports" / "allure-results"))
            test_plan_config_file = current_allure_dir / "test_plan_config.json"
            test_plan_config = {}
            # 记录每个test_id的执行顺序和配置（用于处理同一test_id多次出现的情况）
            test_execution_configs = []  # [{test_id: str, config: dict, execution_index: int}, ...]
            
            for idx, test_item in enumerate(plan_tests):
                # 支持两种格式：字符串或字典
                if isinstance(test_item, str):
                    test_id = test_item
                    test_config = None
                elif isinstance(test_item, dict):
                    test_id = test_item.get("test", "")
                    test_config = test_item.get("config", None)
                else:
                    logger.warning(f"测试计划中的测试用例格式不正确: {test_item}")
                    continue
                
                # 记录执行配置（用于处理同一test_id多次出现的情况）
                execution_index = len([x for x in test_execution_configs if x["test_id"] == test_id])
                test_execution_configs.append({
                    "test_id": test_id,
                    "config": test_config,
                    "execution_index": execution_index,
                    "global_index": idx
                })
                
                # 如果有配置，存储到配置字典中
                # 对于同一个test_id多次出现的情况，使用带索引的key（如wcs_move_0, wcs_move_1）
                # 同时保存最后一次的配置到test_id（用于向后兼容）
                if test_config:
                    config_key = f"{test_id}_{execution_index}" if execution_index > 0 else test_id
                    test_plan_config[config_key] = test_config
                    # 总是用最新的配置覆盖test_id（最后一次执行时使用）
                    test_plan_config[test_id] = test_config
                
                # 映射测试ID到pytest测试路径
                if test_id == "emergency_stop":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_emergency_stop")
                elif test_id == "reset":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_reset")
                elif test_id == "versions":
                    test_files.append("tests/test_versions.py")
                elif test_id == "calibration_face_1":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_1_compensation")
                elif test_id == "calibration_face_2":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_2_compensation")
                elif test_id == "calibration_face_3":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_3_compensation")
                elif test_id == "calibration_face_4":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_4_compensation")
                elif test_id == "tag_forward_search":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_tag_forward_search")
                elif test_id == "tag_backward_search":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_tag_backward_search")
                elif test_id == "wcs_move":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_move")
                elif test_id == "wcs_pick":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_pick")
                elif test_id == "wcs_unpick":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_unpick")
                elif test_id == "wifi_signal":
                    test_files.append("tests/test_wifi.py::TestWiFi::test_wifi_signal")
                # 生产自动化测试用例
                # elif test_id == "production_ota_upgrade":
                #     test_files.append("tests/test_production_auto.py::TestProductionAuto::test_ota_upgrade")
                elif test_id == "production_software_versions":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_software_versions")
                elif test_id == "production_son_track_movement":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_son_track_movement")
                elif test_id == "production_direction_switch":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_direction_switch")
                elif test_id == "production_horsetoe_photoelectric":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_horsetoe_photoelectric")
                elif test_id == "production_mother_track_movement":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_mother_track_movement")
                elif test_id == "production_lift_up_down":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_lift_up_down")
                elif test_id == "production_robox_emergency_stop":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_robox_emergency_stop")
                elif test_id == "production_imu":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_imu")
                elif test_id == "production_auto_charging":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_auto_charging")
                elif test_id == "production_obstacle_sensor_calibration":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_obstacle_sensor_calibration")
                elif test_id == "production_walking_obstacle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_walking_obstacle")
                elif test_id == "production_probe_obstacle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_probe_obstacle")
                elif test_id == "production_load_cycle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_load_cycle")
                else:
                    logger.warning(f"测试计划中的测试用例 '{test_id}' 未找到映射，跳过")
                    test_runs[run_id]["logs"].append(f"⚠️ 测试用例 '{test_id}' 未找到映射，跳过")
            
            # 保存测试计划配置到JSON文件，供测试函数读取
            # 同时保存执行顺序信息，用于确定每次执行应该使用的配置
            if test_plan_config:
                test_plan_config_file.parent.mkdir(parents=True, exist_ok=True)
                config_data = {
                    "configs": test_plan_config,
                    "execution_order": test_execution_configs
                }
                with open(test_plan_config_file, "w", encoding="utf-8") as f:
                    json.dump(config_data, f, ensure_ascii=False, indent=2)
                logger.info(f"测试计划配置已保存到: {test_plan_config_file}")
                test_runs[run_id]["logs"].append(f"📋 测试计划配置已保存: {len(test_plan_config)} 个测试配置，{len(test_execution_configs)} 个执行项")
            
            # 设置环境变量，让测试函数知道使用测试计划配置
            env["USE_TEST_PLAN"] = "1"
            env["TEST_PLAN_CONFIG_FILE"] = str(test_plan_config_file)
            
            if test_files:
                cmd.extend(test_files)
                if config.rerun_failed:
                    cmd.append("--lf")
            else:
                raise ValueError("测试计划中没有有效的测试用例")
                
        elif config.selected_tests and len(config.selected_tests) > 0:
            # 将选择的测试转换为 pytest 参数
            test_files = []
            for test in config.selected_tests:
                if test == "emergency_stop":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_emergency_stop")
                elif test == "reset":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_reset")
                elif test == "versions":
                    test_files.append("tests/test_versions.py")
                elif test == "calibration_face_1":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_1_compensation")
                elif test == "calibration_face_2":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_2_compensation")
                elif test == "calibration_face_3":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_3_compensation")
                elif test == "calibration_face_4":
                    test_files.append("tests/test_calibration.py::TestCalibration::test_calibration_face_4_compensation")
                elif test == "tag_forward_search":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_tag_forward_search")
                elif test == "tag_backward_search":
                    test_files.append("tests/test_motion_semiauto.py::TestSemiAutoMotion::test_tag_backward_search")
                elif test == "wcs_move_0608r" or test == "wcs_move":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_move")
                elif test == "wcs_pick_0608r" or test == "wcs_pick":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_pick")
                elif test == "wcs_unpick_0608r" or test == "wcs_unpick":
                    test_files.append("tests/test_wcs_flow.py::TestWcsFlow::test_wcs_unpick")
                elif test == "wifi_signal":
                    test_files.append("tests/test_wifi.py::TestWiFi::test_wifi_signal")
                # 生产自动化测试用例
                # elif test == "production_ota_upgrade":
                #     test_files.append("tests/test_production_auto.py::TestProductionAuto::test_ota_upgrade")
                elif test == "production_software_versions":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_software_versions")
                elif test == "production_son_track_movement":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_son_track_movement")
                elif test == "production_direction_switch":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_direction_switch")
                elif test == "production_horsetoe_photoelectric":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_horsetoe_photoelectric")
                elif test == "production_mother_track_movement":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_mother_track_movement")
                elif test == "production_lift_up_down":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_lift_up_down")
                elif test == "production_robox_emergency_stop":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_robox_emergency_stop")
                elif test == "production_imu":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_imu")
                elif test == "production_auto_charging":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_auto_charging")
                elif test == "production_obstacle_sensor_calibration":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_obstacle_sensor_calibration")
                elif test == "production_walking_obstacle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_walking_obstacle")
                elif test == "production_probe_obstacle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_probe_obstacle")
                elif test == "production_load_cycle":
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_load_cycle")
                elif test == "production_full_workflow":
                    # 完整测试流程：按顺序执行所有测试
                    test_files.append("tests/test_production_auto.py::TestProductionAuto::test_full_production_workflow")
                # 可以添加更多测试映射
            
            if test_files:
                cmd.extend(test_files)
                if config.rerun_failed:
                    cmd.append("--lf")
            else:
                # 如果没有匹配的测试，运行所有测试
                cmd.append("tests/test_motion_semiauto.py")
        else:
            # 默认运行运动控制测试
            cmd.append("tests/test_motion_semiauto.py")
        
        logger.info(f"Running command: {' '.join(cmd)}")
        test_runs[run_id]["logs"].append(f"执行命令: {' '.join(cmd)}")
        
        logger.info(f"Test command working directory: {project_root.absolute()}")
        
        # 运行测试
        current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            encoding='utf-8',  # 明确指定 UTF-8 编码
            errors='replace',  # 遇到无法解码的字符时替换为 �
            env=env,
            cwd=str(project_root)  # 设置工作目录为项目根目录
        )
        
        # 实时读取输出
        for line in iter(current_process.stdout.readline, ''):
            if line:
                try:
                    line = line.strip()
                    test_runs[run_id]["logs"].append(line)
                    logger.info(f"[Test Output] {line}")
                    
                    # 解析测试进度
                    if "PASSED" in line:
                        test_runs[run_id]["passed_tests"] += 1
                    elif "FAILED" in line:
                        test_runs[run_id]["failed_tests"] += 1
                    
                    # 更新当前测试
                    if "::" in line and ("PASSED" in line or "FAILED" in line):
                        test_name = line.split("::")[1].split()[0]
                        test_runs[run_id]["current_test"] = test_name
                except Exception as e:
                    # 跳过无法处理的行
                    logger.debug(f"Failed to process line: {e}")
                    continue
        
        current_process.wait()
        exit_code = current_process.returncode
        
        # 等待文件系统同步（重要！）
        time.sleep(1)
        
        # 更新最终状态
        test_runs[run_id]["end_time"] = datetime.now().isoformat()
        test_runs[run_id]["status"] = "completed" if exit_code == 0 else "failed"
        test_runs[run_id]["total_tests"] = (
            test_runs[run_id]["passed_tests"] + test_runs[run_id]["failed_tests"]
        )
        
        if test_runs[run_id]["total_tests"] > 0:
            test_runs[run_id]["progress"] = 100.0
        
        logger.info(f"Test run {run_id} completed with exit code {exit_code}")
        
        # 生成 Allure 报告（无论成功失败都生成）
        if config.enable_allure:
            try:
                # 检查 allure-results 是否有数据（使用当前 run 的目录）
                allure_results_dir = Path(test_runs.get(run_id, {}).get("allure_results_dir", project_root / "reports" / "allure-results"))
                logger.info(f"Checking for allure results in: {allure_results_dir.absolute()}")
                
                # 等待最多 5 秒确保文件写入完成
                max_wait = 5
                result_files = []
                for i in range(max_wait):
                    result_files = list(allure_results_dir.glob("*-result.json"))
                    all_files = list(allure_results_dir.glob("*"))
                    logger.info(f"Checking allure-results: {len(all_files)} total files, {len(result_files)} result files")
                    if len(result_files) > 0:
                        break
                    logger.info(f"Waiting for allure result files... ({i+1}/{max_wait})")
                    time.sleep(1)
                logger.info(f"Final check: Found {len(result_files)} test result files in {allure_results_dir.absolute()}")
                
                if len(result_files) == 0:
                    test_runs[run_id]["logs"].append("⚠️ 没有找到测试结果文件，跳过报告生成")
                    logger.warning("No test result files found in allure-results")
                else:
                    # 生成报告名称：{robot_id}_{year}_{month}_{day}_{hour}_{minute}
                    # 优先使用配置文件中的robot_id，如果没有则使用TestConfig中的，最后使用默认值
                    try:
                        actual_config = get_config()
                        robot_id = actual_config.robot.robot_id or config.robot_id or "UNKNOWN"
                    except Exception:
                        robot_id = config.robot_id or "UNKNOWN"
                    
                    if not robot_id or robot_id.strip() == "":
                        robot_id = "UNKNOWN"
                    
                    # 格式化时间：2025_10_31_09_56
                    now = datetime.now()
                    timestamp = now.strftime("%Y_%m_%d_%H_%M")
                    
                    # 报告目录名称：0017_2025_10_31_09_56
                    report_name = f"{robot_id}_{timestamp}"
                    report_dir = project_root / "reports" / report_name
                    
                    # 检查 Allure 命令
                    allure_cmd = "allure"
                    if os.name == 'nt':
                        allure_path = r"D:\allure-2.35.1\bin\allure.bat"
                        if os.path.exists(allure_path):
                            allure_cmd = allure_path
                    
                    # 在生成报告前，将allure-results中的broken状态改为failed
                    try:
                        result_files = list(allure_results_dir.glob("*-result.json"))
                        for result_file in result_files:
                            try:
                                with open(result_file, 'r', encoding='utf-8') as f:
                                    result_data = json.load(f)
                                
                                # 如果status是broken，改为failed
                                if result_data.get("status") == "broken":
                                    result_data["status"] = "failed"
                                    # 同时更新statusDetails中的信息
                                    if "statusDetails" in result_data:
                                        result_data["statusDetails"]["known"] = False
                                        result_data["statusDetails"]["muted"] = False
                                        result_data["statusDetails"]["flaky"] = False
                                
                                # 保存修改后的结果
                                with open(result_file, 'w', encoding='utf-8') as f:
                                    json.dump(result_data, f, ensure_ascii=False, indent=2)
                                    
                            except Exception as e:
                                logger.debug(f"Failed to modify result file {result_file}: {e}")
                        
                        logger.info(f"Converted broken status to failed in {len(result_files)} result files")
                    except Exception as e:
                        logger.warning(f"Failed to modify allure results: {e}")
                    
                    logger.info(f"Generating allure report from {allure_results_dir} to {report_dir}")
                    
                    result = subprocess.run(
                        [allure_cmd, "generate", str(allure_results_dir), "-o", str(report_dir), "--clean"],
                    capture_output=True,
                        text=True,
                    timeout=30
                )

                    if result.returncode == 0:
                        # 使用相对于 reports 的路径
                        report_dir_name = report_dir.name
                        relative_report_dir = f"reports/{report_dir_name}"

                        # 存储本次的原始 allure 结果，便于后续重跑失败用例时合并
                        stored_results_dir = report_dir / "allure-results"
                        if stored_results_dir.exists():
                            shutil.rmtree(stored_results_dir)
                        shutil.copytree(allure_results_dir, stored_results_dir)
                        
                        # 注意：broken状态已在生成报告前修改为failed（见上面的代码）
                        # 所以生成的suites.json应该已经是failed状态，不需要再修改
                        
                        test_runs[run_id]["logs"].append(f"✅ Allure 报告生成成功 (包含 {len(result_files)} 个测试)")
                        test_runs[run_id]["report_dir"] = relative_report_dir
                        test_runs[run_id]["report_dir_name"] = report_dir_name  # 保存报告目录名称用于精确匹配
                        
                        # 构建报告URL（使用完整URL，以便钉钉可以访问）
                        # 从配置文件读取web配置
                        actual_config = reload_config()
                        web_config = actual_config.web
                        
                        # 优先使用base_url，如果没有则使用host和port组合
                        if web_config.base_url:
                            base_url = web_config.base_url
                        else:
                            base_url = f"http://{web_config.host}:{web_config.port}"
                        
                        report_url_for_dingtalk = f"{base_url}/reports/{report_dir_name}/index.html"
                        logger.info(f"使用配置的Web地址构建报告URL: {report_url_for_dingtalk}")
                        report_url = f"/reports/{report_dir_name}/index.html"
                        test_runs[run_id]["report_url"] = f"/reports/{report_dir_name}/index.html"
                        test_runs[run_id]["full_report_url"] = report_url  # 保存完整URL用于钉钉通知
                        
                        logger.info(f"Allure report generated: {relative_report_dir} with {len(result_files)} tests")
                        
                        # 发送钉钉通知
                        try:
                            # 重新加载配置以确保获取最新的webhook配置
                            actual_config = reload_config()
                            
                            # 调试：查看实际读取的配置值
                            logger.info(f"DingTalk config - enable: {actual_config.dingtalk.enable}, webhook: {actual_config.dingtalk.webhook[:50] if actual_config.dingtalk.webhook else 'None'}...")
                            
                            # 检查是否启用了钉钉通知
                            if not actual_config.dingtalk.enable:
                                logger.debug("DingTalk notification is disabled in config")
                            elif not actual_config.dingtalk.webhook or actual_config.dingtalk.webhook.strip() == "":
                                logger.warning(f"DingTalk webhook is not configured (webhook: '{actual_config.dingtalk.webhook}')")
                            else:
                                # 使用配置文件中的webhook和secret
                                notifier = DingTalkNotifier(actual_config.dingtalk)
                            
                                # 从test_runs获取测试统计
                                run_info = test_runs.get(run_id, {})
                                total_tests = run_info.get("total_tests", len(result_files))
                                passed_tests = run_info.get("passed_tests", 0)
                                failed_tests = run_info.get("failed_tests", 0)
                                
                                # 如果统计不完整，从summary.json读取
                                if total_tests == 0 or (passed_tests == 0 and failed_tests == 0):
                                    summary_file = report_dir / "widgets" / "summary.json"
                                    if summary_file.exists():
                                        try:
                                            with open(summary_file, 'r', encoding='utf-8') as f:
                                                summary_data = json.load(f)
                                                if "statistic" in summary_data:
                                                    stat = summary_data["statistic"]
                                                    total_tests = int(stat.get("total", 0))
                                                    passed_tests = int(stat.get("passed", 0))
                                                    failed_count = int(stat.get("failed", 0))
                                                    broken_count = int(stat.get("broken", 0))
                                                    failed_tests = failed_count + broken_count
                                        except Exception as e:
                                            logger.debug(f"Failed to read summary.json: {e}")
                                
                                # 计算通过率和执行时长
                                pass_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
                                start_time = run_info.get("start_time")
                                end_time = run_info.get("end_time")
                                duration = 0
                                if start_time and end_time:
                                    try:
                                        start = datetime.fromisoformat(start_time)
                                        end = datetime.fromisoformat(end_time)
                                        duration = (end - start).total_seconds()
                                    except:
                                        pass
                                
                                # 获取robot_id
                                robot_id = actual_config.robot.robot_id or "UNKNOWN"
                                
                                # 发送通知
                                notifier.notify_test_complete(
                                    project="RGV 自动化测试",
                                    robot_id=robot_id,
                                    duration=duration,
                                    pass_rate=pass_rate,
                                    total=total_tests,
                                    passed=passed_tests,
                                    failed=failed_tests,
                                    report_url=report_url_for_dingtalk
                                )
                                
                                test_runs[run_id]["logs"].append(f"📱 钉钉通知已发送")
                                logger.info(f"DingTalk notification sent for test run {run_id}")
                        except Exception as e:
                            test_runs[run_id]["logs"].append(f"⚠️ 钉钉通知发送失败: {e}")
                            logger.error(f"Failed to send DingTalk notification: {e}")
                    else:
                        test_runs[run_id]["logs"].append(f"⚠️ Allure 报告生成失败: {result.stderr}")
                        logger.error(f"Allure generation failed: {result.stderr}")
            except Exception as e:
                test_runs[run_id]["logs"].append(f"⚠️ Allure 报告生成失败: {e}")
                logger.error(f"Allure generation exception: {e}")
        
    except Exception as e:
        logger.error(f"Test run {run_id} failed: {e}")
        test_runs[run_id]["status"] = "failed"
        test_runs[run_id]["end_time"] = datetime.now().isoformat()
        test_runs[run_id]["logs"].append(f"❌ 错误: {str(e)}")
    finally:
        current_process = None


@app.get("/", response_class=HTMLResponse)
async def root():
    """返回 Web 控制台 HTML 页面"""
    html_file = Path(__file__).parent / "static" / "index.html"
    if html_file.exists():
        return FileResponse(html_file)
    
    # 如果文件不存在，返回简单的 HTML
    return HTMLResponse(content=get_simple_html(), status_code=200)


@app.get("/api/vehicles")
def list_vehicles():
    """获取车辆列表及当前选中车辆"""
    data = _load_vehicle_store()
    return {"vehicles": data.get("vehicles", []), "active_vehicle_id": data.get("active_vehicle_id")}


@app.post("/api/vehicles")
def add_vehicle(vehicle: VehicleConfig):
    data = _load_vehicle_store()

    vehicle_id = vehicle.vehicle_id or f"{vehicle.robot_id}@{vehicle.host}"
    new_vehicle = vehicle.dict()
    new_vehicle["vehicle_id"] = vehicle_id
    new_vehicle["base_url"] = vehicle.base_url or f"http://{vehicle.host}:9999"

    # 去重后追加
    data["vehicles"] = [v for v in data.get("vehicles", []) if v.get("vehicle_id") != vehicle_id]
    data["vehicles"].append(new_vehicle)

    # 如果之前没有选中的车辆，则默认选中新添加的车辆
    if not data.get("active_vehicle_id"):
        data["active_vehicle_id"] = vehicle_id
        _apply_vehicle_to_config(VehicleConfig(**new_vehicle))

    _save_vehicle_store(data)
    return {"success": True, "vehicle": new_vehicle, "active_vehicle_id": data.get("active_vehicle_id")}


@app.post("/api/vehicles/select")
def select_vehicle(req: VehicleSelectRequest):
    data = _load_vehicle_store()
    vehicle = next((v for v in data.get("vehicles", []) if v.get("vehicle_id") == req.vehicle_id), None)
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    data["active_vehicle_id"] = req.vehicle_id
    _save_vehicle_store(data)
    _apply_vehicle_to_config(VehicleConfig(**vehicle))
    return {"success": True, "vehicle": vehicle}


@app.delete("/api/vehicles/{vehicle_id}")
def delete_vehicle(vehicle_id: str):
    data = _load_vehicle_store()
    before = len(data.get("vehicles", []))
    data["vehicles"] = [v for v in data.get("vehicles", []) if v.get("vehicle_id") != vehicle_id]

    if len(data.get("vehicles", [])) == before:
        raise HTTPException(status_code=404, detail="车辆不存在")

    # 如果删除的是当前选中，自动切换到第一个车辆
    if data.get("active_vehicle_id") == vehicle_id:
        data["active_vehicle_id"] = data["vehicles"][0]["vehicle_id"] if data["vehicles"] else None
        if data.get("active_vehicle_id"):
            _apply_vehicle_to_config(VehicleConfig(**data["vehicles"][0]))

    _save_vehicle_store(data)
    return {"success": True, "active_vehicle_id": data.get("active_vehicle_id")}


@app.get("/api/config")
def get_current_config():
    """获取当前配置"""
    config = get_config()
    store = _load_vehicle_store()
    active_vehicle = None
    if store.get("active_vehicle_id"):
        active_vehicle = next((v for v in store.get("vehicles", []) if v.get("vehicle_id") == store.get("active_vehicle_id")), None)

    base_url = config.robot.base_url
    host = base_url.replace("http://", "").replace("https://", "").split(":")[0] if base_url else ""

    # 优先返回当前选中车辆的信息
    if active_vehicle:
        base_url = active_vehicle.get("base_url") or f"http://{active_vehicle.get('host')}:9999"
        host = active_vehicle.get("host", host)
        robot_id = active_vehicle.get("robot_id", config.robot.robot_id)
        ssh_username = active_vehicle.get("ssh_username", config.ssh.username)
        ssh_password = active_vehicle.get("ssh_password", config.ssh.password)
    else:
        robot_id = config.robot.robot_id
        ssh_username = config.ssh.username
        ssh_password = config.ssh.password

    return {
        "host": host,
        "robot_id": robot_id,
        "base_url": base_url,
        "ssh_username": ssh_username,
        "ssh_password": ssh_password,
        "influxdb_enabled": config.influxdb.enable,
        "mysql_enabled": config.mysql.enable,
        "dingtalk_enabled": config.dingtalk.enable,
        "active_vehicle_id": store.get("active_vehicle_id")
    }


class ConfigSaveRequest(BaseModel):
    """配置保存请求"""
    host: str
    robot_id: str
    ssh_username: Optional[str] = None
    ssh_password: Optional[str] = None


@app.post("/api/config/save")
def save_config(config_data: ConfigSaveRequest):
    """保存配置到config.yaml"""
    try:
        # 构建base_url：host:9999
        base_url = f"http://{config_data.host}:9999"
        
        # 读取现有配置文件
        project_root = Path(__file__).parent.parent.parent
        config_file = project_root / "configs" / "config.yaml"
        
        if not config_file.exists():
            raise HTTPException(status_code=404, detail="配置文件不存在")
        
        # 读取现有配置
        with open(config_file, "r", encoding="utf-8") as f:
            config_dict = yaml.safe_load(f) or {}
        
        # 更新robot配置
        if "robot" not in config_dict:
            config_dict["robot"] = {}
        
        config_dict["robot"]["base_url"] = base_url
        config_dict["robot"]["robot_id"] = config_data.robot_id
        
        # 更新SSH配置（host与robot保持一致）
        if "ssh" not in config_dict:
            config_dict["ssh"] = {}
        
        config_dict["ssh"]["host"] = config_data.host
        
        # 更新SSH用户名和密码（如果提供）
        if config_data.ssh_username is not None:
            config_dict["ssh"]["username"] = config_data.ssh_username
        if config_data.ssh_password is not None:
            config_dict["ssh"]["password"] = config_data.ssh_password
        
        # 保存配置
        with open(config_file, "w", encoding="utf-8") as f:
            yaml.dump(config_dict, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        # 重新加载配置
        reload_config(str(config_file))

        # 同步到车辆列表，保持一致
        store = _load_vehicle_store()
        vehicle_id = f"{config_data.robot_id}@{config_data.host}"
        vehicle_entry = {
            "vehicle_id": vehicle_id,
            "host": config_data.host,
            "robot_id": config_data.robot_id,
            "ssh_username": config_data.ssh_username,
            "ssh_password": config_data.ssh_password,
            "base_url": base_url,
        }
        store["vehicles"] = [v for v in store.get("vehicles", []) if v.get("vehicle_id") != vehicle_id]
        store["vehicles"].append(vehicle_entry)
        store["active_vehicle_id"] = vehicle_id
        _save_vehicle_store(store)

        logger.info(f"配置已保存: host={config_data.host}, robot_id={config_data.robot_id}, base_url={base_url}, ssh_host={config_data.host}, ssh_username={config_data.ssh_username or '未更新'}")
        
        return {
            "success": True,
            "message": "配置保存成功",
            "config": {
                "host": config_data.host,
                "robot_id": config_data.robot_id,
                "base_url": base_url
            }
        }
    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存配置失败: {str(e)}")


@app.get("/api/tests/available")
def get_available_tests():
    """获取可用的测试列表"""
    return {
        "tests": [
            # {
            #     "id": "production_ota_upgrade",
            #     "name": "OTA升级测试",
            #     "description": "OTA升级测试",
            #     "category": "生产自动化测试",
            #     "enabled": False,
            #     "is_auto_test": False
            # },
            {
                "id": "production_full_workflow",
                "name": "完整生产自动化测试流程",
                "description": "按顺序执行所有生产自动化测试用例（版本检查、动作测试、传感器测试、避障测试、负载测试等）",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": True
            },
            {
                "id": "production_software_versions",
                "name": "各软件版本检查",
                "description": "检查主控、从控、传感器等各软件版本",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_son_track_movement",
                "name": "子道行走动作测试",
                "description": "测试子道行走动作",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_direction_switch",
                "name": "换向动作测试",
                "description": "测试换向动作（子道<->母道）",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_horsetoe_photoelectric",
                "name": "马蹄光电测试",
                "description": "测试马蹄光电传感器",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_mother_track_movement",
                "name": "母道行走动作测试",
                "description": "测试母道行走动作",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_lift_up_down",
                "name": "顶升下降动作测试",
                "description": "测试顶升和下降动作",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_robox_emergency_stop",
                "name": "ROBOX急停功能测试",
                "description": "测试ROBOX急停功能",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_imu",
                "name": "IMU测试",
                "description": "测试IMU传感器功能",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_auto_charging",
                "name": "自动充电功能测试",
                "description": "测试自动充电功能",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_obstacle_sensor_calibration",
                "name": "避障传感器标定",
                "description": "执行避障传感器标定（1-4号面）",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_walking_obstacle",
                "name": "行走避障测试",
                "description": "测试行走过程中的避障功能",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_probe_obstacle",
                "name": "探货避障测试",
                "description": "测试探货过程中的避障功能",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            },
            {
                "id": "production_load_cycle",
                "name": "负载循环测试",
                "description": "测试负载循环（顶升/换向/移动等）",
                "category": "生产自动化测试",
                "enabled": True,
                "is_auto_test": False
            }
        ]
    }


@app.post("/api/test/start")
async def start_test(config: TestConfig, background_tasks: BackgroundTasks):
    """启动测试"""
    global current_run_id, test_runs

    # 如果未显式提供配置，则自动使用当前选中的车辆
    if not config.base_url or not config.robot_id:
        store = _load_vehicle_store()
        active_vehicle = None
        if store.get("active_vehicle_id"):
            active_vehicle = next((v for v in store.get("vehicles", []) if v.get("vehicle_id") == store.get("active_vehicle_id")), None)
        if active_vehicle:
            config.base_url = active_vehicle.get("base_url") or f"http://{active_vehicle.get('host')}:9999"
            config.robot_id = active_vehicle.get("robot_id")
            config.vehicle_id = active_vehicle.get("vehicle_id")
            config.host = active_vehicle.get("host")
            config.ssh_username = active_vehicle.get("ssh_username")
            config.ssh_password = active_vehicle.get("ssh_password")
    
    # 检查是否有正在运行的测试
    for run in test_runs.values():
        if run["status"] == "running":
            raise HTTPException(status_code=400, detail="已有测试正在运行，请先停止")
    
    # 创建新的运行记录
    current_run_id += 1
    run_id = current_run_id
    
    test_runs[run_id] = {
        "run_id": run_id,
        "status": "queued",
        "start_time": None,
        "end_time": None,
        "total_tests": 0,
        "passed_tests": 0,
        "failed_tests": 0,
        "current_test": None,
        "progress": 0.0,
        "logs": [],
        "config": config.dict()
    }
    
    # 在后台线程中运行测试（因为 subprocess 是阻塞的）
    thread = threading.Thread(target=run_test_task, args=(run_id, config))
    thread.daemon = True
    thread.start()
    
    return {
        "run_id": run_id,
        "status": "queued",
        "message": "测试已加入队列"
    }


@app.post("/api/test/stop")
async def stop_test():
    """停止测试"""
    global current_process, test_runs
    
    if current_process is None:
        raise HTTPException(status_code=400, detail="没有正在运行的测试")
    
    try:
        current_process.terminate()
        current_process.wait(timeout=5)
        
        # 更新状态
        for run in test_runs.values():
            if run["status"] == "running":
                run["status"] = "stopped"
                run["end_time"] = datetime.now().isoformat()
                run["logs"].append("⚠️ 测试已被用户停止")
        
        return {"message": "测试已停止"}
    except Exception as e:
        logger.error(f"Failed to stop test: {e}")
        raise HTTPException(status_code=500, detail=f"停止测试失败: {str(e)}")


@app.get("/api/test/status/{run_id}")
def get_test_status(run_id: int):
    """获取测试状态"""
    if run_id not in test_runs:
        raise HTTPException(status_code=404, detail="测试运行记录不存在")
    
    run = test_runs[run_id]
    
    # 计算进度
    if run["total_tests"] > 0:
        completed = run["passed_tests"] + run["failed_tests"]
        run["progress"] = (completed / run["total_tests"]) * 100
    elif run["status"] == "running":
        run["progress"] = 50.0  # 运行中但未知总数，显示 50%
    
    return run


@app.get("/api/test/status")
def get_current_status():
    """获取当前测试状态（最新的）"""
    if not test_runs:
        return {
            "run_id": 0,
            "status": "idle",
            "message": "无运行记录"
        }
    
    # 返回最新的运行记录
    latest_run_id = max(test_runs.keys())
    return get_test_status(latest_run_id)


@app.get("/api/test/logs/{run_id}")
def get_test_logs(run_id: int, last_n: int = 50):
    """获取测试日志"""
    if run_id not in test_runs:
        raise HTTPException(status_code=404, detail="测试运行记录不存在")
    
    logs = test_runs[run_id]["logs"]
    return {
        "run_id": run_id,
        "logs": logs[-last_n:] if last_n > 0 else logs,
        "total_lines": len(logs)
    }


@app.get("/api/test/history")
def get_test_history(limit: int = 10):
    """获取测试历史"""
    history = []
    
    for run_id in sorted(test_runs.keys(), reverse=True)[:limit]:
        run = test_runs[run_id]
        history.append({
            "run_id": run_id,
            "status": run["status"],
            "start_time": run["start_time"],
            "end_time": run["end_time"],
            "total_tests": run["total_tests"],
            "passed_tests": run["passed_tests"],
            "failed_tests": run["failed_tests"]
        })

    return {"history": history}


def _collect_failed_nodeids(results_dir: Path) -> List[str]:
    failed = []
    for result_file in results_dir.glob("*-result.json"):
        try:
            with open(result_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            status = data.get("status")
            full_name = data.get("fullName") or data.get("name")
            if status in ("failed", "broken") and full_name:
                failed.append(full_name)
        except Exception as e:
            logger.debug(f"Failed to parse allure result {result_file}: {e}")
    return failed


def _merge_allure_results(original_dir: Path, new_dir: Path, failed_nodeids: List[str]) -> Path:
    merged_dir = original_dir.parent / "allure-results-merged"
    if merged_dir.exists():
        shutil.rmtree(merged_dir)
    shutil.copytree(original_dir, merged_dir)

    failed_set = set(failed_nodeids)
    if failed_set:
        for file in list(merged_dir.glob("*-result.json")):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                full_name = data.get("fullName") or data.get("name")
                if full_name in failed_set:
                    file.unlink()
            except Exception as e:
                logger.debug(f"Failed to clean old failed result {file}: {e}")

    for src_file in new_dir.glob("*"):
        if src_file.is_file():
            shutil.copy(src_file, merged_dir / src_file.name)

    return merged_dir


def rerun_failed_tests_task(report_name: str, run_id: int, vehicle: Optional[Dict[str, Any]] = None):
    """后台线程：重跑指定报告中的失败用例并更新报告"""
    global current_process

    report_dir = reports_dir / report_name
    stored_results = report_dir / "allure-results"
    if not stored_results.exists():
        test_runs[run_id] = {
            "run_id": run_id,
            "status": "failed",
            "logs": ["❌ 未找到存档的 Allure 结果，无法补测失败用例"],
        }
        return

    failed_nodeids = _collect_failed_nodeids(stored_results)
    if not failed_nodeids:
        test_runs[run_id] = {
            "run_id": run_id,
            "status": "completed",
            "logs": ["✅ 当前报告没有失败用例，无需补测"],
        }
        return

    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    if vehicle:
        if vehicle.get("base_url"):
            env['ROBOT_BASE_URL'] = vehicle.get("base_url")
        if vehicle.get("robot_id"):
            env['ROBOT_ROBOT_ID'] = vehicle.get("robot_id")

    rerun_results_dir = reports_dir / f"allure-rerun-{run_id}"
    cmd = ["pytest", "-v", "--tb=short"] + failed_nodeids + ["--alluredir", str(rerun_results_dir)]

    test_runs[run_id] = {
        "run_id": run_id,
        "status": "running",
        "start_time": datetime.now().isoformat(),
        "logs": [f"🔁 开始补测 {len(failed_nodeids)} 个失败用例"],
        "total_tests": len(failed_nodeids),
        "passed_tests": 0,
        "failed_tests": 0,
        "report_dir_name": report_name,
    }

    try:
        if rerun_results_dir.exists():
            shutil.rmtree(rerun_results_dir)

        current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace',
            env=env,
            cwd=str(project_root)
        )

        for line in iter(current_process.stdout.readline, ''):
            if line:
                line = line.strip()
                if "PASSED" in line:
                    test_runs[run_id]["passed_tests"] += 1
                elif "FAILED" in line:
                    test_runs[run_id]["failed_tests"] += 1
                test_runs[run_id].setdefault("logs", []).append(line)

        current_process.wait()
        exit_code = current_process.returncode

        merged_dir = _merge_allure_results(stored_results, rerun_results_dir, failed_nodeids)

        # 重新生成原有报告
        allure_cmd = "allure"
        if os.name == 'nt':
            allure_path = r"D:\allure-2.35.1\bin\allure.bat"
            if os.path.exists(allure_path):
                allure_cmd = allure_path

        generate_result = subprocess.run(
            [allure_cmd, "generate", str(merged_dir), "-o", str(report_dir), "--clean"],
            capture_output=True,
            text=True,
            timeout=30
        )

        if generate_result.returncode == 0:
            # 更新存档结果供后续再次补测
            if stored_results.exists():
                shutil.rmtree(stored_results)
            shutil.copytree(merged_dir, stored_results)

            test_runs[run_id]["status"] = "completed" if exit_code == 0 else "failed"
            test_runs[run_id]["end_time"] = datetime.now().isoformat()
            test_runs[run_id]["report_url"] = f"/reports/{report_name}/index.html"
            test_runs[run_id].setdefault("logs", []).append("✅ 报告已更新，包含补测结果")
        else:
            test_runs[run_id]["status"] = "failed"
            test_runs[run_id].setdefault("logs", []).append(f"⚠️ 生成报告失败: {generate_result.stderr}")
    except Exception as e:
        test_runs[run_id]["status"] = "failed"
        test_runs[run_id].setdefault("logs", []).append(f"❌ 补测过程中出现错误: {e}")
        logger.error(f"Failed to rerun failed tests: {e}")
    finally:
        current_process = None
        if rerun_results_dir.exists():
            shutil.rmtree(rerun_results_dir)


@app.post("/api/reports/{report_name}/rerun_failed")
def rerun_failed_report(report_name: str):
    """仅重跑指定报告中的失败用例，并更新原报告"""
    global current_run_id, current_process

    if current_process is not None:
        raise HTTPException(status_code=400, detail="已有测试正在运行，请稍后再试")

    current_run_id += 1
    run_id = current_run_id

    store = _load_vehicle_store()
    active_vehicle = None
    if store.get("active_vehicle_id"):
        active_vehicle = next((v for v in store.get("vehicles", []) if v.get("vehicle_id") == store.get("active_vehicle_id")), None)

    thread = threading.Thread(target=rerun_failed_tests_task, args=(report_name, run_id, active_vehicle))
    thread.daemon = True
    thread.start()

    return {"run_id": run_id, "status": "queued", "message": "已开始补测失败用例"}


@app.get("/api/reports/list")
def list_allure_reports(filter_robot_id: Optional[str] = None):
    """获取所有 Allure 报告列表"""
    # 使用绝对路径，确保正确找到报告目录
    project_root = Path(__file__).parent.parent.parent
    reports_dir = project_root / "reports"
    reports = []
    
    if reports_dir.exists():
        # 查找所有报告目录（格式：{robot_id}_{year}_{month}_{day}_{hour}_{minute}）
        # 也兼容旧的格式 allure-report-*
        for report_dir in reports_dir.iterdir():
            if not report_dir.is_dir() or not (report_dir / "index.html").exists():
                continue
            
            dir_name = report_dir.name
            
            # 解析新格式：{robot_id}_{year}_{month}_{day}_{hour}_{minute}
            # 例如：0017_2025_10_31_09_56
            if "_" in dir_name and not dir_name.startswith("allure-report-"):
                parts = dir_name.split("_")
                if len(parts) >= 6:
                    # 新格式：robot_id + 5个时间部分（年_月_日_时_分）
                    report_robot_id = parts[0]
                    if filter_robot_id and report_robot_id != filter_robot_id:
                        continue

                    timestamp = "_".join(parts[1:6])  # year_month_day_hour_minute
                    
                    # 获取目录修改时间
                    mtime = report_dir.stat().st_mtime
                    created_time = datetime.fromtimestamp(mtime).isoformat()
                    
                    # 尝试从 test_runs 中找到匹配的报告
                    # 优先通过报告目录名称精确匹配，否则通过robot_id匹配
                    matched_run_id = None
                    for run_id, run_info in test_runs.items():
                        # 精确匹配：通过报告目录名称
                        if run_info.get("report_dir_name") == dir_name:
                            matched_run_id = run_id
                            break
                    
                    # 如果精确匹配失败，尝试通过robot_id匹配（使用最近匹配的那个）
                    if not matched_run_id:
                        for run_id, run_info in test_runs.items():
                            run_config = run_info.get("config", {})
                            if run_config.get("robot_id") == report_robot_id:
                                matched_run_id = run_id
                                break  # 找到第一个匹配的就使用
                    
                    run_info = test_runs.get(matched_run_id, {}) if matched_run_id else {}
                    
                    # 优先从Allure报告的summary.json中读取统计信息（最可靠）
                    total_tests = 0
                    passed_tests = 0
                    failed_tests = 0
                    status = "unknown"  # 默认状态
                    
                    summary_file = report_dir / "widgets" / "summary.json"
                    if summary_file.exists():
                        try:
                            with open(summary_file, 'r', encoding='utf-8') as f:
                                summary_data = json.load(f)
                                if "statistic" in summary_data:
                                    stat = summary_data["statistic"]
                                    total_tests = int(stat.get("total", 0))
                                    passed_tests = int(stat.get("passed", 0))
                                    # Allure中失败测试可能标记为failed或broken，需要合并
                                    failed_count = int(stat.get("failed", 0))
                                    broken_count = int(stat.get("broken", 0))
                                    failed_tests = failed_count + broken_count  # 失败数 = failed + broken
                                    # 如果有失败的测试（failed或broken），状态为failed，否则为completed
                                    if failed_tests > 0:
                                        status = "failed"
                                    elif total_tests > 0:
                                        status = "completed"
                        except Exception as e:
                            logger.debug(f"Failed to read summary.json from {summary_file}: {e}")
                    
                    # 如果从summary.json中读取失败，尝试从test_runs中获取（作为备选）
                    if total_tests == 0:
                        total_tests = int(run_info.get("total_tests", 0))
                        passed_tests = int(run_info.get("passed_tests", 0))
                        failed_tests = int(run_info.get("failed_tests", 0))
                        # 从test_runs获取状态，如果没有则根据统计数据推断
                        if run_info.get("status") and run_info.get("status") != "unknown":
                            status = run_info.get("status")
                        elif failed_tests > 0:
                            status = "failed"
                        elif total_tests > 0:
                            status = "completed"
                    
                    reports.append({
                        "run_id": matched_run_id or 0,
                        "robot_id": report_robot_id,
                        "timestamp": timestamp,
                        "created_time": created_time,
                        "report_dir": report_dir.name,
                        "report_url": f"/reports/{report_dir.name}/index.html",
                        "status": status,
                        "total_tests": int(total_tests),
                        "passed_tests": int(passed_tests),
                        "failed_tests": int(failed_tests)
                    })
            # 兼容旧格式：allure-report-{run_id}-{timestamp}
            elif dir_name.startswith("allure-report-"):
                parts = dir_name.replace("allure-report-", "").split("-")
                
                try:
                    run_id = int(parts[0])
                    timestamp = parts[1] + "_" + parts[2] if len(parts) >= 3 else "unknown"
                    
                    # 获取目录修改时间
                    mtime = report_dir.stat().st_mtime
                    created_time = datetime.fromtimestamp(mtime).isoformat()
                    
                    # 尝试从 test_runs 获取更多信息
                    run_info = test_runs.get(run_id, {})
                    
                    # 优先从Allure报告的summary.json中读取统计信息
                    total_tests = 0
                    passed_tests = 0
                    failed_tests = 0
                    status = "unknown"  # 默认状态
                    
                    summary_file = report_dir / "widgets" / "summary.json"
                    if summary_file.exists():
                        try:
                            with open(summary_file, 'r', encoding='utf-8') as f:
                                summary_data = json.load(f)
                                if "statistic" in summary_data:
                                    stat = summary_data["statistic"]
                                    total_tests = int(stat.get("total", 0))
                                    passed_tests = int(stat.get("passed", 0))
                                    # Allure中失败测试可能标记为failed或broken，需要合并
                                    failed_count = int(stat.get("failed", 0))
                                    broken_count = int(stat.get("broken", 0))
                                    failed_tests = failed_count + broken_count  # 失败数 = failed + broken
                                    # 如果有失败的测试（failed或broken），状态为failed，否则为completed
                                    if failed_tests > 0:
                                        status = "failed"
                                    elif total_tests > 0:
                                        status = "completed"
                        except Exception as e:
                            logger.debug(f"Failed to read summary.json from {summary_file}: {e}")
                    
                    # 如果从summary.json中读取失败，尝试从test_runs中获取（作为备选）
                    if total_tests == 0:
                        total_tests = int(run_info.get("total_tests", 0))
                        passed_tests = int(run_info.get("passed_tests", 0))
                        failed_tests = int(run_info.get("failed_tests", 0))
                        # 从test_runs获取状态，如果没有则根据统计数据推断
                        if run_info.get("status") and run_info.get("status") != "unknown":
                            status = run_info.get("status")
                        elif failed_tests > 0:
                            status = "failed"
                        elif total_tests > 0:
                            status = "completed"
                    
                    reports.append({
                        "run_id": run_id,
                        "robot_id": "UNKNOWN",
                        "timestamp": timestamp,
                        "created_time": created_time,
                        "report_dir": report_dir.name,
                        "report_url": f"/reports/{report_dir.name}/index.html",
                        "status": status,
                        "total_tests": int(total_tests),
                        "passed_tests": int(passed_tests),
                        "failed_tests": int(failed_tests)
                    })
                except (ValueError, IndexError):
                    continue
    
    # 按创建时间降序排序（最新的在前）
    reports.sort(key=lambda x: x["created_time"], reverse=True)
    
    return {
        "reports": reports,
        "total": len(reports)
    }


@app.delete("/api/reports/{report_name}")
def delete_allure_report(report_name: str):
    """删除指定的 Allure 报告"""
    try:
        # 验证报告名称格式（支持新格式和旧格式）
        # 新格式：{robot_id}_{year}_{month}_{day}_{hour}_{minute}
        # 旧格式：allure-report-*
        is_new_format = "_" in report_name and not report_name.startswith("allure-report-")
        is_old_format = report_name.startswith("allure-report-")
        
        if not (is_new_format or is_old_format):
            raise HTTPException(status_code=400, detail="无效的报告名称格式")
        
        # 使用绝对路径
        project_root = Path(__file__).parent.parent.parent
        reports_dir = project_root / "reports"
        report_path = reports_dir / report_name
        
        # 检查报告是否存在
        if not report_path.exists() or not report_path.is_dir():
            raise HTTPException(status_code=404, detail="报告不存在")
        
        # 删除报告目录
        shutil.rmtree(report_path)
        logger.info(f"Deleted report: {report_name}")
        
        return {
            "success": True,
            "message": f"报告 {report_name} 已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete report {report_name}: {e}")
        raise HTTPException(status_code=500, detail=f"删除报告失败: {str(e)}")


@app.get("/api/reports/debug/{report_name:path}")
def debug_report_path(report_name: str):
    """调试端点：检查报告路径是否正确"""
    project_root = Path(__file__).parent.parent.parent
    reports_dir = project_root / "reports"
    report_path = reports_dir / report_name
    
    result = {
        "report_name": report_name,
        "reports_dir": str(reports_dir.resolve()),
        "full_path": str(report_path.resolve()),
        "exists": report_path.exists(),
        "is_file": report_path.is_file() if report_path.exists() else False,
        "is_dir": report_path.is_dir() if report_path.exists() else False,
    }
    
    if report_path.is_dir():
        index_file = report_path / "index.html"
        result["index_html_exists"] = index_file.exists()
        result["index_html_path"] = str(index_file.resolve())
    
    return result


@app.get("/api/report/allure")
def get_allure_report():
    """获取最新的 Allure 报告地址"""
    reports_list = list_allure_reports()
    
    if reports_list["total"] > 0:
        latest = reports_list["reports"][0]
        return {
            "available": True,
            "run_id": latest["run_id"],
            "url": latest["report_url"],
            "created_time": latest["created_time"]
        }
    else:
        return {
            "available": False,
            "message": "报告未生成，请先运行测试"
        }


def get_simple_html():
    """返回简单的 HTML 控制台（如果 static 文件不存在）"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RGV 自动化测试控制台</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f5f5f5;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .header p { opacity: 0.9; }
        .card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .card h2 {
            font-size: 20px;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .test-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
        }
        .test-item {
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 15px;
            cursor: pointer;
            transition: all 0.3s;
        }
        .test-item:hover {
            border-color: #667eea;
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(102, 126, 234, 0.2);
        }
        .test-item.selected {
            border-color: #667eea;
            background: #f0f4ff;
        }
        .test-item[data-is-auto-test="true"].selected {
            border-color: #27ae60 !important;
            border-width: 2px !important;
            background: #e8f5e9 !important;
        }
        .test-item.disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .test-item h3 {
            font-size: 16px;
            margin-bottom: 8px;
            color: #333;
        }
        .test-item p {
            font-size: 13px;
            color: #666;
        }
        .test-item .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 11px;
            margin-top: 8px;
            background: #667eea;
            color: white;
        }
        .controls {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }
        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 6px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        .btn-primary {
            background: #667eea;
            color: white;
        }
        .btn-primary:hover { background: #5568d3; }
        .btn-danger {
            background: #e74c3c;
            color: white;
        }
        .btn-danger:hover { background: #c0392b; }
        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .status-box {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 15px;
            border-radius: 4px;
            margin-bottom: 15px;
        }
        .status-box h3 {
            font-size: 14px;
            color: #666;
            margin-bottom: 5px;
        }
        .status-box .value {
            font-size: 24px;
            font-weight: 700;
            color: #333;
        }
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e0e0e0;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 10px;
        }
        .progress-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s;
        }
        .logs {
            background: #1e1e1e;
            color: #d4d4d4;
            padding: 15px;
            border-radius: 6px;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            max-height: 400px;
            overflow-y: auto;
        }
        .logs .log-line {
            margin-bottom: 4px;
        }
        .status-running { color: #3498db; }
        .status-completed { color: #27ae60; }
        .status-failed { color: #e74c3c; }
        .status-idle { color: #95a5a6; }
        .report-item {
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            padding: 15px;
            margin-bottom: 10px;
            transition: all 0.3s;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .report-item:hover {
            border-color: #667eea;
            box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
        }
        .report-actions {
            display: flex;
            gap: 10px;
            align-items: center;
        }
        .btn-delete {
            background: #e74c3c;
            color: white;
        }
        .btn-delete:hover {
            background: #c0392b;
        }
        .report-info {
            flex: 1;
        }
        .report-info h3 {
            font-size: 16px;
            margin-bottom: 5px;
            color: #333;
        }
        .report-info p {
            font-size: 13px;
            color: #666;
            margin: 3px 0;
        }
        .report-stats {
            display: flex;
            gap: 15px;
            margin-right: 15px;
        }
        .report-stat {
            text-align: center;
        }
        .report-stat .label {
            font-size: 11px;
            color: #666;
        }
        .report-stat .value {
            font-size: 18px;
            font-weight: 600;
        }
        .btn-small {
            padding: 8px 16px;
            font-size: 13px;
            border-radius: 4px;
            border: none;
            cursor: pointer;
            background: #667eea;
            color: white;
            text-decoration: none;
            display: inline-block;
        }
        .btn-small:hover {
            background: #5568d3;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚗 RGV 自动化测试控制台</h1>
            <p>可视化配置、启动测试并查看实时状态</p>
        </div>
        
        <div class="card">
            <h2>⚙️ 小车配置</h2>
            <div style="background:#f8f9ff; border:1px dashed #d0d7ff; padding:12px; border-radius:8px; margin-bottom:15px;">
                <h3 style="margin-bottom:10px;">🚗 车辆管理</h3>
                <div id="vehicle-list" style="display:flex; flex-wrap:wrap; gap:10px; margin-bottom:15px;"></div>
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(240px,1fr)); gap:10px; margin-bottom:10px;">
                    <div>
                        <label style="display:block; font-weight:600; margin-bottom:5px;">Host IP</label>
                        <input type="text" id="vehicle-host" placeholder="例如: 10.12.13.200"
                               style="width:100%; padding:10px; border:2px solid #e0e0e0; border-radius:6px; font-size:14px;">
                    </div>
                    <div>
                        <label style="display:block; font-weight:600; margin-bottom:5px;">车号 (Robot ID)</label>
                        <input type="text" id="vehicle-robot-id" placeholder="例如: 0017"
                               style="width:100%; padding:10px; border:2px solid #e0e0e0; border-radius:6px; font-size:14px;">
                    </div>
                    <div>
                        <label style="display:block; font-weight:600; margin-bottom:5px;">SSH 用户名</label>
                        <input type="text" id="vehicle-ssh-username" placeholder="例如: root"
                               style="width:100%; padding:10px; border:2px solid #e0e0e0; border-radius:6px; font-size:14px;">
                    </div>
                    <div>
                        <label style="display:block; font-weight:600; margin-bottom:5px;">SSH 密码</label>
                        <input type="password" id="vehicle-ssh-password" placeholder="例如: linaro"
                               style="width:100%; padding:10px; border:2px solid #e0e0e0; border-radius:6px; font-size:14px;">
                    </div>
                </div>
                <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
                    <button class="btn btn-primary" id="btn-add-vehicle" style="padding:10px 20px;">➕ 添加/更新车辆</button>
                    <span id="vehicle-status" style="color:#666; font-size:14px;"></span>
                </div>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 15px;">
                <div>
                    <label style="display: block; margin-bottom: 5px; font-weight: 600; color: #333;">Host IP</label>
                    <input type="text" id="config-host" placeholder="例如: 10.12.13.200"
                           style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 14px;">
                </div>
                <div>
                    <label style="display: block; margin-bottom: 5px; font-weight: 600; color: #333;">车号 (Robot ID)</label>
                    <input type="text" id="config-robot-id" placeholder="例如: 0017"
                           style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 14px;">
                </div>
            </div>
            <div style="margin-bottom: 15px;">
                <label style="display: block; margin-bottom: 5px; font-weight: 600; color: #333;">机器人/上位机 Base URL（可选，多车隔离）</label>
                <input type="text" id="config-base-url" placeholder="例如: http://10.12.13.200:9999"
                       style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 14px;">
                <small style="color:#666;">如不填，默认使用 Host 拼接 9999</small>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 15px;">
                <div>
                    <label style="display: block; margin-bottom: 5px; font-weight: 600; color: #333;">SSH 用户名</label>
                    <input type="text" id="config-ssh-username" placeholder="例如: root"
                           style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 14px;">
                </div>
                <div>
                    <label style="display: block; margin-bottom: 5px; font-weight: 600; color: #333;">SSH 密码</label>
                    <input type="password" id="config-ssh-password" placeholder="例如: linaro"
                           style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 14px;">
                </div>
            </div>
            <div style="display: flex; gap: 10px; align-items: center;">
                <button class="btn btn-primary" id="btn-save-config" style="padding: 10px 20px;">💾 保存配置</button>
                <span id="config-save-status" style="color: #666; font-size: 14px;"></span>
            </div>
        </div>
        
        <div class="card">
            <h2>📋 选择测试用例</h2>
            <div id="test-grid" class="test-grid">
                <!-- 测试用例将通过 JS 动态加载 -->
            </div>
        </div>
        
        <div class="card">
            <h2>🎮 控制台</h2>
            <div class="controls">
                <button class="btn btn-primary" id="btn-start">▶️ 启动测试</button>
                <button class="btn btn-danger" id="btn-stop" disabled>⏹️ 停止测试</button>
            </div>
            <div style="margin-top:10px; display:flex; gap:10px; align-items:center;">
                <label style="display:flex; align-items:center; gap:6px; font-size:14px; color:#333;">
                    <input type="checkbox" id="rerun-failed-checkbox">
                    仅重跑上次失败用例（pytest --lf）
                </label>
            </div>
        </div>
        
        <div class="card">
            <h2>📊 运行状态</h2>
            <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 15px;">
                <div class="status-box">
                    <h3>状态</h3>
                    <div class="value status-idle" id="status-text">空闲</div>
                </div>
                <div class="status-box">
                    <h3>总计</h3>
                    <div class="value" id="total-tests">0</div>
                </div>
                <div class="status-box">
                    <h3>通过</h3>
                    <div class="value" style="color: #27ae60;" id="passed-tests">0</div>
                </div>
                <div class="status-box">
                    <h3>失败</h3>
                    <div class="value" style="color: #e74c3c;" id="failed-tests">0</div>
                </div>
            </div>
            <div class="progress-bar">
                <div class="progress-bar-fill" id="progress-fill" style="width: 0%;"></div>
            </div>
            <div id="current-test" style="margin-top: 10px; color: #666; font-size: 14px;"></div>
        </div>
        
        <div class="card">
            <h2>📝 实时日志</h2>
            <div class="logs" id="logs-container">
                <div class="log-line">等待启动测试...</div>
            </div>
        </div>
        
        <div class="card">
            <h2>📊 测试报告历史</h2>
            <div id="reports-list" style="margin-top: 15px;">
                <p style="color: #666;">正在加载报告列表...</p>
            </div>
        </div>
    </div>
    
    <script>
        let selectedTests = [];
        let currentRunId = 0;
        let statusInterval = null;
        let vehicles = [];
        let activeVehicleId = null;

        function fillConfigForm(vehicle) {
            document.getElementById('config-host').value = vehicle?.host || '';
            document.getElementById('config-robot-id').value = vehicle?.robot_id || '';
            document.getElementById('config-base-url').value = vehicle?.base_url || '';
            document.getElementById('config-ssh-username').value = vehicle?.ssh_username || '';
            document.getElementById('config-ssh-password').value = vehicle?.ssh_password || '';
            document.getElementById('vehicle-host').value = vehicle?.host || '';
            document.getElementById('vehicle-robot-id').value = vehicle?.robot_id || '';
            document.getElementById('vehicle-ssh-username').value = vehicle?.ssh_username || '';
            document.getElementById('vehicle-ssh-password').value = vehicle?.ssh_password || '';
        }

        function renderVehicles() {
            const container = document.getElementById('vehicle-list');
            if (!vehicles.length) {
                container.innerHTML = '<p style="color:#666;">暂无车辆，请先添加</p>';
                return;
            }

            container.innerHTML = vehicles.map(v => {
                const active = v.vehicle_id === activeVehicleId;
                return `
                    <div style="border:1px solid ${active ? '#667eea' : '#e0e0e0'}; padding:10px; border-radius:6px; min-width:240px; background:${active ? '#f0f4ff' : '#fff'};">
                        <div style="font-weight:600;">${v.robot_id || '未知车号'} (${v.host})</div>
                        <div style="font-size:12px; color:#666;">SSH: ${v.ssh_username || '-'} / ${v.ssh_password ? '******' : '-'}</div>
                        <div style="margin-top:8px; display:flex; gap:6px; flex-wrap:wrap;">
                            <button class="btn-small" style="background:${active ? '#27ae60' : '#667eea'};" onclick="selectVehicle('${v.vehicle_id}')">${active ? '已选中' : '切换'}</button>
                            <button class="btn-small btn-delete" onclick="removeVehicle('${v.vehicle_id}')">删除</button>
                        </div>
                    </div>
                `;
            }).join('');
        }

        async function loadVehicles() {
            try {
                const res = await fetch('/api/vehicles');
                const data = await res.json();
                vehicles = data.vehicles || [];
                activeVehicleId = data.active_vehicle_id || null;

                const active = vehicles.find(v => v.vehicle_id === activeVehicleId);
                if (active) {
                    fillConfigForm(active);
                } else {
                    await loadConfig();
                }

                renderVehicles();
                loadReports();
            } catch (err) {
                console.error('加载车辆列表失败:', err);
            }
        }

        async function addOrUpdateVehicle() {
            const host = document.getElementById('vehicle-host').value.trim();
            const robotId = document.getElementById('vehicle-robot-id').value.trim();
            const sshUsername = document.getElementById('vehicle-ssh-username').value.trim();
            const sshPassword = document.getElementById('vehicle-ssh-password').value.trim();
            const statusEl = document.getElementById('vehicle-status');

            if (!host || !robotId) {
                statusEl.textContent = '❌ 请填写Host和车号';
                statusEl.style.color = '#e74c3c';
                return;
            }

            try {
                statusEl.textContent = '🚗 保存中...';
                statusEl.style.color = '#667eea';

                const res = await fetch('/api/vehicles', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        host,
                        robot_id: robotId,
                        ssh_username: sshUsername || null,
                        ssh_password: sshPassword || null
                    })
                });

                const data = await res.json();
                if (res.ok) {
                    statusEl.textContent = '✅ 车辆已保存';
                    statusEl.style.color = '#27ae60';
                    await selectVehicle(data.vehicle.vehicle_id);
                } else {
                    statusEl.textContent = '❌ ' + (data.detail || '保存失败');
                    statusEl.style.color = '#e74c3c';
                }
            } catch (err) {
                statusEl.textContent = '❌ 保存失败: ' + err.message;
                statusEl.style.color = '#e74c3c';
            }
        }

        async function selectVehicle(vehicleId) {
            try {
                const res = await fetch('/api/vehicles/select', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ vehicle_id: vehicleId })
                });
                if (res.ok) {
                    activeVehicleId = vehicleId;
                    await loadVehicles();
                }
            } catch (err) {
                console.error('切换车辆失败:', err);
            }
        }

        async function removeVehicle(vehicleId) {
            if (!confirm('确认删除该车辆配置吗？')) return;
            try {
                const res = await fetch(`/api/vehicles/${vehicleId}`, { method: 'DELETE' });
                if (res.ok) {
                    await loadVehicles();
                }
            } catch (err) {
                console.error('删除车辆失败:', err);
            }
        }
        
        // 加载可用测试
        async function loadTests() {
            const res = await fetch('/api/tests/available');
            const data = await res.json();
            const grid = document.getElementById('test-grid');
            grid.innerHTML = '';
            
            data.tests.forEach(test => {
                const item = document.createElement('div');
                // 检查测试是否在selectedTests数组中，并且是否启用
                const isSelected = test.enabled && selectedTests.includes(test.id);
                const isDisabled = !test.enabled;
                const isAutoTest = test.is_auto_test === true;
                
                item.className = 'test-item' + 
                    (isDisabled ? ' disabled' : '') +
                    (isSelected ? ' selected' : '');
                
                // 保存is_auto_test属性到data属性中
                if (isAutoTest) {
                    item.dataset.isAutoTest = 'true';
                }
                
                // 为自动化测试项添加特殊样式（选中时绿色，未选中时默认）
                if (isAutoTest) {
                    if (isSelected) {
                        item.style.borderColor = '#27ae60';
                        item.style.borderWidth = '2px';
                        item.style.background = '#e8f5e9';
                    } else {
                        item.style.borderColor = '#e0e0e0';
                        item.style.borderWidth = '2px';
                        item.style.background = 'white';
                    }
                }
                
                item.innerHTML = `
                    <h3>${test.name}</h3>
                    <p>${test.description}</p>
                    <span class="badge">${test.category}</span>
                `;
                
                if (test.enabled) {
                    item.style.cursor = 'pointer';
                    item.onclick = () => toggleTest(test.id, item);
                } else {
                    item.style.cursor = 'not-allowed';
                }
                
                grid.appendChild(item);
            });
        }
        
        function toggleTest(testId, element) {
            // 防止点击禁用项
            if (element.classList.contains('disabled')) {
                return;
            }
            
            // 获取测试项的is_auto_test属性（从data属性中获取）
            const isAutoTest = element.dataset.isAutoTest === 'true';
            
            // 切换选中状态
            if (selectedTests.includes(testId)) {
                // 取消选择
                selectedTests = selectedTests.filter(t => t !== testId);
                element.classList.remove('selected');
                // 更新自动化测试项的样式
                if (isAutoTest) {
                    element.style.borderColor = '#e0e0e0';
                    element.style.background = 'white';
                }
                // 恢复所有测试项的可用状态
                document.querySelectorAll('.test-item').forEach(item => {
                    if (!item.classList.contains('disabled')) {
                        item.style.opacity = '1';
                        item.style.pointerEvents = 'auto';
                        item.style.cursor = 'pointer';
                    }
                });
                console.log('取消选择:', testId, '当前选择:', selectedTests);
            } else {
                // 选择逻辑：互斥检查
                if (isAutoTest) {
                    // 如果选择的是完整自动化测试流程，清空其他选择并禁用其他测试项
                    selectedTests = ['production_full_workflow'];
                    // 取消所有其他测试项的选中状态
                    document.querySelectorAll('.test-item').forEach(item => {
                        if (item !== element && item.dataset.isAutoTest !== 'true') {
                            item.classList.remove('selected');
                            // 禁用其他测试项
                            item.style.opacity = '0.5';
                            item.style.pointerEvents = 'none';
                            item.style.cursor = 'not-allowed';
                        }
                    });
                } else {
                    // 如果选择的是单项测试，取消完整自动化测试流程的选中并禁用完整测试流程
                    if (selectedTests.includes('production_full_workflow')) {
                        selectedTests = [];
                        document.querySelectorAll('.test-item').forEach(item => {
                            if (item.dataset.isAutoTest === 'true') {
                                item.classList.remove('selected');
                                // 恢复自动化测试项的默认样式
                                item.style.borderColor = '#e0e0e0';
                                item.style.background = 'white';
                            }
                        });
                    }
                    // 禁用完整测试流程项
                    document.querySelectorAll('.test-item').forEach(item => {
                        if (item.dataset.isAutoTest === 'true') {
                            item.style.opacity = '0.5';
                            item.style.pointerEvents = 'none';
                            item.style.cursor = 'not-allowed';
                        }
                    });
                    selectedTests.push(testId);
                }
                element.classList.add('selected');
                // 更新自动化测试项的选中样式
                if (isAutoTest) {
                    element.style.borderColor = '#27ae60';
                    element.style.borderWidth = '2px';
                    element.style.background = '#e8f5e9';
                }
                console.log('选择:', testId, '当前选择:', selectedTests);
            }
        }
        
        // 启动测试
        document.getElementById('btn-start').onclick = async () => {
            if (selectedTests.length === 0) {
                alert('请至少选择一个测试用例');
                return;
            }
            
            // 检查是否选中了完整自动化测试流程
            const isAutoTest = selectedTests.includes('production_full_workflow');
            
            if (isAutoTest && selectedTests.length > 1) {
                alert('选中"完整生产自动化测试流程"时，不能同时选择其他测试用例');
                return;
            }
            
            if (!isAutoTest && selectedTests.length > 0) {
                // 检查是否同时选择了完整测试流程和其他测试
                const hasFullWorkflow = selectedTests.some(t => t === 'production_full_workflow');
                const hasOtherTests = selectedTests.some(t => t !== 'production_full_workflow');
                if (hasFullWorkflow && hasOtherTests) {
                    alert('选中"完整生产自动化测试流程"时，不能同时选择其他测试用例');
                    return;
                }
            }
            
            // 清理之前的报告检查间隔（如果有）
            if (window.reportCheckInterval) {
                clearInterval(window.reportCheckInterval);
                window.reportCheckInterval = null;
            }
            
            try {
                const res = await fetch('/api/test/start', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        selected_tests: isAutoTest ? ['production_full_workflow'] : selectedTests,
                        use_test_plan: false,
                        test_plan_path: null,
                        enable_allure: true,
                        rerun_failed: document.getElementById('rerun-failed-checkbox').checked,
                        base_url: document.getElementById('config-base-url').value.trim() || null,
                        robot_id: document.getElementById('config-robot-id').value.trim() || null,
                        vehicle_id: activeVehicleId,
                        host: document.getElementById('config-host').value.trim() || null,
                        ssh_username: document.getElementById('config-ssh-username').value.trim() || null,
                        ssh_password: document.getElementById('config-ssh-password').value.trim() || null
                    })
                });
                
                const data = await res.json();
                currentRunId = data.run_id;
                
                document.getElementById('btn-start').disabled = true;
                document.getElementById('btn-stop').disabled = false;
                
                // 开始轮询状态
                statusInterval = setInterval(updateStatus, 1000);
            } catch (err) {
                alert('启动失败: ' + err.message);
            }
        };
        
        // 停止测试
        document.getElementById('btn-stop').onclick = async () => {
            try {
                await fetch('/api/test/stop', { method: 'POST' });
                clearInterval(statusInterval);
                // 清理报告检查间隔
                if (window.reportCheckInterval) {
                    clearInterval(window.reportCheckInterval);
                    window.reportCheckInterval = null;
                }
                document.getElementById('btn-start').disabled = false;
                document.getElementById('btn-stop').disabled = true;
            } catch (err) {
                alert('停止失败: ' + err.message);
            }
        };
        
        // 更新状态
        async function updateStatus() {
            try {
                let res = await fetch(`/api/test/status/${currentRunId}`);
                
                // 如果返回 404，说明 run_id 不存在，使用当前状态端点
                if (res.status === 404) {
                    res = await fetch(`/api/test/status`);
                    const currentData = await res.json();
                    // 如果返回的是 idle 状态，重置 currentRunId 为 0
                    if (currentData.status === 'idle' || currentData.run_id === 0) {
                        currentRunId = 0;
                        // 停止轮询
                        if (statusInterval) {
                            clearInterval(statusInterval);
                            statusInterval = null;
                        }
                        // 重置UI状态
                        document.getElementById('status-text').textContent = '空闲';
                        document.getElementById('status-text').className = 'value status-idle';
                        document.getElementById('total-tests').textContent = '0';
                        document.getElementById('passed-tests').textContent = '0';
                        document.getElementById('failed-tests').textContent = '0';
                        document.getElementById('progress-fill').style.width = '0%';
                        document.getElementById('current-test').textContent = '';
                        document.getElementById('btn-start').disabled = false;
                        document.getElementById('btn-stop').disabled = true;
                        return;
                    }
                    // 如果有有效的 run_id，更新 currentRunId
                    if (currentData.run_id && currentData.run_id > 0) {
                        currentRunId = currentData.run_id;
                        res = await fetch(`/api/test/status/${currentRunId}`);
                    } else {
                        // 没有运行记录，直接返回
                        return;
                    }
                }
                
                const data = await res.json();
                
                // 更新状态文本
                const statusEl = document.getElementById('status-text');
                statusEl.textContent = {
                    'queued': '队列中',
                    'running': '运行中',
                    'completed': '已完成',
                    'failed': '失败',
                    'stopped': '已停止',
                    'idle': '空闲'
                }[data.status] || data.status;
                
                statusEl.className = 'value status-' + data.status;
                
                // 更新统计
                document.getElementById('total-tests').textContent = data.total_tests || 0;
                document.getElementById('passed-tests').textContent = data.passed_tests || 0;
                document.getElementById('failed-tests').textContent = data.failed_tests || 0;
                
                // 更新进度
                document.getElementById('progress-fill').style.width = (data.progress || 0) + '%';
                
                // 更新当前测试
                if (data.current_test) {
                    document.getElementById('current-test').textContent = '当前: ' + data.current_test;
                }
                
                // 更新日志
                if (data.logs && data.logs.length > 0) {
                    const logsEl = document.getElementById('logs-container');
                    logsEl.innerHTML = data.logs.slice(-30).map(log => 
                        `<div class="log-line">${escapeHtml(log)}</div>`
                    ).join('');
                    logsEl.scrollTop = logsEl.scrollHeight;
                }
                
                // 如果测试完成，停止状态轮询，但持续检查报告生成
                if (['completed', 'failed', 'stopped'].includes(data.status)) {
                    clearInterval(statusInterval);
                    document.getElementById('btn-start-selected').disabled = false;
                    document.getElementById('btn-start-auto').disabled = false;
                    document.getElementById('btn-stop').disabled = true;
                    
                    // 测试完成后，立即刷新报告列表，然后持续检查（最多 20 秒）
                    if (!window.reportCheckInterval) {
                        loadReports(); // 立即刷新一次
                        
                        let checkCount = 0;
                        const maxChecks = 20; // 最多检查 20 次（约 20 秒）
                        
                        window.reportCheckInterval = setInterval(() => {
                            checkCount++;
                            loadReports();
                            
                            if (checkCount >= maxChecks) {
                                clearInterval(window.reportCheckInterval);
                                window.reportCheckInterval = null;
                            }
                        }, 1000); // 每秒检查一次
                    }
                }
            } catch (err) {
                console.error('更新状态失败:', err);
            }
        }
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        // 加载报告列表
        async function loadReports() {
            try {
                const active = vehicles.find(v => v.vehicle_id === activeVehicleId);
                const filterRobotId = active?.robot_id ? `?filter_robot_id=${encodeURIComponent(active.robot_id)}` : '';
                const res = await fetch(`/api/reports/list${filterRobotId}`);
                const data = await res.json();
                const container = document.getElementById('reports-list');

                if (!data.reports || data.reports.length === 0) {
                    container.innerHTML = '<p style="color: #666;">暂无测试报告</p>';
                    return;
                }
                
                container.innerHTML = data.reports.map(report => {
                    const statusText = {
                        'completed': '通过',
                        'failed': '失败',
                        'running': '运行中',
                        'stopped': '已停止',
                        'unknown': '未知'
                    }[report.status] || '未知';
                    
                    const statusClass = 'status-' + report.status;
                    
                    const date = new Date(report.created_time);
                    const timeStr = date.toLocaleString('zh-CN');
                    
                    const robotIdText = report.robot_id ? `🚗 车号: ${report.robot_id}` : '';
                    const runIdText = report.run_id && report.run_id > 0 ? `#${report.run_id}` : '';
                    
                    return `
                        <div class="report-item">
                            <div class="report-info">
                                <h3>测试报告 ${runIdText} ${robotIdText ? `<span style="color: #667eea;">${robotIdText}</span>` : ''} <span class="${statusClass}">[${statusText}]</span></h3>
                                <p>📅 生成时间: ${timeStr}</p>
                                <p>📁 路径: ${report.report_dir}</p>
                            </div>
                            <div class="report-stats">
                                <div class="report-stat">
                                    <div class="label">总计</div>
                                    <div class="value">${report.total_tests || 0}</div>
                                </div>
                                <div class="report-stat">
                                    <div class="label">通过</div>
                                    <div class="value" style="color: #27ae60;">${report.passed_tests || 0}</div>
                                </div>
                                <div class="report-stat">
                                    <div class="label">失败</div>
                                    <div class="value" style="color: #e74c3c;">${(report.failed_tests ?? 0)}</div>
                                </div>
                            </div>
                            <div class="report-actions">
                                <a href="${report.report_url}" target="_blank" class="btn-small">📊 查看报告</a>
                                ${report.failed_tests > 0 ? `<button onclick="rerunFailed('${report.report_dir}')" class="btn-small">🔁 补测失败</button>` : ''}
                                <button onclick="deleteReport('${report.report_dir}')" class="btn-small btn-delete">🗑️ 删除</button>
                            </div>
                        </div>
                    `;
                }).join('');
            } catch (err) {
                console.error('加载报告列表失败:', err);
                document.getElementById('reports-list').innerHTML = 
                    '<p style="color: #e74c3c;">加载失败，请刷新页面重试</p>';
            }
        }
        
        // 删除报告
        async function deleteReport(reportName) {
            if (!confirm(`确定要删除报告 ${reportName} 吗？此操作无法撤销。`)) {
                return;
            }
            
            try {
                const res = await fetch(`/api/reports/${reportName}`, {
                    method: 'DELETE'
                });
                
                const data = await res.json();
                
                if (res.ok) {
                    alert('报告删除成功！');
                    loadReports(); // 重新加载报告列表
                } else {
                    alert(`删除失败: ${data.detail || '未知错误'}`);
                }
            } catch (err) {
                console.error('删除报告失败:', err);
                alert('删除失败，请稍后重试');
            }
        }

        async function rerunFailed(reportName) {
            if (!confirm('只重跑失败用例并更新报告？')) return;
            try {
                const res = await fetch(`/api/reports/${reportName}/rerun_failed`, { method: 'POST' });
                const data = await res.json();
                if (res.ok) {
                    alert('已开始补测，稍后刷新报告');
                    currentRunId = data.run_id || 0;
                    if (statusInterval) clearInterval(statusInterval);
                    statusInterval = setInterval(updateStatus, 2000);
                } else {
                    alert(data.detail || '启动补测失败');
                }
            } catch (err) {
                alert('补测失败: ' + err.message);
            }
        }
        
        // 注意：报告列表刷新逻辑已集成到 updateStatus 中，无需单独处理
        
        // 加载配置
        async function loadConfig() {
        try {
            const res = await fetch('/api/config');
            const data = await res.json();
            
            document.getElementById('config-host').value = data.host || '';
            document.getElementById('config-robot-id').value = data.robot_id || '';
            document.getElementById('config-base-url').value = data.base_url || '';
            document.getElementById('config-ssh-username').value = data.ssh_username || '';
            document.getElementById('config-ssh-password').value = data.ssh_password || '';
        } catch (err) {
            console.error('加载配置失败:', err);
        }
        }

        document.getElementById('btn-add-vehicle').onclick = addOrUpdateVehicle;

        // 保存配置
        document.getElementById('btn-save-config').onclick = async () => {
            const host = document.getElementById('config-host').value.trim();
            const robotId = document.getElementById('config-robot-id').value.trim();
            const baseUrl = document.getElementById('config-base-url').value.trim();
            const sshUsername = document.getElementById('config-ssh-username').value.trim();
            const sshPassword = document.getElementById('config-ssh-password').value.trim();
            const statusEl = document.getElementById('config-save-status');
            
            if (!host || !robotId) {
                statusEl.textContent = '❌ 请填写Host和车号';
                statusEl.style.color = '#e74c3c';
                setTimeout(() => {
                    statusEl.textContent = '';
                }, 3000);
                return;
            }
            
            // 验证host格式（简单验证）
            const hostPattern = /^(\d{1,3}\.){3}\d{1,3}$/;
            if (!hostPattern.test(host)) {
                statusEl.textContent = '❌ Host格式不正确，应为IP地址';
                statusEl.style.color = '#e74c3c';
                setTimeout(() => {
                    statusEl.textContent = '';
                }, 3000);
                return;
            }
            
            try {
                statusEl.textContent = '💾 保存中...';
                statusEl.style.color = '#667eea';
                
                const res = await fetch('/api/config/save', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        host: host,
                        robot_id: robotId,
                        base_url: baseUrl || null,
                        ssh_username: sshUsername || null,
                        ssh_password: sshPassword || null
                    })
                });
                
                const data = await res.json();

                if (res.ok) {
                    statusEl.textContent = '✅ 配置保存成功！Base URL: ' + data.config.base_url;
                    statusEl.style.color = '#27ae60';
                    await loadVehicles();
                    setTimeout(() => {
                        statusEl.textContent = '';
                    }, 5000);
                } else {
                    statusEl.textContent = '❌ ' + (data.detail || '保存失败');
                    statusEl.style.color = '#e74c3c';
                    setTimeout(() => {
                        statusEl.textContent = '';
                    }, 3000);
                }
            } catch (err) {
                statusEl.textContent = '❌ 保存失败: ' + err.message;
                statusEl.style.color = '#e74c3c';
                setTimeout(() => {
                    statusEl.textContent = '';
                }, 3000);
            }
        };

        // 初始化
        loadVehicles();
        loadTests();

        // 定时刷新报告列表（每 5 秒），确保及时显示新生成的报告
        setInterval(loadReports, 5000);
    </script>
</body>
</html>
    """


if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("🚀 RGV 自动化测试 Web 控制台")
    print("=" * 60)
    print("📡 服务地址: http://localhost:8000")
    print("📚 API 文档: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=False,  # 关闭每次请求的访问日志
    )
