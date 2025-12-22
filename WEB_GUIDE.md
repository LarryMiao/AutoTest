# Web 控制台使用指南

## 🌐 功能说明

Web 控制台提供以下功能：
1. ✅ **可视化选择测试用例** - 勾选要运行的测试
2. ▶️ **一键启动/停止测试** - 无需命令行
3. 📊 **实时查看运行状态** - 进度、通过率、当前测试
4. 📝 **实时日志输出** - 查看测试执行详情
5. 📈 **测试历史记录** - 查看过往测试结果

## 🚀 快速启动

### 方式 1：使用启动脚本（推荐）

**Windows:**
```bash
scripts\start_web.bat
```

**Linux/Mac:**
```bash
bash scripts/start_web.sh
```

### 方式 2：直接运行

```bash
# 激活虚拟环境
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 启动 Web 服务
python scripts/start_web.py
```

### 方式 3：使用 uvicorn

```bash
uvicorn autotest.web.app:app --host 0.0.0.0 --port 8000
```

## 📱 访问界面

启动成功后，在浏览器中打开：

- **Web 控制台**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs (自动生成的 Swagger UI)

## 🎮 使用步骤

### 1. 选择测试用例

在"选择测试用例"区域：
- ✅ **已启用的测试**（绿色边框）可以点击选中
- ⚪ **未启用的测试**（灰色）需要先取消代码中的注释

默认启用的测试：
- ✅ 急停测试
- ✅ 复位测试

### 2. 启动测试

1. 至少选择一个测试用例（已默认选中急停+复位）
2. 点击 **"▶️ 启动测试"** 按钮
3. 测试开始后，按钮变为不可用

### 3. 查看运行状态

**状态区域显示：**
- 🔵 **状态**: 队列中 / 运行中 / 已完成 / 失败 / 已停止
- 📊 **总计**: 总测试数
- ✅ **通过**: 通过的测试数
- ❌ **失败**: 失败的测试数
- 📈 **进度条**: 实时进度百分比
- 📝 **当前测试**: 正在执行的测试名称

**实时日志：**
- 黑色控制台样式
- 自动滚动到最新日志
- 显示最近 30 条日志

### 4. 停止测试（可选）

如果需要中途停止：
- 点击 **"⏹️ 停止测试"** 按钮
- 测试进程将被终止

### 5. 查看报告

测试完成后，如果启用了 Allure：
- 报告自动生成到 `reports/allure-report/`
- 可以通过 API 获取报告路径

## 📡 API 端点

Web 控制台提供以下 REST API：

### 配置相关
- `GET /api/config` - 获取当前配置
- `GET /api/tests/available` - 获取可用测试列表

### 测试控制
- `POST /api/test/start` - 启动测试
- `POST /api/test/stop` - 停止测试

### 状态查询
- `GET /api/test/status` - 获取当前测试状态
- `GET /api/test/status/{run_id}` - 获取指定运行的状态
- `GET /api/test/logs/{run_id}` - 获取测试日志
- `GET /api/test/history` - 获取测试历史

### 报告
- `GET /api/report/allure` - 获取 Allure 报告信息

## 🔧 配置测试用例

### 启用已注释的测试

1. 打开 `tests/test_motion_semiauto.py`
2. 找到被注释的测试（以 `#` 开头）
3. 删除注释符号 `#`
4. 保存文件

示例：
```python
# 注释状态（不运行）
# @allure.feature("运动控制")
# def test_switch_to_semi_auto(...):
#     pass

# 取消注释（可运行）
@allure.feature("运动控制")
def test_switch_to_semi_auto(...):
    pass
```

### 添加新测试到 Web 界面

编辑 `autotest/web/app.py`，在 `get_available_tests()` 函数中添加：

```python
{
    "id": "your_test_id",
    "name": "测试名称",
    "description": "测试描述",
    "category": "分类",
    "enabled": True  # 是否启用
}
```

## 📊 使用示例

### 示例 1：运行急停+复位测试

1. 访问 http://localhost:8000
2. 默认已选中"急停测试"和"复位测试"
3. 点击"▶️ 启动测试"
4. 观察状态区域和实时日志
5. 等待测试完成

### 示例 2：通过 API 启动测试

```bash
curl -X POST http://localhost:8000/api/test/start \
  -H "Content-Type: application/json" \
  -d '{
    "selected_tests": ["emergency_stop", "reset"],
    "enable_allure": true
  }'
```

### 示例 3：查询测试状态

```bash
curl http://localhost:8000/api/test/status
```

## 🎨 界面说明

### 卡片区域

1. **📋 选择测试用例**
   - 网格布局显示所有测试
   - 点击选中/取消选中
   - 蓝色边框 = 已选中
   - 灰色 = 未启用

2. **🎮 控制台**
   - 启动/停止按钮
   - 根据状态自动启用/禁用

3. **📊 运行状态**
   - 4 个状态指标卡片
   - 进度条
   - 当前执行的测试名称

4. **📝 实时日志**
   - 黑色终端风格
   - 自动滚动
   - 最多显示 30 条

### 颜色说明

- 🔵 **蓝色** - 运行中
- 🟢 **绿色** - 已完成/通过
- 🔴 **红色** - 失败
- ⚪ **灰色** - 空闲/未启用

## 🛠️ 高级功能

### 1. 自定义配置

在启动测试时传入配置：

```javascript
fetch('/api/test/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        base_url: "http://10.12.13.54:9999",
        robot_id: "0054",
        selected_tests: ["emergency_stop", "reset"],
        enable_allure: true,
        enable_influxdb: true,
        enable_mysql: true,
        enable_dingtalk: false
    })
})
```

### 2. 查看历史记录

```bash
curl http://localhost:8000/api/test/history?limit=10
```

### 3. 获取详细日志

```bash
curl http://localhost:8000/api/test/logs/1?last_n=100
```

## ⚠️ 注意事项

1. **单次运行限制**：一次只能运行一个测试任务
2. **端口占用**：默认使用 8000 端口，确保未被占用
3. **权限问题**：确保有权限执行 pytest 和生成报告
4. **网络访问**：如需远程访问，注意防火墙设置
5. **浏览器兼容**：推荐使用 Chrome/Edge/Firefox 现代浏览器

## 🐛 故障排查

### 问题 1：无法访问 http://localhost:8000

**原因**: 服务未启动或端口被占用

**解决**:
```bash
# 检查端口占用
netstat -ano | findstr :8000  # Windows
# lsof -i :8000  # Linux/Mac

# 更换端口启动
uvicorn autotest.web.app:app --host 0.0.0.0 --port 8001
```

### 问题 2：点击启动后无反应

**原因**: 后端错误或权限问题

**解决**:
1. 查看终端日志
2. 检查 `logs/` 目录下的日志文件
3. 确保 pytest 可执行

### 问题 3：日志不更新

**原因**: 浏览器缓存或网络问题

**解决**:
1. 刷新页面（F5）
2. 清除浏览器缓存
3. 检查浏览器开发者工具 Console

### 问题 4：测试无法停止

**原因**: 进程未正确终止

**解决**:
```bash
# 手动结束 pytest 进程
taskkill /F /IM pytest.exe  # Windows
# killall pytest  # Linux/Mac
```

## 📚 扩展开发

### 添加新功能

1. **后端**: 编辑 `autotest/web/app.py`
2. **前端**: 修改 `get_simple_html()` 函数中的 HTML/JS
3. **创建独立前端**: 在 `autotest/web/static/` 创建 HTML 文件

### 集成到生产环境

```bash
# 使用 Gunicorn 部署（Linux）
pip install gunicorn
gunicorn autotest.web.app:app -w 4 -b 0.0.0.0:8000

# 或使用 systemd 服务
# 创建 /etc/systemd/system/rgv-web.service
```

## 📞 技术支持

- 查看 API 文档: http://localhost:8000/docs
- 查看主文档: README.md
- 查看快速开始: QUICKSTART.md

---

**版本**: 1.0.0  
**最后更新**: 2025-10-29









