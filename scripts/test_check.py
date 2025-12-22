#!/usr/bin/env python
"""
快速检查测试环境和配置
"""
import sys
from pathlib import Path
import subprocess

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def print_section(title):
    """打印分隔标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def check_pytest():
    """检查 pytest 是否可用"""
    print_section("检查 pytest")
    try:
        result = subprocess.run(
            ["pytest", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"✅ pytest 已安装: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ pytest 检查失败: {result.stderr}")
            return False
    except FileNotFoundError:
        print("❌ pytest 未找到，请运行: pip install pytest")
        return False
    except Exception as e:
        print(f"❌ 检查 pytest 时出错: {e}")
        return False

def check_test_files():
    """检查测试文件是否存在"""
    print_section("检查测试文件")
    
    test_files = [
        "tests/conftest.py",
        "tests/test_motion_semiauto.py",
        "tests/test_versions.py",
        "tests/test_network.py"
    ]
    
    all_exist = True
    for test_file in test_files:
        file_path = Path(test_file)
        if file_path.exists():
            print(f"✅ {test_file}")
        else:
            print(f"❌ {test_file} 不存在")
            all_exist = False
    
    return all_exist

def check_test_collection():
    """检查 pytest 是否能收集到测试"""
    print_section("检查测试收集")
    
    try:
        result = subprocess.run(
            ["pytest", "--collect-only", "-q", "tests/test_motion_semiauto.py"],
            capture_output=True,
            text=True,
            timeout=10,
            encoding='utf-8',
            errors='replace'
        )
        
        output = result.stdout + result.stderr
        
        if "test_emergency_stop" in output and "test_reset" in output:
            print("✅ 找到急停测试")
            print("✅ 找到复位测试")
            
            # 统计测试数量
            import re
            matches = re.findall(r'<Function (\w+)>', output)
            if matches:
                print(f"\n📊 共发现 {len(matches)} 个测试:")
                for test in matches:
                    print(f"   - {test}")
            
            return True
        else:
            print("❌ 未找到急停或复位测试")
            print(f"\nPytest 输出:\n{output}")
            return False
            
    except Exception as e:
        print(f"❌ 收集测试时出错: {e}")
        return False

def check_config():
    """检查配置文件"""
    print_section("检查配置")
    
    try:
        from autotest.core.config import get_config
        config = get_config()
        
        print(f"✅ 配置文件加载成功")
        print(f"   机器人地址: {config.robot.base_url}")
        print(f"   机器人ID: {config.robot.robot_id}")
        print(f"   InfluxDB: {'启用' if config.influxdb.enable else '禁用'}")
        print(f"   MySQL: {'启用' if config.mysql.enable else '禁用'}")
        print(f"   钉钉: {'启用' if config.dingtalk.enable else '禁用'}")
        
        return True
    except Exception as e:
        print(f"❌ 加载配置失败: {e}")
        return False

def check_connection():
    """检查机器人连接"""
    print_section("检查机器人连接")
    
    try:
        from autotest.core.config import get_config
        from autotest.clients.main_client import MainClient
        
        config = get_config()
        client = MainClient(config.robot.base_url, config.robot.robot_id, timeout=5)
        
        print(f"正在连接: {config.robot.base_url}")
        print(f"机器人ID: {config.robot.robot_id}")
        
        # 尝试获取状态
        state = client.get_state()
        
        print("✅ 成功连接到机器人")
        if state.carinfo:
            print(f"   模式: {state.carinfo.mode}")
            print(f"   行驶中: {state.carinfo.driving}")
        
        return True
        
    except Exception as e:
        print(f"⚠️  无法连接到机器人: {e}")
        print("   (这是正常的，如果机器人不在线)")
        return False

def main():
    """主函数"""
    print("\n" + "🔍 RGV 自动化测试环境检查".center(60, "="))
    
    results = {
        "pytest": check_pytest(),
        "test_files": check_test_files(),
        "test_collection": check_test_collection(),
        "config": check_config(),
        "connection": check_connection()
    }
    
    print_section("检查结果汇总")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name:20} {status}")
    
    print(f"\n总计: {passed}/{total} 项检查通过")
    
    if passed == total:
        print("\n🎉 所有检查通过！环境配置正确。")
        print("\n下一步:")
        print("  1. 启动 Web 控制台: make web")
        print("  2. 访问: http://localhost:8000")
        print("  3. 点击启动测试")
    elif results["pytest"] and results["test_files"] and results["test_collection"]:
        print("\n✅ 核心功能检查通过，可以开始测试！")
        print("\n下一步:")
        print("  1. 启动 Web 控制台: make web")
        print("  2. 访问: http://localhost:8000")
    else:
        print("\n⚠️  发现问题，请按照上述错误信息进行修复。")
        print("\n常见解决方案:")
        print("  - pytest 未安装: pip install -r requirements.txt")
        print("  - 测试文件缺失: 检查 tests/ 目录")
        print("  - 配置问题: 检查 configs/config.yaml")
    
    print("\n" + "=" * 60 + "\n")
    
    return 0 if passed >= 3 else 1

if __name__ == "__main__":
    sys.exit(main())









