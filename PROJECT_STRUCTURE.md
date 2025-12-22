# 项目结构说明

```
rgv_autotest/
│
├── autotest/                          # 核心代码包
│   ├── __init__.py
│   │
│   ├── clients/                       # 客户端模块
│   │   ├── __init__.py
│   │   ├── main_client.py            # Main 节点 HTTP 客户端
│   │   │                              # - CmdType 枚举（急停/复位/模式/半自动/手动）
│   │   │                              # - /control 接口封装
│   │   │                              # - /state 接口封装与解析
│   │   │                              # - 等待辅助方法
│   │   ├── wcs_client.py             # WCS 客户端适配层
│   │   │                              # - WcsClient 抽象基类
│   │   │                              # - NoopWcsClient（空操作）
│   │   │                              # - MockWcsClient（模拟工作流）
│   │   │                              # - RealWcsClient（待实现）
│   │   └── ssh_client.py             # SSH/SFTP 客户端
│   │                                  # - 远程命令执行
│   │                                  # - 文件上传/下载
│   │                                  # - OTA 升级流程
│   │
│   ├── core/                          # 核心功能模块
│   │   ├── __init__.py
│   │   ├── config.py                 # 配置管理
│   │   │                              # - Pydantic Settings
│   │   │                              # - YAML + 环境变量
│   │   │                              # - 单例模式
│   │   ├── models.py                 # 数据模型
│   │   │                              # - RobotState（完整状态）
│   │   │                              # - BMSInfo, CarInfo, HallInfo, Location, MotorInfo, ObsInfo, TOFInfo
│   │   │                              # - ControlRequest/Response
│   │   ├── influx.py                 # InfluxDB 集成
│   │   │                              # - v1.x 和 v2.x 兼容
│   │   │                              # - 三个 Measurement（state/network/assert）
│   │   │                              # - 字段自动提取
│   │   ├── mysql.py                  # MySQL 集成
│   │   │                              # - 三个表（test_plan/test_run/test_case）
│   │   │                              # - 自动建表
│   │   │                              # - CRUD 操作
│   │   ├── notifier.py               # 钉钉通知
│   │   │                              # - 文本/Markdown 消息
│   │   │                              # - 签名支持
│   │   │                              # - 测试完成/失败通知模板
│   │   └── asserts.py                # 通用断言库
│   │                                  # - 里程计精度
│   │                                  # - 模式/状态/版本
│   │                                  # - 急停/错误/轨道
│   │
│   ├── utils/                         # 工具模块
│   │   ├── __init__.py
│   │   ├── retry.py                  # 重试策略
│   │   │                              # - HTTP 错误重试
│   │   │                              # - 网络错误重试
│   │   │                              # - 通用异常重试
│   │   └── timeouts.py               # 超时控制
│   │                                  # - wait_until 条件等待
│   │                                  # - wait_for_value 值等待
│   │                                  # - wait_seconds 简单等待
│   │
│   └── web/                           # Web 接口（预留）
│       ├── __init__.py
│       └── app.py                    # FastAPI 应用
│                                      # - REST API 端点
│                                      # - 触发测试
│                                      # - 查询结果
│
├── tests/                             # 测试用例
│   ├── __init__.py
│   ├── conftest.py                   # Pytest 全局配置
│   │                                  # - Fixtures（clients, config, db）
│   │                                  # - Hooks（结果记录、通知）
│   │                                  # - Loguru 配置
│   │
│   ├── test_motion_semiauto.py       # 运动控制测试（半自动）
│   │                                  # - 模式切换
│   │                                  # - 换向（母道/子道）
│   │                                  # - 移动（里程计验证）
│   │                                  # - 寻签（正向/反向）
│   │                                  # - 顶升/下降
│   │                                  # - 急停/复位
│   │
│   ├── test_wcs_flow.py              # WCS 流程测试
│   │                                  # - 移动/取货/放货
│   │                                  # - 充电/停止充电
│   │                                  # - 完整作业流程
│   │
│   ├── test_calibration.py           # 标定测试
│   │                                  # - 1-4 号面避障标定
│   │                                  # - TOF 探货标定
│   │                                  # - 精度验证（±3mm）
│   │
│   ├── test_ota.py                   # OTA 升级测试
│   │                                  # - Hall/避障/TOF 升级
│   │                                  # - 版本验证
│   │                                  # - Hall 零偏标定
│   │
│   ├── test_obstacle.py              # 避障测试
│   │                                  # - 四面避障检测
│   │                                  # - 探货避障
│   │                                  # - 距离/强度验证
│   │
│   ├── test_versions.py              # 版本检验测试
│   │                                  # - 主控/地图版本
│   │                                  # - 传感器版本（TOF/避障/Hall）
│   │                                  # - 综合版本汇总
│   │
│   ├── test_network.py               # 网络质量测试
│   │                                  # - Ping 测试（RTT/丢包率）
│   │                                  # - InfluxDB 记录
│   │                                  # - 质量断言
│   │
│   ├── test_horsetoe.py              # 马蹄光电测试
│   │                                  # - 主道/子道光电检验
│   │
│   └── test_load_cycle.py            # 负载循环测试
│                                      # - 1.5T 顶升/换向/移动循环
│                                      # - 失败率统计
│                                      # - 异常通知
│
├── configs/                           # 配置文件
│   ├── config.yaml                   # 默认配置
│   └── plan_example.yaml             # 测试计划示例
│
├── scripts/                           # 脚本
│   ├── run_cli.py                    # CLI 入口
│   ├── generate_allure.sh            # 生成报告脚本（Bash）
│   ├── quickstart.sh                 # 快速启动（Linux/Mac）
│   └── quickstart.bat                # 快速启动（Windows）
│
├── logs/                              # 日志目录
│   └── .gitkeep
│
├── reports/                           # 报告目录
│   ├── allure-results/               # Allure 原始结果
│   ├── allure-report/                # Allure HTML 报告
│   └── .gitkeep
│
├── .gitignore                         # Git 忽略文件
├── pytest.ini                         # Pytest 配置
├── requirements.txt                   # Python 依赖
├── Makefile                           # Make 命令
├── README.md                          # 项目说明
└── PROJECT_STRUCTURE.md               # 本文档

```

## 关键设计

### 1. 模块化设计

- **clients**: 封装所有外部通信（HTTP、SSH、WCS）
- **core**: 核心业务逻辑（配置、数据模型、数据库、通知、断言）
- **utils**: 通用工具（重试、超时）
- **tests**: 测试用例，按功能分类

### 2. 配置管理

- 三层配置：默认值 < YAML 文件 < 环境变量
- Pydantic 自动类型验证
- 支持多环境配置文件

### 3. 数据模型

- Pydantic 模型，自动验证与序列化
- 严格按照 `/state` 接口结构定义
- 可扩展，易于维护

### 4. 测试框架

- Pytest 标准框架
- Allure 可视化报告
- 标记分类（motion/wcs/calibration...）
- Fixture 复用

### 5. 数据持久化

- **InfluxDB**: 时序数据（实时状态、网络质量、断言结果）
- **MySQL**: 结构化数据（计划、运行、用例记录）
- 异步写入，不阻塞测试

### 6. 通知机制

- 测试完成自动汇总通知
- 失败立即告警
- 支持签名安全

### 7. 容错设计

- HTTP 请求自动重试（tenacity）
- 超时控制
- 异常捕获与日志
- 失败继续执行（可配置）

## 运行流程

```
1. 加载配置（config.yaml + 环境变量）
2. 初始化 fixtures（clients, db, notifier）
3. 执行测试用例
   ├─ 发送控制命令
   ├─ 获取状态并验证
   ├─ 记录到 InfluxDB
   └─ 失败时发钉钉通知
4. 收集结果到 Allure
5. 记录元数据到 MySQL
6. 生成 HTML 报告
7. 发送完成通知
```

## 扩展点

- **clients/wcs_client.py**: 补充真实 WCS 实现
- **core/asserts.py**: 添加自定义断言
- **tests/**: 添加新测试用例
- **web/app.py**: 完善 Web API（触发、查询、报告）
- **configs/**: 创建多环境配置

## 最佳实践

1. 使用 `conftest.py` 统一管理 fixture
2. 测试用例独立、幂等
3. 使用 Allure 步骤增强可读性
4. 关键操作添加日志
5. 异常场景要覆盖
6. 定期清理日志和报告









