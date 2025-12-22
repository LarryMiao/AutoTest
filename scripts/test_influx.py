#!/usr/bin/env python
"""
测试 InfluxDB 连接
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_influxdb():
    """测试 InfluxDB 连接"""
    print("=" * 60)
    print("🔍 测试 InfluxDB 连接")
    print("=" * 60)
    
    try:
        from autotest.core.config import get_config
        from autotest.core.influx import InfluxDBWriter
        
        config = get_config()
        
        if not config.influxdb.enable:
            print("\n❌ InfluxDB 未启用")
            print("请在 configs/config.yaml 中设置 influxdb.enable: true")
            return False
        
        print(f"\n📋 配置信息:")
        print(f"   URL: {config.influxdb.url}")
        print(f"   v1 兼容模式: {config.influxdb.v1_compat}")
        
        if config.influxdb.v1_compat:
            print(f"   数据库: {config.influxdb.database}")
            print(f"   用户名: {config.influxdb.username}")
        else:
            print(f"   组织: {config.influxdb.org}")
            print(f"   数据桶: {config.influxdb.bucket}")
        
        print("\n🔌 正在连接...")
        
        # 创建客户端
        writer = InfluxDBWriter(config.influxdb)
        
        print("✅ 成功连接到 InfluxDB！")
        
        # 尝试写入测试数据
        print("\n📝 尝试写入测试数据...")
        
        from autotest.core.models import StateResponse, CarInfo
        from datetime import datetime
        
        # 创建模拟状态数据
        test_state = StateResponse(
            code=0,
            message="test",
            carinfo=CarInfo(
                mode=1,
                driving=False,
                estop=False,
                error=0
            )
        )
        
        try:
            writer.write_state("TEST_ROBOT", test_state)
            print("✅ 测试数据写入成功！")
            
            print("\n💡 提示:")
            print("   - 检查 InfluxDB 中的 'rgv_state' measurement")
            print("   - 应该能看到 robot_id='TEST_ROBOT' 的数据")
            
            return True
            
        except Exception as e:
            print(f"❌ 写入测试数据失败: {e}")
            print("\n可能的原因:")
            print("   1. 数据库不存在（InfluxDB 1.8 需要先创建数据库）")
            print("   2. 用户名或密码错误")
            print("   3. 没有写入权限")
            return False
        
    except Exception as e:
        print(f"\n❌ 连接失败: {e}")
        print("\n请检查:")
        print("   1. InfluxDB 服务是否运行")
        print("   2. URL 是否正确")
        print("   3. v1_compat 设置是否正确（1.8 应为 true）")
        print("   4. 用户名和密码是否正确")
        return False

def show_influxdb_setup():
    """显示 InfluxDB 设置说明"""
    print("\n" + "=" * 60)
    print("📚 InfluxDB 1.8 设置说明")
    print("=" * 60)
    
    print("""
1️⃣  创建数据库（如果不存在）:
   
   influx
   > CREATE DATABASE rgv
   > SHOW DATABASES
   > exit

2️⃣  创建用户（如果需要）:
   
   influx
   > CREATE USER "admin" WITH PASSWORD '11111' WITH ALL PRIVILEGES
   > SHOW USERS
   > exit

3️⃣  测试连接:
   
   curl -G 'http://10.12.13.118:8086/query' \\
     --data-urlencode "q=SHOW DATABASES" \\
     -u admin:11111

4️⃣  配置文件 (configs/config.yaml):

   influxdb:
     enable: true
     url: "http://10.12.13.118:8086"
     v1_compat: true  # ✅ InfluxDB 1.8 必须为 true
     host: "10.12.13.118"
     port: 8086
     username: "admin"
     password: "11111"
     database: "rgv"

5️⃣  查询数据（测试后）:

   influx -username admin -password 11111
   > USE rgv
   > SHOW MEASUREMENTS
   > SELECT * FROM rgv_state LIMIT 10
   > exit
""")

def main():
    """主函数"""
    print("\n" + "🔍 InfluxDB 连接测试".center(60, "=") + "\n")
    
    success = test_influxdb()
    
    if not success:
        show_influxdb_setup()
    
    print("\n" + "=" * 60 + "\n")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())









