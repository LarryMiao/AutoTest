#!/bin/bash
# 快速启动脚本

echo "========================================"
echo "RGV 自动化测试系统 - 快速启动"
echo "========================================"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# 安装依赖
echo "检查依赖..."
pip install -q -r requirements.txt

# 创建必要的目录
mkdir -p logs
mkdir -p reports/allure-results
mkdir -p reports/allure-report

echo ""
echo "环境准备完成！"
echo ""
echo "快速命令:"
echo "  make test-smoke    # 运行冒烟测试"
echo "  make test          # 运行所有测试"
echo "  make allure        # 生成报告"
echo ""
echo "或者使用 CLI:"
echo "  python scripts/run_cli.py --help"
echo ""









