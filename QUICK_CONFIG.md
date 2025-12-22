# 快速配置指南

## 🎯 您的当前配置

根据您的环境，这是推荐的配置：

### 1. 编辑 `configs/config.yaml`

```yaml
robot:
  base_url: "http://10.12.13.89:9999"
  robot_id: "0089"

influxdb:
  enable: true
  url: "http://10.12.13.118:8086"
  v1_compat: true  # ✅ InfluxDB 1.8 必须为 true
  host: "10.12.13.118"
  port: 8086
  username: "admin"
  password: "11111"
  database: "rgv"
  # v2.x 的配置忽略（v1_compat=true 时不使用）
  org: "zk"
  token: "YOUR_TOKEN"
  bucket: "rgv"

mysql:
  enable: true
  host: "10.12.13.118"
  port: 3306
  user: "ss"
  password: "2CFXyJcU@Ks0"
  db: "autotest"

dingtalk:
  enable: false  # 暂时禁用，需要时再启用
  webhook: ""
  secret: ""

test:
  odom_tol_mm: 2
  calib_tol_mm: 3
  wait_move_sec: 2
  ping_target: "10.12.12.1"
  ping_count: 30
```

## ✅ 验证配置

### 步骤 1：测试 InfluxDB 连接

```bash
python scripts/test_influx.py
```

**如果连接失败**，先创建数据库：

```bash
influx
> CREATE DATABASE rgv
> exit
```

### 步骤 2：测试 MySQL 连接

```bash
# 连接测试
mysql -h 10.12.13.118 -u ss -p
# 输入密码: 2CFXyJcU@Ks0

# 在 MySQL 中
mysql> SHOW DATABASES;
mysql> USE autotest;
mysql> exit
```

### 步骤 3：创建 MySQL 表

```bash
# 方式 1：使用 SQL 脚本
mysql -h 10.12.13.118 -u ss -p < database/init_mysql.sql

# 方式 2：使用 Python 脚本
python database/create_tables.py
```

### 步骤 4：测试机器人连接

```bash
# 测试 API 连接
curl http://10.12.13.89:9999/api/v1/robots/0089/state

# 或使用测试脚本
python scripts/test_check.py
```

## 🚀 启动测试

### 方式 1：Web 界面（推荐）

```bash
# 1. 启动 Web 服务
python scripts/start_web.py

# 2. 打开浏览器
# http://localhost:8000

# 3. 点击"启动测试"
```

### 方式 2：命令行

```bash
# 运行急停+复位测试
pytest -v tests/test_motion_semiauto.py::TestSemiAutoMotion::test_emergency_stop
pytest -v tests/test_motion_semiauto.py::TestSemiAutoMotion::test_reset
```

## 🔧 常见问题修复

### 问题 1：Allure 环境错误

```
AttributeError: module 'allure' has no attribute 'environment'
```

**已修复** ✅ - 请停止服务并重启：

```bash
# Ctrl+C 停止
python scripts/start_web.py
```

### 问题 2：InfluxDB 404 错误

```
ERROR | Failed to write to InfluxDB: (404) Reason: Not Found
```

**已修复** ✅ - 配置中已设置 `v1_compat: true`，重启服务：

```bash
# Ctrl+C 停止
python scripts/start_web.py
```

### 问题 3：机器人 ID 不对

**已修复** ✅ - 配置中已更新为 `robot_id: "0089"`，重启服务即可。

### 问题 4：测试找不到

```
ERROR: file or directory not found: tests/test_motion_semiauto.py
```

**已修复** ✅ - 代码中已设置正确的工作目录，重启服务。

## 📋 配置清单

完成以下检查确保一切就绪：

- [ ] `configs/config.yaml` 已更新
  - [ ] robot_id 设置为 "0089"
  - [ ] base_url 设置为机器人地址
  - [ ] v1_compat 设置为 true（InfluxDB 1.8）
  
- [ ] InfluxDB 已配置
  - [ ] 服务运行中
  - [ ] 数据库 "rgv" 已创建
  - [ ] 用户名密码正确
  - [ ] 测试脚本通过
  
- [ ] MySQL 已配置
  - [ ] 服务运行中
  - [ ] 数据库 "autotest" 已创建
  - [ ] 表已创建
  - [ ] 连接测试通过
  
- [ ] 测试环境
  - [ ] pytest 已安装
  - [ ] 测试文件存在
  - [ ] conftest.py 已修复
  
- [ ] Web 服务
  - [ ] 可以访问 http://localhost:8000
  - [ ] 配置显示正确
  - [ ] 测试可以启动

## 🎉 全部完成后

```bash
# 启动 Web 控制台
python scripts/start_web.py

# 打开浏览器访问
# http://localhost:8000

# 开始测试！
```

## 📞 需要帮助？

1. **运行完整检查**
   ```bash
   python scripts/test_check.py
   ```

2. **查看详细文档**
   - [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - 故障排查
   - [CONFIG_GUIDE.md](CONFIG_GUIDE.md) - 配置指南
   - [WEB_GUIDE.md](WEB_GUIDE.md) - Web 使用指南

3. **查看日志**
   ```bash
   # Windows PowerShell
   Get-Content logs/*.log -Tail 100
   
   # Linux/Mac
   tail -f logs/*.log
   ```

---

**配置版本**: 1.0.1  
**最后更新**: 2025-10-29  
**适用环境**: InfluxDB 1.8 + MySQL 5.7+









