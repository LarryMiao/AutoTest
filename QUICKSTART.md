# 快速开始指南

## 5 分钟上手

### 1️⃣ 安装

```bash
# Linux/Mac
bash scripts/quickstart.sh

# Windows
scripts\quickstart.bat

# 或手动
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2️⃣ 配置

编辑 `configs/config.yaml`：

```yaml
robot:
  base_url: "http://10.12.13.45:9999"  # 改为你的机器人地址
  robot_id: "0045"                      # 改为你的机器人 ID
```

### 3️⃣ 运行

```bash
# 冒烟测试（推荐首次运行）
make test-smoke

# 查看报告
make allure
make allure-open
```

## 常用命令

### Makefile 方式（推荐）

```bash
make test-smoke      # 冒烟测试
make test-motion     # 运动控制测试
make test-version    # 版本检验测试
make test-network    # 网络质量测试
make test            # 所有测试
make allure          # 生成报告
make clean           # 清理
```

### CLI 方式

```bash
# 基本用法
python scripts/run_cli.py

# 自定义参数
python scripts/run_cli.py \
  --base-url http://10.12.13.45:9999 \
  --robot-id 0045 \
  --markers smoke \
  --notify

# 选择特定测试
python scripts/run_cli.py --tags "motion or version"
```

### Pytest 直接运行

```bash
# 所有测试
pytest -q --alluredir=reports/allure-results tests/

# 特定标记
pytest -q -m smoke tests/
pytest -q -m motion tests/

# 特定文件
pytest tests/test_motion_semiauto.py
```

## 环境变量覆盖

```bash
# 临时覆盖配置
export ROBOT_BASE_URL="http://192.168.1.100:9999"
export ROBOT_ROBOT_ID="0046"

# 运行测试
make test-smoke
```

## 测试标记

| 标记 | 说明 | 用例数 |
|------|------|--------|
| `smoke` | 冒烟测试（核心功能） | ~6 个 |
| `motion` | 运动控制 | ~11 个 |
| `wcs` | WCS 流程 | ~6 个 |
| `version` | 版本检验 | ~6 个 |
| `network` | 网络质量 | ~1 个 |
| `calibration` | 标定 | ~3 个 |
| `ota` | OTA 升级 | ~4 个 |
| `obstacle` | 避障 | ~6 个 |
| `load` | 负载循环 | ~1 个 |

## 报告查看

```bash
# 生成并打开 Allure 报告
make allure
make allure-open

# 或手动
allure generate reports/allure-results -o reports/allure-report --clean
allure open reports/allure-report
```

## 常见问题

**Q: 连接失败？**
```bash
# 检查网络
ping 10.12.13.45
telnet 10.12.13.45 9999

# 检查配置
cat configs/config.yaml | grep base_url
```

**Q: InfluxDB/MySQL 连接失败？**
```yaml
# 禁用不需要的服务
influxdb:
  enable: false
mysql:
  enable: false
```

**Q: Allure 命令不存在？**
```bash
# Mac
brew install allure

# 其他系统
# https://github.com/allure-framework/allure2/releases
```

**Q: 测试用例失败？**
1. 检查机器人状态（急停、错误等）
2. 调整坐标点（根据实际环境）
3. 增加超时时间（`config.yaml` 中的 `wait_move_sec`）

## 下一步

- 📖 阅读 [README.md](README.md) 了解详细功能
- 🏗️ 查看 [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) 了解架构
- 🔧 编辑 `configs/config.yaml` 调整参数
- ✍️ 在 `tests/` 添加自定义测试用例
- 🌐 启动 Web API: `python autotest/web/app.py`

## 联系与支持

遇到问题？
1. 查看日志：`logs/test_*.log`
2. 阅读文档：`README.md`
3. 提交 Issue（如果是 Git 仓库）

---

**版本**: 1.0.0  
**更新**: 2025-10-29

