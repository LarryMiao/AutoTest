"""
负载循环测试
"""
import time

import pytest
import allure
from loguru import logger

from autotest.utils.timeouts import wait_seconds


@pytest.mark.load
class TestLoadCycle:
    """负载循环测试"""
    
    @allure.feature("负载测试")
    @allure.story("1.5T 循环")
    @allure.title("1.5T 顶升/换向/移动循环测试")
    def test_load_cycle(self, main_client, influx_writer, robot_id, notifier, config):
        """测试 1.5T 负载下的顶升/换向/移动循环"""
        # 循环次数
        cycle_count = 5
        
        # 统计数据
        success_count = 0
        fail_count = 0
        total_duration = 0.0
        
        with allure.step("切换到半自动模式"):
            main_client.set_mode_semi_auto()
            wait_seconds(1, "等待模式切换")
        
        for i in range(1, cycle_count + 1):
            with allure.step(f"第 {i}/{cycle_count} 次循环"):
                try:
                    start_time = time.time()
                    
                    # 1. 顶升
                    logger.info(f"循环 {i}: 顶升")
                    main_client.semi_lift_up()
                    wait_seconds(config.test.wait_move_sec, "等待顶升")
                    
                    # 2. 换向到子道
                    logger.info(f"循环 {i}: 换向到子道")
                    main_client.semi_switch_to_son()
                    wait_seconds(config.test.wait_move_sec, "等待换向")
                    main_client.wait_driving_stopped(timeout=30)
                    
                    # 3. 子道移动
                    logger.info(f"循环 {i}: 子道移动")
                    main_client.semi_son_move(x=500.0 + i * 100, y=300.0)
                    wait_seconds(config.test.wait_move_sec, "等待移动")
                    main_client.wait_driving_stopped(timeout=60)
                    
                    # 4. 换向到母道
                    logger.info(f"循环 {i}: 换向到母道")
                    main_client.semi_switch_to_mother()
                    wait_seconds(config.test.wait_move_sec, "等待换向")
                    main_client.wait_driving_stopped(timeout=30)
                    
                    # 5. 母道移动
                    logger.info(f"循环 {i}: 母道移动")
                    main_client.semi_mother_move(x=1000.0 + i * 100, y=500.0)
                    wait_seconds(config.test.wait_move_sec, "等待移动")
                    main_client.wait_driving_stopped(timeout=60)
                    
                    # 6. 下降
                    logger.info(f"循环 {i}: 下降")
                    main_client.semi_lift_down()
                    wait_seconds(config.test.wait_move_sec, "等待下降")
                    
                    # 计算耗时
                    duration = time.time() - start_time
                    total_duration += duration
                    success_count += 1
                    
                    logger.info(f"循环 {i} 完成，耗时: {duration:.2f} 秒")
                    allure.attach(
                        f"循环 {i} 成功\n耗时: {duration:.2f} 秒",
                        f"循环 {i} 结果",
                        allure.attachment_type.TEXT
                    )
                
                except Exception as e:
                    fail_count += 1
                    logger.error(f"循环 {i} 失败: {e}")
                    allure.attach(
                        f"循环 {i} 失败\n错误: {str(e)}",
                        f"循环 {i} 错误",
                        allure.attachment_type.TEXT
                    )
                    
                    # 发送钉钉通知
                    if config.dingtalk.enable:
                        notifier.notify_test_failure(
                            project="RGV AutoTest",
                            robot_id=robot_id,
                            case_name=f"负载循环测试 - 第{i}次",
                            error_msg=str(e)
                        )
        
        with allure.step("统计循环结果"):
            avg_duration = total_duration / success_count if success_count > 0 else 0
            fail_rate = (fail_count / cycle_count) * 100
            
            summary = f"""
循环总数: {cycle_count}
成功: {success_count}
失败: {fail_count}
失败率: {fail_rate:.1f}%
平均耗时: {avg_duration:.2f} 秒
总耗时: {total_duration:.2f} 秒
"""
            logger.info(f"循环测试结果:{summary}")
            allure.attach(summary, "循环测试汇总", allure.attachment_type.TEXT)
            
            # 断言失败率
            assert fail_rate < 10.0, f"失败率过高: {fail_rate:.1f}%"
        
        with allure.step("获取最终状态"):
            state = main_client.get_state()
            influx_writer.write_state(robot_id, state)









