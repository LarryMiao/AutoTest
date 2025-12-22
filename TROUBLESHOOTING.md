# 故障排查指南

## 🐛 常见问题及解决方案

### 1. Windows 编码问题（已修复）

**问题表现：**
```
'gbk' codec can't decode byte 0xaa in position 39: illegal multibyte sequence
```

**原因：**
Windows 系统默认使用 GBK 编码，但 pytest 输出使用 UTF-8。

**解决方案：**
已在代码中修复，如遇到此问题，请：

1. **重启 Web 服务**
   ```bash
   # 停止当前服务 (Ctrl+C)
   # 重新启动
   python scripts/start_web.py
   ```

2. **手动设置环境变量（临时方案）**
   ```bash
   # PowerShell
   $env:PYTHONIOENCODING="utf-8"
   python scripts/start_web.py
   
   # CMD
   set PYTHONIOENCODING=utf-8
   python scripts/start_web.py
   ```

### 2. Web 服务无法启动

**问题：端口 8000 被占用**

```
ERROR: [Errno 10048] error while attempting to bind on address ('0.0.0.0', 8000)
```

**解决方案：**

1. **查找占用进程**
   ```bash
   # Windows
   netstat -ano | findstr :8000
   
   # 结束进程
   taskkill /PID <进程ID> /F
   ```

2. **使用其他端口**
   ```bash
   uvicorn autotest.web.app:app --host 0.0.0.0 --port 8001
   ```

### 3. 测试无法运行

**问题：点击启动后无反应或报错**

**问题 A：找不到测试用例**

```
ERROR: file or directory not found: tests/test_motion_semiauto.py::TestSemiAutoMotion::test_emergency_stop
collected 0 items
```

**原因**: pytest 工作目录不正确

**解决方案**: 已在代码中修复（v1.0.1+），如仍遇到问题：

1. **重启 Web 服务**
   ```bash
   # Ctrl+C 停止
   python scripts/start_web.py
   ```

2. **手动验证测试**
   ```bash
   # 在项目根目录运行
   pytest --collect-only tests/test_motion_semiauto.py
   
   # 应该看到 test_emergency_stop 和 test_reset
   ```

3. **使用检查脚本**
   ```bash
   python scripts/test_check.py
   ```

**问题 B：pytest 未安装或路径问题**

```bash
# 确认 pytest 可用
pytest --version

# 重新安装
pip install pytest --upgrade
```

**问题 C：虚拟环境未激活**

```bash
# 激活虚拟环境
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

**问题 D：权限问题**

```bash
# 以管理员身份运行
# 或检查项目目录权限
```

### 4. 数据库连接失败

**问题表现：**
```
Failed to connect to MySQL: Can't connect to MySQL server
```

**解决方案：**

1. **检查 MySQL 服务是否运行**
   ```bash
   # Windows
   net start mysql
   
   # Linux
   sudo systemctl status mysql
   ```

2. **检查连接参数**
   ```yaml
   # configs/config.yaml
   mysql:
     enable: true
     host: "10.12.13.118"  # 检查IP是否正确
     port: 3306
     user: "ss"
     password: "2CFXyJcU@Ks0"  # 检查密码
     db: "autotest"
   ```

3. **测试连接**
   ```bash
   mysql -h 10.12.13.118 -u ss -p
   # 输入密码后应能成功连接
   ```

4. **临时禁用 MySQL**
   ```yaml
   mysql:
     enable: false  # 暂时禁用
   ```

### 5. InfluxDB 写入失败

**问题 A：InfluxDB 1.8 版本报错 404**

```
ERROR | Failed to write assert to InfluxDB: (404) Reason: Not Found
```

**原因**: 使用了 InfluxDB 1.8，但配置为 2.x 模式

**解决方案**: 设置 v1 兼容模式

```yaml
influxdb:
  enable: true
  url: "http://10.12.13.118:8086"
  v1_compat: true  # ✅ InfluxDB 1.8 必须设置为 true
  host: "10.12.13.118"
  port: 8086
  username: "admin"     # v1.x 使用用户名密码
  password: "11111"
  database: "rgv"       # v1.x 使用 database，不是 bucket
```

**验证连接**:
```bash
# 测试 InfluxDB 连接
python scripts/test_influx.py

# 手动测试
curl -G 'http://10.12.13.118:8086/query' \
  --data-urlencode "q=SHOW DATABASES" \
  -u admin:11111
```

**创建数据库**（如果不存在）:
```bash
influx
> CREATE DATABASE rgv
> SHOW DATABASES
> exit
```

**问题 B：InfluxDB 2.x 配置**

```yaml
influxdb:
  enable: true
  url: "http://10.12.13.118:8086"
  v1_compat: false  # InfluxDB 2.x 设置为 false
  org: "zk"
  token: "YOUR_TOKEN"
  bucket: "rgv"
```

**问题 C：服务未运行**

1. **检查 InfluxDB 服务**
   ```bash
   # InfluxDB 1.8
   curl http://10.12.13.118:8086/ping
   
   # InfluxDB 2.x
   curl http://10.12.13.118:8086/health
   ```

2. **启动服务**
   ```bash
   # Linux
   sudo systemctl start influxdb
   
   # Docker
   docker start influxdb
   ```

3. **临时禁用 InfluxDB**
   ```yaml
   influxdb:
     enable: false
   ```

### 6. 机器人连接失败

**问题表现：**
```
Control request failed: Connection refused
```

**解决方案：**

1. **检查机器人地址**
   ```bash
   # 测试连接
   curl http://10.12.13.54:9999/api/v1/robots/0054/state
   ```

2. **检查网络**
   ```bash
   ping 10.12.13.54
   telnet 10.12.13.54 9999
   ```

3. **更新配置**
   ```yaml
   robot:
     base_url: "http://10.12.13.54:9999"
     robot_id: "0054"
   ```

### 7. Allure 报告未生成

**问题表现：**
- 测试完成但没有报告
- 报告生成失败

**解决方案：**

1. **安装 Allure**
   ```bash
   # Windows (需要 Java)
   # 从 https://github.com/allure-framework/allure2/releases 下载
   # 配置环境变量
   
   # Mac
   brew install allure
   
   # 验证安装
   allure --version
   ```

2. **手动生成报告**
   ```bash
   allure generate reports/allure-results -o reports/allure-report --clean
   ```

3. **禁用 Allure**
   - 在 Web 界面取消勾选"生成 Allure 报告"
   - 或在启动时不传 `enable_allure`

### 8. 日志乱码

**问题：Web 界面或日志文件显示乱码**

**解决方案：**

1. **设置控制台编码**
   ```bash
   # PowerShell
   [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
   
   # CMD
   chcp 65001
   ```

2. **浏览器设置**
   - 确保浏览器编码设置为 UTF-8
   - F12 -> Console 查看是否有错误

### 9. 测试用例未显示

**问题：Web 界面上只显示部分测试**

**原因：**
其他测试被注释了

**解决方案：**

1. **取消注释测试**
   ```python
   # 编辑 tests/test_motion_semiauto.py
   # 删除测试前的 # 符号
   
   # 注释状态
   # def test_xxx(...):
   #     pass
   
   # 取消注释
   def test_xxx(...):
       pass
   ```

2. **更新 Web 可用测试列表**
   - 编辑 `autotest/web/app.py`
   - 在 `get_available_tests()` 中添加测试

### 10. 性能问题

**问题：测试运行缓慢或 Web 界面卡顿**

**解决方案：**

1. **减少日志输出**
   ```python
   # conftest.py
   logger.add(..., level="INFO")  # 改为 INFO 或 WARNING
   ```

2. **清理旧数据**
   ```sql
   -- MySQL
   DELETE FROM test_run WHERE start_ts < DATE_SUB(NOW(), INTERVAL 1 MONTH);
   
   -- 清理日志
   rm logs/*.log
   ```

3. **优化数据库**
   ```sql
   OPTIMIZE TABLE test_plan, test_run, test_case;
   ```

## 🔍 调试技巧

### 查看详细日志

```bash
# 查看最新日志
Get-Content logs/test_*.log -Tail 100  # PowerShell
tail -f logs/test_*.log  # Linux/Mac
```

### 查看进程

```bash
# Windows
tasklist | findstr python

# Linux/Mac
ps aux | grep python
```

### 查看网络连接

```bash
# Windows
netstat -ano | findstr :8000
netstat -ano | findstr :9999

# Linux/Mac
lsof -i :8000
lsof -i :9999
```

### 测试 API

```bash
# 测试配置
curl http://localhost:8000/api/config

# 测试可用测试列表
curl http://localhost:8000/api/tests/available

# 测试当前状态
curl http://localhost:8000/api/test/status
```

## 📞 获取帮助

### 查看文档

- [README.md](README.md) - 完整功能文档
- [WEB_QUICKSTART.md](WEB_QUICKSTART.md) - Web 快速开始
- [WEB_GUIDE.md](WEB_GUIDE.md) - Web 详细指南
- [database/README.md](database/README.md) - 数据库文档

### 查看 API 文档

访问 http://localhost:8000/docs 查看自动生成的 API 文档

### 检查配置

```bash
# 查看当前配置
cat configs/config.yaml  # Linux/Mac
type configs\config.yaml  # Windows
```

### 联系支持

如果以上方案都无法解决问题：

1. 收集错误信息（日志、截图）
2. 记录复现步骤
3. 检查环境信息（Python 版本、操作系统等）

## 🛠️ 紧急恢复

### 完全重置

```bash
# 1. 停止所有服务
# Ctrl+C 或 taskkill /F /IM python.exe

# 2. 清理临时文件
make clean

# 3. 重新安装依赖
pip install -r requirements.txt --upgrade

# 4. 重启服务
make web
```

### 恢复默认配置

```bash
# 备份当前配置
cp configs/config.yaml configs/config.yaml.bak

# 恢复示例配置
# 编辑 configs/config.yaml 使用默认值
```

---

**最后更新**: 2025-10-29  
**适用版本**: 1.0.0

