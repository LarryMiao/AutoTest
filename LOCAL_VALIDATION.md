# 本地验证指南

本指南提供在本地环境验证 Web 控制台、多车辆管理以及失败用例补测能力的操作步骤。

## 1. 环境准备
- Python 3.9+
- 可选：已安装 Allure 命令行用于查看报告（`allure --version` 验证）
- 克隆代码后安装依赖：
  ```bash
  pip install -r requirements.txt
  ```

## 2. 启动 Web 控制台
在项目根目录执行：
```bash
make web
```
默认会启动到 `http://localhost:8000`。控制台会读取/写入 `configs/config.yaml` 与 `configs/vehicles.json`，无需手动编辑。

## 3. 管理多辆车
1. 打开浏览器访问控制台，顶部「车辆管理」区域可添加或更新车辆：
   - **Host IP**：车载/上位机 IP
   - **车号 (Robot ID)**：机器人 ID
   - **SSH 用户名/密码**：用于 OTA 和日志采集
   - **Base URL（可选）**：不填则自动使用 `http://<Host>:9999`
2. 点击「➕ 添加/更新车辆」保存。每辆车会生成唯一 `vehicle_id`，数据保存在 `configs/vehicles.json`。
3. 通过列表中的「切换」按钮在多车间切换，当前选中的车辆会同步到 `configs/config.yaml`，后续测试与 API 调用都会使用该车辆。
4. 如需移除，点击对应车辆的「删除」。若删除当前选中车辆，系统会自动切换到剩余车辆。

## 4. 运行与验证测试
1. 在「小车配置」卡片中确认当前车辆信息（字段会自动填充）。
2. 在「选择测试用例」卡片勾选要运行的用例集。
3. 如果只想补测上一次失败的用例，勾选「仅重跑上次失败用例（pytest --lf）」。
4. 点击「▶️ 启动测试」开始执行，状态、进度和日志会在页面实时刷新。

## 5. 查看与补测报告
1. 测试完成后，「历史报告」列表会出现新的报告卡片，点击「📊 查看报告」跳转到生成的 Allure 报告。
2. 若报告中存在失败用例，卡片会显示「🔁 补测失败」按钮：
   - 点击后仅重新执行失败用例。
   - 补测完成后会合并旧的 Allure 结果并更新原报告目录（无需创建新报告）。
3. 如需清理报告，可在卡片上点击「🗑️ 删除」。

## 6. 直接命令行验证（可选）
若想绕过 Web 控制台，可在当前选中车辆配置已写入 `configs/config.yaml` 后执行：
```bash
pytest -q --alluredir=reports/allure-results tests/
bash scripts/generate_allure.sh  # 生成报告
```
生成的报告位于 `reports/allure-report`，可用 `allure open reports/allure-report` 查看。
