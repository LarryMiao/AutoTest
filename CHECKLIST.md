# 项目实施检查清单

## 📋 部署前检查

### 环境准备
- [ ] Python 3.9+ 已安装
- [ ] Git 已安装（可选）
- [ ] 网络连通性确认（能访问机器人、InfluxDB、MySQL）
- [ ] Allure 已安装（用于报告生成）

### 配置文件
- [ ] `configs/config.yaml` 已根据现场环境修改
  - [ ] `robot.base_url` 正确
  - [ ] `robot.robot_id` 正确
  - [ ] InfluxDB 连接参数正确（或禁用）
  - [ ] MySQL 连接参数正确（或禁用）
  - [ ] 钉钉 Webhook 已配置（或禁用）
  - [ ] SSH 参数已配置（用于 OTA）

### 依赖安装
- [ ] 虚拟环境已创建
- [ ] `requirements.txt` 依赖已安装
- [ ] 无报错信息

## 🧪 初次运行

### 冒烟测试
- [ ] 运行 `make test-smoke` 或 `pytest -q -m smoke tests/`
- [ ] 至少有 3 个测试通过
- [ ] 查看日志确认无严重错误

### 数据库验证
- [ ] InfluxDB 中能看到 `rgv_state` 等数据（如启用）
- [ ] MySQL 中能看到 `test_plan`、`test_run` 表（如启用）

### 报告生成
- [ ] 运行 `make allure` 成功生成报告
- [ ] 能打开 HTML 报告并查看用例

### 通知测试
- [ ] 钉钉收到测试完成通知（如启用）

## ✅ 功能验证

### 运动控制测试
- [ ] `test_switch_to_semi_auto` - 模式切换
- [ ] `test_switch_to_son_track` - 换向子道
- [ ] `test_switch_to_mother_track` - 换向母道
- [ ] `test_mother_track_move` - 母道移动
- [ ] `test_son_track_move` - 子道移动
- [ ] `test_tag_forward` - 正向寻签
- [ ] `test_tag_backward` - 反向寻签
- [ ] `test_lift_up` - 顶升
- [ ] `test_lift_down` - 下降
- [ ] `test_emergency_stop` - 急停
- [ ] `test_reset` - 复位

### WCS 流程测试
- [ ] `test_wcs_move` - 移动任务
- [ ] `test_wcs_pick` - 取货
- [ ] `test_wcs_unpick` - 放货
- [ ] `test_wcs_charge` - 充电
- [ ] `test_wcs_uncharge` - 停止充电
- [ ] `test_wcs_full_workflow` - 完整流程

### 版本检验
- [ ] `test_main_version` - 主控版本
- [ ] `test_tof_version` - TOF 版本
- [ ] `test_obs_version` - 避障版本
- [ ] `test_hall_version` - Hall 版本
- [ ] `test_map_version` - 地图版本

### 网络质量
- [ ] `test_network_quality` - Ping 测试

### 标定测试
- [ ] `test_calibration_face_1` - 1 号面标定
- [ ] `test_calibration_face_2` - 2 号面标定
- [ ] `test_calibration_tof` - TOF 标定

### 避障测试
- [ ] `test_obstacle_face_1` - 1 号面避障
- [ ] `test_obstacle_face_2` - 2 号面避障
- [ ] `test_obstacle_face_3` - 3 号面避障
- [ ] `test_obstacle_face_4` - 4 号面避障
- [ ] `test_tof_tray_1` - 1 号面探货
- [ ] `test_tof_tray_3` - 3 号面探货

## 🔧 现场调整

### 坐标点配置
- [ ] 根据实际地图调整 `test_motion_semiauto.py` 中的坐标
- [ ] 根据实际标定点位置调整 `test_calibration.py` 中的 `CALIBRATION_POINTS`
- [ ] 如需要，创建 `configs/plan_example.yaml` 并配置坐标

### 容差调整
- [ ] 根据实际精度调整 `config.yaml` 中的 `odom_tol_mm`
- [ ] 根据标定需求调整 `calib_tol_mm`

### 超时调整
- [ ] 根据移动速度调整 `wait_move_sec`
- [ ] 如测试频繁超时，增加 `main_client.py` 中的 `timeout` 参数

### 期望版本
- [ ] 更新 `test_versions.py` 中的 `EXPECTED_VERSIONS`
- [ ] 取消相关断言的注释以启用版本校验

## 🚀 高级功能

### OTA 升级
- [ ] 准备 OTA 文件并放置到指定目录
- [ ] 配置 SSH 连接参数
- [ ] 测试 SSH 连接：`ssh linaro@10.12.12.61`
- [ ] 更新 `test_ota.py` 中的文件路径和期望版本
- [ ] 取消 OTA 相关注释以启用真实升级

### WCS 真实接口
- [ ] 实现 `autotest/clients/wcs_client.py` 中的 `RealWcsClient`
- [ ] 在 `conftest.py` 中切换到真实客户端
- [ ] 测试 WCS 流程

### Web API
- [ ] 完善 `autotest/web/app.py` 中的端点
- [ ] 实现后台测试任务
- [ ] 启动 Web 服务：`python autotest/web/app.py`

### 负载测试
- [ ] 根据需求调整 `test_load_cycle.py` 中的循环次数
- [ ] 在实际负载下运行测试

## 📊 日常使用

### 运行测试
- [ ] 定期执行冒烟测试
- [ ] 重要变更后执行完整测试
- [ ] 新版本发布前执行回归测试

### 报告管理
- [ ] 定期查看 Allure 报告
- [ ] 分析失败用例并修复
- [ ] 归档重要测试报告

### 数据分析
- [ ] 在 InfluxDB 中创建仪表板
- [ ] 分析网络质量趋势
- [ ] 监控测试通过率

### 维护
- [ ] 定期清理日志：`make clean`
- [ ] 更新测试用例以适应新功能
- [ ] 更新期望版本号

## 📞 问题排查

遇到问题时：
1. [ ] 查看 `logs/test_*.log` 日志文件
2. [ ] 检查机器人状态（急停、错误码等）
3. [ ] 验证网络连接
4. [ ] 查看配置是否正确
5. [ ] 参考 `QUICKSTART.md` 和 `README.md`

## ✨ 完成标志

当以下条件都满足时，项目部署成功：
- [ ] 所有冒烟测试通过
- [ ] Allure 报告能正常生成和查看
- [ ] InfluxDB/MySQL 数据正确写入（如启用）
- [ ] 钉钉通知正常发送（如启用）
- [ ] 至少成功运行一次完整测试套件

---

**检查人**: ___________  
**检查日期**: ___________  
**签字**: ___________

