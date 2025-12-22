#!/usr/bin/env python
"""
RGV 自动化测试 CLI 入口
"""
import sys
import os
import time
import argparse
import subprocess
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from autotest.core.config import get_config, reload_config
from autotest.core.mysql import MySQLClient
from autotest.core.notifier import DingTalkNotifier


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="RGV 自动化测试系统 CLI")
    
    parser.add_argument(
        "--base-url",
        help="机器人基础 URL，如 http://10.12.12.45:9999"
    )
    parser.add_argument(
        "--robot-id",
        help="机器人 ID，如 0045"
    )
    parser.add_argument(
        "--config",
        default="configs/config.yaml",
        help="配置文件路径（默认: configs/config.yaml）"
    )
    parser.add_argument(
        "--plan",
        help="测试计划文件路径（YAML）"
    )
    parser.add_argument(
        "--tags",
        help="pytest 标签选择器，如 'motion or ota'"
    )
    parser.add_argument(
        "--markers",
        help="pytest marker 选择，如 'smoke'"
    )
    parser.add_argument(
        "--allure",
        action="store_true",
        default=True,
        help="生成 Allure 报告（默认开启）"
    )
    parser.add_argument(
        "--no-allure",
        action="store_true",
        help="不生成 Allure 报告"
    )
    parser.add_argument(
        "--notify",
        action="store_true",
        help="测试完成后发送钉钉通知"
    )
    parser.add_argument(
        "--output",
        default="reports/allure-results",
        help="Allure 结果输出目录（默认: reports/allure-results）"
    )
    
    return parser.parse_args()


def build_pytest_command(args):
    """构建 pytest 命令"""
    cmd = ["pytest", "-q"]
    
    # Allure 报告
    if args.allure and not args.no_allure:
        cmd.extend(["--alluredir", args.output])
    
    # 标签选择
    if args.tags:
        cmd.extend(["-k", args.tags])
    
    # Marker 选择
    if args.markers:
        cmd.extend(["-m", args.markers])
    
    # 测试目录
    cmd.append("tests/")
    
    return cmd


def run_tests(cmd):
    """运行测试"""
    logger.info(f"执行命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=False,
            text=True
        )
        return result.returncode
    except Exception as e:
        logger.error(f"测试执行失败: {e}")
        return 1


def generate_allure_report(results_dir: str, report_dir: str = "reports/allure-report"):
    """生成 Allure HTML 报告"""
    logger.info("生成 Allure HTML 报告...")
    
    try:
        # 尝试使用指定路径的 allure
        allure_cmd = "allure"
        
        # Windows 系统检查特定路径
        if os.name == 'nt':
            allure_path = r"D:\allure-2.35.1\bin\allure.bat"
            if os.path.exists(allure_path):
                allure_cmd = allure_path
                logger.info(f"使用 Allure: {allure_path}")
        
        cmd = [allure_cmd, "generate", results_dir, "-o", report_dir, "--clean"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"Allure 报告已生成: {report_dir}")
            return report_dir
        else:
            logger.error(f"Allure 报告生成失败: {result.stderr}")
            return None
    except FileNotFoundError:
        logger.warning("未找到 allure 命令，跳过报告生成")
        logger.warning("请安装 Allure: https://github.com/allure-framework/allure2/releases")
        return None
    except Exception as e:
        logger.error(f"生成 Allure 报告失败: {e}")
        return None


def parse_pytest_result(exit_code: int) -> dict:
    """解析 pytest 退出码"""
    # pytest 退出码：0=成功，1=失败，2=中断，3=内部错误，4=使用错误，5=无测试
    status_map = {
        0: "success",
        1: "failed",
        2: "interrupted",
        3: "internal_error",
        4: "usage_error",
        5: "no_tests"
    }
    
    status = status_map.get(exit_code, "unknown")
    return {
        "exit_code": exit_code,
        "status": status,
        "success": exit_code == 0
    }


def send_notification(config, result: dict, duration: float, report_path: str = ""):
    """发送测试完成通知"""
    notifier = DingTalkNotifier(config.dingtalk)
    
    # 这里简化处理，实际可以从 Allure JSON 中提取详细统计
    # 或从 MySQL 中查询
    if result["success"]:
        notifier.notify_test_complete(
            project="RGV AutoTest",
            robot_id=config.robot.robot_id,
            duration=duration,
            pass_rate=100.0,
            total=10,
            passed=10,
            failed=0,
            report_url=report_path
        )
    else:
        notifier.send_text(
            f"RGV 自动化测试执行完成\n"
            f"车号: {config.robot.robot_id}\n"
            f"状态: {result['status']}\n"
            f"耗时: {duration:.1f} 秒"
        )


def main():
    """主函数"""
    args = parse_args()
    
    # 设置环境变量（优先级高于配置文件）
    if args.base_url:
        os.environ["ROBOT_BASE_URL"] = args.base_url
    if args.robot_id:
        os.environ["ROBOT_ROBOT_ID"] = args.robot_id
    
    # 加载配置
    config = reload_config(args.config)
    
    logger.info("=" * 60)
    logger.info("RGV 自动化测试系统")
    logger.info("=" * 60)
    logger.info(f"机器人: {config.robot.robot_id}")
    logger.info(f"Base URL: {config.robot.base_url}")
    logger.info(f"配置文件: {args.config}")
    logger.info("=" * 60)
    
    # 构建 pytest 命令
    cmd = build_pytest_command(args)
    
    # 运行测试
    start_time = time.time()
    exit_code = run_tests(cmd)
    duration = time.time() - start_time
    
    # 解析结果
    result = parse_pytest_result(exit_code)
    
    logger.info("=" * 60)
    logger.info(f"测试执行完成")
    logger.info(f"状态: {result['status']}")
    logger.info(f"耗时: {duration:.1f} 秒")
    logger.info("=" * 60)
    
    # 生成 Allure 报告
    report_path = ""
    if args.allure and not args.no_allure:
        report_path = generate_allure_report(args.output)
        if report_path:
            logger.info(f"报告路径: {Path(report_path).absolute()}")
    
    # 发送通知
    if args.notify:
        send_notification(config, result, duration, report_path or "")
    
    # 返回退出码
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

