#!/bin/bash
# 启动 Web 控制台 (Linux/Mac)

echo "========================================"
echo "RGV 自动化测试 Web 控制台"
echo "========================================"

# 激活虚拟环境
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# 启动 Web 服务
python scripts/start_web.py









