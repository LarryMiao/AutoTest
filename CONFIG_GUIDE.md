# 配置指南

## 📝 两种配置方式

### 方式 1：修改配置文件（推荐）

编辑 `configs/config.yaml`：

```yaml
robot:
  base_url: "http://10.12.13.89:9999"  # 改为您的机器人地址
  robot_id: "0089"                      # 改为您的机器人ID
```

**修改后需要重启 Web 服务：**
```bash
# Ctrl+C 停止服务
python scripts/start_web.py
```

### 方式 2：使用环境变量（临时覆盖）

**Windows (PowerShell):**
```powershell
$env:ROBOT_BASE_URL = "http://10.12.13.89:9999"
$env:ROBOT_ROBOT_ID = "0089"
python scripts/start_web.py
```

**Windows (CMD):**
```cmd
set ROBOT_BASE_URL=http://10.12.13.89:9999
set ROBOT_ROBOT_ID=0089
python scripts/start_web.py
```

**Linux/Mac:**
```bash
export ROBOT_BASE_URL="http://10.12.13.89:9999"
export ROBOT_ROBOT_ID="0089"
python scripts/start_web.py
```

## 🔄 配置优先级

**环境变量 > YAML 配置 > 默认值**

示例：
1. YAML 中设置 `robot_id: "0054"`
2. 环境变量设置 `ROBOT_ROBOT_ID=0089`
3. **最终使用**: `0089` （环境变量优先）

## 🚀 快速切换机器人

### 创建环境配置文件

**Windows:**
```batch
# 复制示例文件
copy configs\env_example.bat configs\env_89.bat

# 编辑 env_89.bat，设置机器人89的参数
# 然后使用
call configs\env_89.bat
python scripts/start_web.py
```

**Linux/Mac:**
```bash
# 复制示例文件
cp configs/env_example.sh configs/env_89.sh

# 编辑 env_89.sh，设置机器人89的参数
# 然后使用
source configs/env_89.sh
python scripts/start_web.py
```

## 📋 完整配置说明

### robot（机器人配置）

```yaml
robot:
  base_url: "http://10.12.13.89:9999"  # Main 节点地址
  robot_id: "0089"                      # 机器人ID（4位数字）
```

环境变量：
- `ROBOT_BASE_URL`
- `ROBOT_ROBOT_ID`

### influxdb（时序数据库）

```yaml
influxdb:
  enable: true                          # 是否启用
  url: "http://10.12.13.118:8086"      # InfluxDB 地址
  org: "zk"                            # 组织名
  token: "YOUR_TOKEN"                  # 访问令牌
  bucket: "rgv"                        # 数据桶
```

环境变量：
- `INFLUXDB_ENABLE`
- `INFLUXDB_URL`
- `INFLUXDB_TOKEN`

### mysql（关系数据库）

```yaml
mysql:
  enable: true                         # 是否启用
  host: "10.12.13.118"                # MySQL 服务器
  port: 3306                          # 端口
  user: "ss"                          # 用户名
  password: "2CFXyJcU@Ks0"            # 密码
  db: "autotest"                      # 数据库名
```

环境变量：
- `MYSQL_ENABLE`
- `MYSQL_HOST`
- `MYSQL_USER`
- `MYSQL_PASSWORD`

### dingtalk（钉钉通知）

```yaml
dingtalk:
  enable: false                        # 是否启用
  webhook: "https://..."               # Webhook 地址
  secret: ""                           # 签名密钥（可选）
```

环境变量：
- `DINGTALK_ENABLE`
- `DINGTALK_WEBHOOK`

### test（测试参数）

```yaml
test:
  odom_tol_mm: 2                      # 里程计容差（毫米）
  calib_tol_mm: 3                     # 标定容差（毫米）
  wait_move_sec: 2                    # 移动后等待时间（秒）
  ping_target: "10.12.12.1"          # Ping 目标
  ping_count: 30                      # Ping 次数
```

环境变量：
- `TEST_ODOM_TOL_MM`
- `TEST_WAIT_MOVE_SEC`

## 🔍 验证配置

### 方式 1：通过 Web API

访问: http://localhost:8000/api/config

```json
{
  "base_url": "http://10.12.13.89:9999",
  "robot_id": "0089",
  "influxdb_enabled": true,
  "mysql_enabled": true
}
```

### 方式 2：通过 Python

```python
from autotest.core.config import get_config

config = get_config()
print(f"机器人: {config.robot.robot_id}")
print(f"地址: {config.robot.base_url}")
```

### 方式 3：运行检查脚本

```bash
python scripts/test_check.py
```

## 💡 常见场景

### 场景 1：测试不同的机器人

**机器人 54:**
```yaml
robot:
  base_url: "http://10.12.13.54:9999"
  robot_id: "0054"
```

**机器人 89:**
```yaml
robot:
  base_url: "http://10.12.13.89:9999"
  robot_id: "0089"
```

### 场景 2：开发环境 vs 生产环境

**开发环境（config.dev.yaml）:**
```yaml
robot:
  base_url: "http://localhost:9999"
influxdb:
  enable: false
mysql:
  enable: false
```

**生产环境（config.yaml）:**
```yaml
robot:
  base_url: "http://10.12.13.89:9999"
influxdb:
  enable: true
mysql:
  enable: true
```

使用：
```bash
# 开发
python scripts/start_web.py --config configs/config.dev.yaml

# 生产
python scripts/start_web.py --config configs/config.yaml
```

### 场景 3：临时禁用某些功能

```bash
# 禁用 InfluxDB 和钉钉通知
export INFLUXDB_ENABLE=false
export DINGTALK_ENABLE=false
python scripts/start_web.py
```

## ⚠️ 注意事项

1. **修改 YAML 后必须重启服务**
2. **环境变量在终端关闭后失效**
3. **密码等敏感信息不要提交到 Git**
4. **建议创建 `.gitignore` 忽略 `configs/env.sh` 等本地配置**

## 🔒 安全建议

```bash
# 将敏感配置加入 .gitignore
echo "configs/env.sh" >> .gitignore
echo "configs/env.bat" >> .gitignore
echo "configs/config.local.yaml" >> .gitignore
```

---

**最后更新**: 2025-10-29









