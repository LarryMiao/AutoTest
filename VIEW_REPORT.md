# 📊 查看 Allure 测试报告

## ✅ 问题已解决

您的 Allure 配置已完成，报告可以正常生成了！

### Allure 安装位置
```
D:\allure-2.35.1\bin
```

## 🚀 快速使用

### 1. 运行测试并生成报告

```powershell
# 方式一：使用批处理脚本
pytest tests/test_motion_semiauto.py -v --alluredir=reports/allure-results
.\scripts\generate_allure.bat

# 方式二：使用 Python CLI
python scripts/run_cli.py --allure
```

### 2. 查看报告

```powershell
# 方式一：使用批处理脚本（会自动启动 Web 服务器）
.\scripts\view_allure_report.bat

# 方式二：直接用浏览器打开
start reports\allure-report\index.html
```

## 📁 报告文件位置

- **测试数据**: `reports/allure-results/` - pytest 生成的原始数据
- **HTML 报告**: `reports/allure-report/` - 可视化的测试报告

## 🔧 永久添加 Allure 到 PATH（可选）

如果您希望在所有命令行窗口都能使用 `allure` 命令，请执行：

```powershell
# 方式一：运行配置脚本（需要管理员权限）
.\scripts\setup_allure_path.bat

# 方式二：手动添加
# 1. 按 Win + X，选择"系统"
# 2. 点击"高级系统设置"
# 3. 点击"环境变量"
# 4. 在"用户变量"中找到 Path，点击"编辑"
# 5. 点击"新建"，输入：D:\allure-2.35.1\bin
# 6. 点击"确定"保存
# 7. 重新打开命令行窗口
```

## 📖 Allure 报告功能

打开报告后，您可以看到：

✅ **Overview（概览）**
- 测试执行总览
- 成功/失败/跳过统计
- 执行时间趋势

✅ **Suites（测试套件）**
- 按测试文件分组
- 每个测试用例的详细信息

✅ **Graphs（图表）**
- 状态分布饼图
- 严重程度分布
- 执行时间分布

✅ **Timeline（时间线）**
- 测试执行时间轴
- 并行执行情况

✅ **Behaviors（行为）**
- 按 Feature 和 Story 分组
- 业务功能视角

## ⚠️ 注意事项

1. **每次生成报告前需要先运行测试**
   ```powershell
   pytest tests/ -v --alluredir=reports/allure-results
   ```

2. **生成报告会清除旧报告** (`--clean` 参数)
   如果需要保留历史记录，可以修改脚本去掉 `--clean`

3. **测试数据会累积**
   `reports/allure-results/` 会保留所有历史测试数据
   如需清理：
   ```powershell
   Remove-Item reports\allure-results\* -Force
   ```

## 🎯 当前测试结果

根据最新生成的报告，您可以查看：
- 急停功能测试
- 复位功能测试
- 所有车辆状态数据都已保存到 InfluxDB

## 💡 提示

报告路径：`reports\allure-report\index.html`

可以将此文件加入书签，方便随时查看！


