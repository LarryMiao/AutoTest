"""
Pytest 全局配置和 Fixture
"""
import sys
import os
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

import pytest
import allure
from loguru import logger

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from autotest.core.config import get_config
from autotest.clients.main_client import MainClient
from autotest.clients.wcs_client import RealWcsClient
from autotest.clients.ssh_client import SSHClient
from autotest.core.influx import InfluxWriter
from autotest.core.mysql import MySQLClient
from autotest.core.notifier import DingTalkNotifier
from autotest.utils.ping_monitor import PingMonitor

# 全局ping监控器（用于在session开始时启动）
_global_ping_monitor: Optional[PingMonitor] = None
_mysql_tracking = {
    "client": None,
    "plan_id": None,
    "run_id": None,
    "passed": 0,
    "failed": 0,
    "total": 0,
}


# 配置 loguru
logger.remove()
logger.add(
    sys.stderr,
    level="INFO",
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)
logger.add(
    "logs/test_{time}.log",
    rotation="1 day",
    retention="30 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
)


@pytest.fixture(scope="session")
def config():
    """获取配置"""
    return get_config()


@pytest.fixture(scope="session")
def main_client(config):
    """Main 客户端 fixture"""
    client = MainClient(
        base_url=config.robot.base_url,
        robot_id=config.robot.robot_id
    )
    yield client


@pytest.fixture(scope="session")
def wcs_client(config):
    """WCS 客户端 fixture（使用 RealWcsClient）"""
    client = RealWcsClient(
        host=config.wcs.host,
        port=config.wcs.port,
        username=config.wcs.username,
        password=config.wcs.password,
        robot_id=config.robot.robot_id,
        base_url=config.wcs.base_url
    )
    yield client


@pytest.fixture(scope="function", autouse=True)
def ensure_wcs_login(wcs_client):
    """每个测试开始前登录 WCS 以获取最新 token"""
    try:
        wcs_client.login()
    except Exception as e:
        logger.warning(f"WCS login failed before test: {e}")
    yield


@pytest.fixture(scope="session")
def ssh_client(config):
    """SSH 客户端 fixture"""
    client = SSHClient(config.ssh)
    # 不自动连接，由测试用例按需连接
    yield client


@pytest.fixture(scope="session")
def influx_writer(config):
    """InfluxDB 写入器 fixture"""
    writer = InfluxWriter(config.influxdb, project="rgv_autotest")
    yield writer
    writer.close()


@pytest.fixture(scope="session")
def mysql_client(config):
    """MySQL 客户端 fixture"""
    client = MySQLClient(config.mysql)
    yield client
    client.close()


@pytest.fixture(scope="session")
def notifier(config):
    """钉钉通知器 fixture"""
    return DingTalkNotifier(config.dingtalk)


@pytest.fixture(scope="function")
def robot_id(config):
    """机器人 ID"""
    return config.robot.robot_id


@pytest.fixture(scope="function")
def odom_tolerance(config):
    """里程计容差（毫米）"""
    return config.test.odom_tol_mm


@pytest.fixture(scope="function")
def calib_tolerance(config):
    """标定容差（毫米）"""
    return config.test.calib_tol_mm


@pytest.fixture(scope="session")
def ping_monitor(config):
    """
    Ping监控器fixture（session级别）
    
    在整个测试会话期间持续运行ping监控，每0.5秒ping一次配置中的IP地址。
    当WiFi信号测试用例被选中时，会在后台持续监控。
    """
    global _global_ping_monitor
    if _global_ping_monitor is None:
        # 服务器（本机）ping 目标：固定为小车 IP（解析 robot.base_url 的主机）
        from urllib.parse import urlparse
        parsed = urlparse(config.robot.base_url)
        target_ip = parsed.hostname or "127.0.0.1"

        _global_ping_monitor = PingMonitor(target_ip=target_ip, interval=0.5)
        _global_ping_monitor.start()
        logger.info(f"Ping监控器已启动（服务器本机执行ping），目标: {target_ip}")
    yield _global_ping_monitor
    # 不在fixture中停止，使用pytest_sessionfinish钩子统一停止


@pytest.fixture(scope="function", autouse=True)
def allure_environment(request):
    """添加 Allure 环境信息"""
    config = get_config()
    # Allure 环境信息通过 allure.dynamic 设置
    # 注意：allure.environment() 不存在，改用其他方式
    # 这里暂时移除，环境信息可通过 allure.step 或报告元数据添加
    pass


def pytest_configure(config):
    """Pytest 配置钩子"""
    # 添加自定义标记
    config.addinivalue_line("markers", "motion: 运动控制测试")
    config.addinivalue_line("markers", "wcs: WCS 流程测试")
    config.addinivalue_line("markers", "calibration: 标定测试")
    config.addinivalue_line("markers", "ota: OTA 升级测试")
    config.addinivalue_line("markers", "obstacle: 避障测试")
    config.addinivalue_line("markers", "version: 版本检验测试")
    config.addinivalue_line("markers", "network: 网络质量测试")
    config.addinivalue_line("markers", "load: 负载循环测试")
    config.addinivalue_line("markers", "smoke: 冒烟测试")
    config.addinivalue_line("markers", "production: 生产自动化测试")


def _start_mysql_run():
    """初始化 MySQL 记录，创建 plan 和 run"""
    config = get_config()
    if not config.mysql.enable:
        return
    try:
        client = MySQLClient(config.mysql)
        plan_id = client.create_plan(
            name=f"pytest_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            robot_id=config.robot.robot_id,
            config={"robot_id": config.robot.robot_id}
        )
        run_id = client.create_run(plan_id=plan_id)
        _mysql_tracking.update({
            "client": client,
            "plan_id": plan_id,
            "run_id": run_id,
            "passed": 0,
            "failed": 0,
            "total": 0,
        })
        logger.info(f"MySQL 记录启动: plan_id={plan_id}, run_id={run_id}")
    except Exception as e:
        logger.error(f"初始化 MySQL 记录失败: {e}")


def pytest_sessionstart(session):
    """测试会话开始时启动 MySQL 记录"""
    _start_mysql_run()


def pytest_collection_modifyitems(config, items):
    """
    测试用例收集后的钩子
    
    检查是否有WiFi测试用例，如果有则提前启动ping监控
    """
    global _global_ping_monitor
    
    # 检查是否有WiFi测试用例
    has_wifi_test = any(
        "test_wifi" in str(item.nodeid) or "TestWiFi" in str(item.nodeid)
        for item in items
    )
    
    if has_wifi_test and _global_ping_monitor is None:
        # 提前启动ping监控（服务器本机执行），目标固定为小车IP
        app_config = get_config()
        from urllib.parse import urlparse
        parsed = urlparse(app_config.robot.base_url)
        target_ip = parsed.hostname or "127.0.0.1"

        _global_ping_monitor = PingMonitor(
            target_ip=target_ip,
            interval=0.5
        )
        _global_ping_monitor.start()
        logger.info(f"检测到WiFi测试用例，已提前启动Ping监控器（服务器本机），目标: {target_ip}")


def pytest_sessionfinish(session, exitstatus):
    """测试会话结束时的钩子，停止ping监控"""
    global _global_ping_monitor
    if _global_ping_monitor is not None:
        _global_ping_monitor.stop()
        _global_ping_monitor = None
        logger.info("测试会话结束，Ping监控器已停止")

    # 更新 MySQL run 状态并关闭连接
    client = _mysql_tracking.get("client")
    run_id = _mysql_tracking.get("run_id")
    if client and run_id:
        total = _mysql_tracking.get("total", 0)
        failed = _mysql_tracking.get("failed", 0)
        passed = _mysql_tracking.get("passed", 0)
        status = "passed" if failed == 0 else "failed"
        pass_rate = (passed / total * 100) if total > 0 else 0.0
        try:
            client.update_run(
                run_id=run_id,
                status=status,
                pass_rate=pass_rate,
                allure_path=""
            )
            logger.info(f"MySQL run 更新完成: run_id={run_id}, status={status}, pass_rate={pass_rate:.2f}%")
        except Exception as e:
            logger.error(f"更新 MySQL run 失败: {e}")
        finally:
            client.close()


@pytest.hookimpl(trylast=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    测试用例执行钩子，用于记录失败信息
    并修改Allure结果文件的状态（将broken改为failed）
    """
    outcome = yield
    report = outcome.get_result()
    
    # 只处理测试执行阶段（call）
    if report.when == "call":
        # 注意：broken状态会在报告生成后统一修改为failed（见app.py）
        # 这里只处理其他逻辑（InfluxDB、钉钉通知等）
        
        # 获取配置
        config = get_config()
        
        # 记录到 InfluxDB
        if config.influxdb.enable:
            try:
                influx = InfluxWriter(config.influxdb, project="rgv_autotest")
                suite = item.parent.name if item.parent else "unknown"
                case = item.name
                status = "pass" if report.passed else "fail"
                detail = str(report.longrepr) if report.failed else ""
                
                influx.write_assert(
                    car_id=config.robot.robot_id,
                    suite=suite,
                    case=case,
                    status=status,
                    detail=detail[:500]  # 限制长度
                )
                influx.close()
            except Exception as e:
                logger.error(f"Failed to write assert to InfluxDB: {e}")
        
        # 失败时发送钉钉通知
        if report.failed and config.dingtalk.enable:
            try:
                notifier = DingTalkNotifier(config.dingtalk)
                error_msg = str(report.longrepr)[:500] if report.longrepr else "Unknown error"
                
                notifier.notify_test_failure(
                    project="RGV AutoTest",
                    robot_id=config.robot.robot_id,
                    case_name=item.name,
                    error_msg=error_msg
                )
            except Exception as e:
                logger.error(f"Failed to send DingTalk notification: {e}")

        # 记录到 MySQL
        client = _mysql_tracking.get("client")
        run_id = _mysql_tracking.get("run_id")
        if client and run_id:
            try:
                suite = item.parent.name if item.parent else "unknown"
                case = item.name
                status = "pass" if report.passed else "fail"
                duration_ms = int(report.duration * 1000) if hasattr(report, "duration") else 0
                error_summary = str(report.longrepr)[:500] if report.failed else ""
                client.create_case(
                    run_id=run_id,
                    suite=suite,
                    name=case,
                    status=status,
                    duration_ms=duration_ms,
                    error_summary=error_summary
                )
                _mysql_tracking["total"] = _mysql_tracking.get("total", 0) + 1
                if report.passed:
                    _mysql_tracking["passed"] = _mysql_tracking.get("passed", 0) + 1
                else:
                    _mysql_tracking["failed"] = _mysql_tracking.get("failed", 0) + 1
            except Exception as e:
                logger.error(f"写入 MySQL 用例记录失败: {e}")
