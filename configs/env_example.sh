# 环境变量配置示例（Linux/Mac）
# 复制为 env.sh 并根据实际情况修改
# 使用方式: source configs/env.sh

# 机器人配置
export ROBOT_BASE_URL="http://10.12.13.89:9999"
export ROBOT_ROBOT_ID="0089"

# InfluxDB 配置
export INFLUXDB_ENABLE="true"
export INFLUXDB_URL="http://10.12.13.118:8086"
export INFLUXDB_ORG="zk"
export INFLUXDB_TOKEN="YOUR_TOKEN"
export INFLUXDB_BUCKET="rgv"

# MySQL 配置
export MYSQL_ENABLE="true"
export MYSQL_HOST="10.12.13.118"
export MYSQL_PORT="3306"
export MYSQL_USER="ss"
export MYSQL_PASSWORD="2CFXyJcU@Ks0"
export MYSQL_DB="autotest"

# 钉钉配置
export DINGTALK_ENABLE="false"
export DINGTALK_WEBHOOK=""

echo "✅ 环境变量已加载"
echo "   机器人: $ROBOT_BASE_URL"
echo "   ID: $ROBOT_ROBOT_ID"









