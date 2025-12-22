# 数据库初始化说明

## 📊 表结构

本系统使用 **5 个 MySQL 表**：

### 核心表（必需）

1. **test_plan** - 测试计划表
   - 存储测试计划配置
   - 支持多个计划管理

2. **test_run** - 测试运行记录表
   - 记录每次测试执行
   - 包含状态、通过率、时长等

3. **test_case** - 测试用例记录表
   - 记录每个用例的执行结果
   - 包含错误信息、断言统计等

### 扩展表（可选）

4. **test_metrics** - 测试指标表
   - 存储性能、质量等指标
   - 用于趋势分析

5. **test_logs** - 测试日志表
   - 详细的执行日志
   - 可用于问题排查

## 🚀 快速初始化

### 方式 1：使用 SQL 脚本（推荐）

```bash
# 连接到 MySQL
mysql -h 10.12.13.118 -u ss -p

# 执行初始化脚本
source database/init_mysql.sql

# 或者直接执行
mysql -h 10.12.13.118 -u ss -p < database/init_mysql.sql
```

### 方式 2：自动创建（代码方式）

系统会在首次运行时自动创建表（见 `autotest/core/mysql.py`）：

```python
from autotest.core.config import get_config
from autotest.core.mysql import MySQLClient

config = get_config()
mysql = MySQLClient(config.mysql)
# 表会自动创建
```

### 方式 3：使用 Python 脚本

```bash
python database/create_tables.py
```

## 🔧 配置连接

编辑 `configs/config.yaml`:

```yaml
mysql:
  enable: true
  host: "10.12.13.118"
  port: 3306
  user: "ss"
  password: "2CFXyJcU@Ks0"
  db: "autotest"
```

## 📝 表结构详情

### test_plan（测试计划表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键，自增 |
| name | VARCHAR(255) | 计划名称 |
| robot_id | VARCHAR(50) | 机器人ID |
| created_at | DATETIME | 创建时间 |
| config_json | TEXT | 配置JSON |
| status | VARCHAR(20) | 状态 |

### test_run（测试运行记录表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键，自增 |
| plan_id | INT | 关联计划ID |
| robot_id | VARCHAR(50) | 机器人ID |
| start_ts | DATETIME | 开始时间 |
| end_ts | DATETIME | 结束时间 |
| status | VARCHAR(50) | 运行状态 |
| pass_rate | DECIMAL(5,2) | 通过率(%) |
| total_tests | INT | 总测试数 |
| passed_tests | INT | 通过数 |
| failed_tests | INT | 失败数 |
| duration_seconds | INT | 执行时长(秒) |
| allure_path | VARCHAR(500) | 报告路径 |

### test_case（测试用例记录表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键，自增 |
| run_id | INT | 关联运行ID |
| suite | VARCHAR(255) | 测试套件 |
| name | VARCHAR(255) | 用例名称 |
| status | VARCHAR(50) | 执行状态 |
| duration_ms | INT | 执行时长(毫秒) |
| error_summary | TEXT | 错误摘要 |
| category | VARCHAR(100) | 分类 |

## 🔍 常用查询

### 查询最近10次测试

```sql
SELECT 
    id, robot_id, status, pass_rate, 
    total_tests, passed_tests, failed_tests,
    start_ts, end_ts
FROM test_run 
ORDER BY start_ts DESC 
LIMIT 10;
```

### 查询某次运行的详细结果

```sql
SELECT 
    tr.id as run_id,
    tr.status as run_status,
    tr.pass_rate,
    tc.name as case_name,
    tc.status as case_status,
    tc.duration_ms
FROM test_run tr
LEFT JOIN test_case tc ON tr.id = tc.run_id
WHERE tr.id = 1;
```

### 统计通过率

```sql
SELECT 
    robot_id,
    COUNT(*) as total_runs,
    AVG(pass_rate) as avg_pass_rate,
    SUM(total_tests) as total_tests,
    SUM(passed_tests) as total_passed
FROM test_run 
WHERE status = 'completed'
GROUP BY robot_id;
```

### 查询失败率最高的用例

```sql
SELECT 
    name,
    COUNT(*) as run_count,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as fail_count,
    ROUND(SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as fail_rate
FROM test_case
GROUP BY name
HAVING run_count > 5
ORDER BY fail_rate DESC
LIMIT 10;
```

## 🧹 维护建议

### 1. 定期清理旧数据

```sql
-- 删除3个月前的数据
DELETE FROM test_run WHERE start_ts < DATE_SUB(NOW(), INTERVAL 3 MONTH);
```

### 2. 定期优化表

```sql
-- 分析表
ANALYZE TABLE test_plan, test_run, test_case;

-- 优化表
OPTIMIZE TABLE test_plan, test_run, test_case;
```

### 3. 备份数据

```bash
# 备份数据库
mysqldump -h 10.12.13.118 -u ss -p autotest > backup_$(date +%Y%m%d).sql

# 恢复数据库
mysql -h 10.12.13.118 -u ss -p autotest < backup_20251029.sql
```

## ⚠️ 注意事项

1. **字符集**: 使用 utf8mb4 支持中文和 Emoji
2. **存储引擎**: 使用 InnoDB 支持事务和外键
3. **索引**: 已为常用查询字段创建索引
4. **外键**: 设置了级联删除，删除 run 会同时删除相关 case
5. **默认值**: 使用了合理的默认值和时间戳

## 🔐 权限管理

### 创建专用用户

```sql
CREATE USER IF NOT EXISTS 'rgv_test'@'%' IDENTIFIED BY 'your_password';
GRANT SELECT, INSERT, UPDATE, DELETE ON autotest.* TO 'rgv_test'@'%';
FLUSH PRIVILEGES;
```

### 只读用户（用于查询报表）

```sql
CREATE USER IF NOT EXISTS 'rgv_readonly'@'%' IDENTIFIED BY 'readonly_password';
GRANT SELECT ON autotest.* TO 'rgv_readonly'@'%';
FLUSH PRIVILEGES;
```

## 📊 监控建议

```sql
-- 查看表大小
SELECT 
    table_name,
    ROUND(((data_length + index_length) / 1024 / 1024), 2) AS "Size (MB)",
    table_rows
FROM information_schema.TABLES
WHERE table_schema = 'autotest'
ORDER BY (data_length + index_length) DESC;

-- 查看索引使用情况
SHOW INDEX FROM test_run;
```

---

**创建日期**: 2025-10-29  
**数据库版本**: 1.0.0









