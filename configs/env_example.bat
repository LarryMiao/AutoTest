@echo off
REM 环境变量配置示例（Windows）
REM 复制为 env.bat 并根据实际情况修改
REM 使用方式: call configs\env.bat

REM 机器人配置
set ROBOT_BASE_URL=http://10.12.13.89:9999
set ROBOT_ROBOT_ID=0089

REM InfluxDB 配置
set INFLUXDB_ENABLE=true
set INFLUXDB_URL=http://10.12.13.118:8086
set INFLUXDB_ORG=zk
set INFLUXDB_TOKEN=YOUR_TOKEN
set INFLUXDB_BUCKET=rgv

REM MySQL 配置
set MYSQL_ENABLE=true
set MYSQL_HOST=10.12.13.118
set MYSQL_PORT=3306
set MYSQL_USER=ss
set MYSQL_PASSWORD=2CFXyJcU@Ks0
set MYSQL_DB=autotest

REM 钉钉配置
set DINGTALK_ENABLE=false
set DINGTALK_WEBHOOK=

echo ✅ 环境变量已加载
echo    机器人: %ROBOT_BASE_URL%
echo    ID: %ROBOT_ROBOT_ID%









