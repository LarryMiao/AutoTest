#!/bin/bash
# 生成 Allure HTML 报告

RESULTS_DIR="${1:-reports/allure-results}"
REPORT_DIR="${2:-reports/allure-report}"

echo "生成 Allure 报告..."
echo "结果目录: $RESULTS_DIR"
echo "报告目录: $REPORT_DIR"

allure generate "$RESULTS_DIR" -o "$REPORT_DIR" --clean

if [ $? -eq 0 ]; then
    echo "报告生成成功: $REPORT_DIR"
    echo "可以运行以下命令查看报告:"
    echo "  allure open $REPORT_DIR"
else
    echo "报告生成失败"
    exit 1
fi









