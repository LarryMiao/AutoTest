.PHONY: help install test test-smoke test-motion test-wcs test-all allure clean web web-start

# 默认目标
help:
	@echo "RGV 自动化测试系统 - Makefile"
	@echo ""
	@echo "可用命令:"
	@echo "  make install       - 安装依赖"
	@echo "  make web           - 启动 Web 控制台 (推荐)"
	@echo "  make test          - 运行所有测试"
	@echo "  make test-smoke    - 运行冒烟测试"
	@echo "  make test-motion   - 运行运动控制测试"
	@echo "  make test-wcs      - 运行 WCS 测试"
	@echo "  make test-version  - 运行版本检验测试"
	@echo "  make test-network  - 运行网络质量测试"
	@echo "  make allure        - 生成 Allure 报告"
	@echo "  make allure-open   - 打开 Allure 报告"
	@echo "  make clean         - 清理临时文件"
	@echo ""

# 安装依赖
install:
	pip install -r requirements.txt

# 启动 Web 控制台
web:
	@echo "启动 Web 控制台..."
	@echo "访问地址: http://localhost:8000"
	python scripts/start_web.py

web-start: web

# 运行所有测试
test:
	pytest -q --alluredir=reports/allure-results tests/

# 冒烟测试
test-smoke:
	pytest -q -m smoke --alluredir=reports/allure-results tests/

# 运动控制测试
test-motion:
	pytest -q -m motion --alluredir=reports/allure-results tests/

# WCS 测试
test-wcs:
	pytest -q -m wcs --alluredir=reports/allure-results tests/

# 版本检验测试
test-version:
	pytest -q -m version --alluredir=reports/allure-results tests/

# 网络质量测试
test-network:
	pytest -q -m network --alluredir=reports/allure-results tests/

# 标定测试
test-calibration:
	pytest -q -m calibration --alluredir=reports/allure-results tests/

# OTA 测试
test-ota:
	pytest -q -m ota --alluredir=reports/allure-results tests/

# 生成 Allure 报告
allure:
	bash scripts/generate_allure.sh

# 打开 Allure 报告
allure-open:
	allure open reports/allure-report

# 清理临时文件
clean:
	rm -rf reports/allure-results/*
	rm -rf reports/allure-report/*
	rm -rf logs/*
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

