#!/usr/bin/env python
"""
启动 Web 控制台
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

if __name__ == "__main__":
    import uvicorn
    from autotest.web.app import app
    
    print("=" * 60)
    print("🚀 RGV 自动化测试 Web 控制台")
    print("=" * 60)
    print("📡 Web 界面: http://localhost:8000")
    print("📚 API 文档: http://localhost:8000/docs")
    print("=" * 60)
    print("\n按 Ctrl+C 停止服务\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False,
        access_log=False,  # 关闭每次请求的访问日志（如 GET /api/test/status）
    )









