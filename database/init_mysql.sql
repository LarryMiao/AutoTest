-- RGV 自动化测试系统 - MySQL 数据库初始化脚本
-- 数据库版本: 1.0.0
-- 创建日期: 2025-10-29

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS autotest DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE autotest;

-- =====================================================
-- 表1: test_plan (测试计划表)
-- =====================================================
CREATE TABLE IF NOT EXISTS test_plan (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '计划ID',
    name VARCHAR(255) NOT NULL COMMENT '计划名称',
    robot_id VARCHAR(50) NOT NULL COMMENT '机器人ID',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    config_json TEXT COMMENT '配置JSON',
    description TEXT COMMENT '计划描述',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态: active, archived',
    INDEX idx_robot_id (robot_id),
    INDEX idx_created_at (created_at),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='测试计划表';

-- =====================================================
-- 表2: test_run (测试运行记录表)
-- =====================================================
CREATE TABLE IF NOT EXISTS test_run (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '运行ID',
    plan_id INT COMMENT '关联的计划ID',
    robot_id VARCHAR(50) NOT NULL COMMENT '机器人ID',
    start_ts DATETIME NOT NULL COMMENT '开始时间',
    end_ts DATETIME COMMENT '结束时间',
    status VARCHAR(50) COMMENT '状态: running, completed, failed, stopped',
    pass_rate DECIMAL(5, 2) COMMENT '通过率(%)',
    total_tests INT DEFAULT 0 COMMENT '总测试数',
    passed_tests INT DEFAULT 0 COMMENT '通过测试数',
    failed_tests INT DEFAULT 0 COMMENT '失败测试数',
    skipped_tests INT DEFAULT 0 COMMENT '跳过测试数',
    duration_seconds INT COMMENT '执行时长(秒)',
    allure_path VARCHAR(500) COMMENT 'Allure报告路径',
    trigger_user VARCHAR(100) COMMENT '触发用户',
    trigger_mode VARCHAR(50) COMMENT '触发方式: web, cli, api',
    config_snapshot TEXT COMMENT '配置快照',
    error_summary TEXT COMMENT '错误摘要',
    INDEX idx_plan_id (plan_id),
    INDEX idx_robot_id (robot_id),
    INDEX idx_start_ts (start_ts),
    INDEX idx_status (status),
    FOREIGN KEY (plan_id) REFERENCES test_plan(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='测试运行记录表';

-- =====================================================
-- 表3: test_case (测试用例记录表)
-- =====================================================
CREATE TABLE IF NOT EXISTS test_case (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '用例记录ID',
    run_id INT NOT NULL COMMENT '关联的运行ID',
    suite VARCHAR(255) COMMENT '测试套件名称',
    name VARCHAR(255) NOT NULL COMMENT '用例名称',
    full_name VARCHAR(500) COMMENT '完整用例名称',
    status VARCHAR(50) COMMENT '状态: passed, failed, skipped, error',
    duration_ms INT COMMENT '执行时长(毫秒)',
    start_time DATETIME COMMENT '开始时间',
    end_time DATETIME COMMENT '结束时间',
    error_summary TEXT COMMENT '错误摘要',
    error_traceback TEXT COMMENT '错误堆栈',
    assertions_passed INT DEFAULT 0 COMMENT '通过的断言数',
    assertions_failed INT DEFAULT 0 COMMENT '失败的断言数',
    retry_count INT DEFAULT 0 COMMENT '重试次数',
    category VARCHAR(100) COMMENT '分类: motion, wcs, calibration等',
    tags VARCHAR(500) COMMENT '标签(逗号分隔)',
    INDEX idx_run_id (run_id),
    INDEX idx_status (status),
    INDEX idx_suite (suite),
    INDEX idx_category (category),
    FOREIGN KEY (run_id) REFERENCES test_run(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='测试用例记录表';

-- =====================================================
-- 表4: test_metrics (测试指标表 - 可选)
-- =====================================================
CREATE TABLE IF NOT EXISTS test_metrics (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '指标ID',
    run_id INT NOT NULL COMMENT '关联的运行ID',
    metric_name VARCHAR(100) NOT NULL COMMENT '指标名称',
    metric_value DECIMAL(10, 2) COMMENT '指标值',
    metric_unit VARCHAR(50) COMMENT '单位',
    metric_type VARCHAR(50) COMMENT '类型: performance, quality, reliability',
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
    INDEX idx_run_id (run_id),
    INDEX idx_metric_name (metric_name),
    INDEX idx_recorded_at (recorded_at),
    FOREIGN KEY (run_id) REFERENCES test_run(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='测试指标表';

-- =====================================================
-- 表5: test_logs (测试日志表 - 可选)
-- =====================================================
CREATE TABLE IF NOT EXISTS test_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',
    run_id INT NOT NULL COMMENT '关联的运行ID',
    case_id INT COMMENT '关联的用例ID',
    log_level VARCHAR(20) COMMENT '日志级别: DEBUG, INFO, WARNING, ERROR',
    log_message TEXT COMMENT '日志内容',
    log_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '日志时间',
    source VARCHAR(100) COMMENT '来源',
    INDEX idx_run_id (run_id),
    INDEX idx_case_id (case_id),
    INDEX idx_log_level (log_level),
    INDEX idx_log_time (log_time),
    FOREIGN KEY (run_id) REFERENCES test_run(id) ON DELETE CASCADE,
    FOREIGN KEY (case_id) REFERENCES test_case(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='测试日志表';

-- =====================================================
-- 插入示例数据（可选）
-- =====================================================

-- 示例测试计划
INSERT INTO test_plan (name, robot_id, description, config_json) VALUES
('急停+复位测试计划', '0054', '测试急停和复位功能', '{"tests": ["emergency_stop", "reset"]}'),
('完整功能测试计划', '0054', '运行所有测试用例', '{"tests": ["all"]}'),
('冒烟测试计划', '0054', '快速验证核心功能', '{"tests": ["smoke"]}');

-- =====================================================
-- 查询示例
-- =====================================================

-- 查询最近10次测试运行
-- SELECT * FROM test_run ORDER BY start_ts DESC LIMIT 10;

-- 查询某个机器人的测试历史
-- SELECT * FROM test_run WHERE robot_id = '0054' ORDER BY start_ts DESC;

-- 查询通过率统计
-- SELECT 
--     robot_id,
--     COUNT(*) as total_runs,
--     AVG(pass_rate) as avg_pass_rate,
--     SUM(total_tests) as total_tests,
--     SUM(passed_tests) as total_passed
-- FROM test_run 
-- WHERE status = 'completed'
-- GROUP BY robot_id;

-- 查询失败率最高的测试用例
-- SELECT 
--     name,
--     COUNT(*) as run_count,
--     SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as fail_count,
--     ROUND(SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as fail_rate
-- FROM test_case
-- GROUP BY name
-- HAVING run_count > 5
-- ORDER BY fail_rate DESC
-- LIMIT 10;

-- 查询某次运行的详细信息
-- SELECT 
--     tr.id as run_id,
--     tr.status,
--     tr.start_ts,
--     tr.end_ts,
--     tr.pass_rate,
--     tc.name as case_name,
--     tc.status as case_status,
--     tc.duration_ms
-- FROM test_run tr
-- LEFT JOIN test_case tc ON tr.id = tc.run_id
-- WHERE tr.id = 1;

-- =====================================================
-- 性能优化建议
-- =====================================================

-- 1. 定期清理旧数据（保留最近3个月）
-- DELETE FROM test_run WHERE start_ts < DATE_SUB(NOW(), INTERVAL 3 MONTH);

-- 2. 定期分析表以优化查询
-- ANALYZE TABLE test_plan, test_run, test_case;

-- 3. 定期优化表
-- OPTIMIZE TABLE test_plan, test_run, test_case;

-- =====================================================
-- 权限设置（根据实际情况调整）
-- =====================================================

-- 创建专用用户（如果需要）
-- CREATE USER IF NOT EXISTS 'rgv_test'@'%' IDENTIFIED BY 'your_password_here';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON autotest.* TO 'rgv_test'@'%';
-- FLUSH PRIVILEGES;

-- =====================================================
-- 完成
-- =====================================================

SELECT '✅ 数据库表创建成功！' AS result;
SELECT '📊 已创建 5 个表: test_plan, test_run, test_case, test_metrics, test_logs' AS info;
SELECT '📝 已插入 3 条示例测试计划' AS info;









