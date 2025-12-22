"""
WiFi信号测试
"""
import pytest
import allure
from loguru import logger

from autotest.utils.ping_monitor import PingMonitor


@pytest.mark.network
@pytest.mark.smoke
class TestWiFi:
    """WiFi信号测试"""
    
    @allure.feature("WiFi信号")
    @allure.story("信号质量监控")
    @allure.title("WiFi信号质量监控（持续监控）")
    def test_wifi_signal(self, config, ping_monitor):
        """
        WiFi信号质量监控测试
        
        该测试用例在整个测试会话期间持续运行ping监控，
        收集所有ping结果并输出平均延时。
        本测试用例默认通过。
        """
        with allure.step("获取ping监控统计信息"):
            stats = ping_monitor.get_statistics()
            
            logger.info(f"WiFi信号监控统计:")
            logger.info(f"  总ping次数: {stats['total_count']}")
            logger.info(f"  成功次数: {stats['success_count']}")
            logger.info(f"  失败次数: {stats['fail_count']}")
            logger.info(f"  成功率: {stats['success_rate']:.2f}%")
            logger.info(f"  平均延时: {stats['avg_latency_ms']:.2f} ms")
            logger.info(f"  最小延时: {stats['min_latency_ms']:.2f} ms")
            logger.info(f"  最大延时: {stats['max_latency_ms']:.2f} ms")
            
            # 生成统计报告
            report_text = f"""WiFi信号监控统计报告
目标IP: {getattr(ping_monitor, 'target_ip', config.test.ping_target)}
监控间隔: 0.5秒

总ping次数: {stats['total_count']}
成功次数: {stats['success_count']}
失败次数: {stats['fail_count']}
成功率: {stats['success_rate']:.2f}%

延迟统计:
  平均延时: {stats['avg_latency_ms']:.2f} ms
  最小延时: {stats['min_latency_ms']:.2f} ms
  最大延时: {stats['max_latency_ms']:.2f} ms
"""
            
            allure.attach(report_text, "WiFi信号监控统计", allure.attachment_type.TEXT)
            
            # 如果有延迟数据，输出详细信息
            if stats['latencies']:
                latency_details = "\n".join([f"{i+1}. {lat:.2f} ms" for i, lat in enumerate(stats['latencies'][-100:])])  # 只显示最近100个
                if len(stats['latencies']) > 100:
                    latency_details = f"(最近100个结果，共{len(stats['latencies'])}个)\n" + latency_details
                allure.attach(latency_details, "延迟详情", allure.attachment_type.TEXT)
        
        # 测试用例默认通过（不添加任何断言）
        # 如果监控过程中出现问题，已经在日志中记录，但不影响测试结果
        logger.info("WiFi信号测试完成（默认通过）")

