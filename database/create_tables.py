#!/usr/bin/env python
"""
快速创建 MySQL 表的 Python 脚本
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from autotest.core.config import get_config
from autotest.core.mysql import MySQLClient

def main():
    print("=" * 60)
    print("📊 RGV 自动化测试系统 - MySQL 表初始化")
    print("=" * 60)
    
    # 加载配置
    config = get_config()
    
    if not config.mysql.enable:
        print("❌ MySQL 未启用，请在 config.yaml 中设置 mysql.enable: true")
        return
    
    print(f"\n📡 连接到 MySQL:")
    print(f"   Host: {config.mysql.host}")
    print(f"   Port: {config.mysql.port}")
    print(f"   Database: {config.mysql.db}")
    print(f"   User: {config.mysql.user}")
    
    try:
        # 创建客户端（会自动创建表）
        print("\n🔨 创建表...")
        mysql = MySQLClient(config.mysql)
        
        print("\n✅ 表创建成功！")
        print("\n已创建以下表:")
        print("  1. test_plan - 测试计划表")
        print("  2. test_run - 测试运行记录表")
        print("  3. test_case - 测试用例记录表")
        
        # 验证表是否存在
        print("\n🔍 验证表...")
        with mysql.conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[list(row.keys())[0]] for row in cursor.fetchall()]
            
            required_tables = ['test_plan', 'test_run', 'test_case']
            for table in required_tables:
                if table in tables:
                    print(f"  ✅ {table}")
                else:
                    print(f"  ❌ {table} (未找到)")
        
        # 显示表结构
        print("\n📋 表统计:")
        with mysql.conn.cursor() as cursor:
            for table in required_tables:
                if table in tables:
                    cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                    count = cursor.fetchone()['count']
                    print(f"  {table}: {count} 条记录")
        
        mysql.close()
        
        print("\n" + "=" * 60)
        print("🎉 初始化完成！")
        print("=" * 60)
        print("\n下一步:")
        print("  1. 启动 Web 控制台: make web")
        print("  2. 或运行测试: make test-smoke")
        print()
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n请检查:")
        print("  1. MySQL 服务是否运行")
        print("  2. 连接参数是否正确 (configs/config.yaml)")
        print("  3. 用户是否有创建表的权限")
        sys.exit(1)

if __name__ == "__main__":
    main()









