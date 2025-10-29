#!/bin/bash

# AI执行平台需求文档自动化校验脚本
# 使用方法: ./scripts/validate_all_requirements.sh

set -e

echo "🚀 启动AI执行平台需求文档自动化校验"
echo "================================================"

# 创建必要的目录
mkdir -p reports

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到python3，请先安装Python 3.8+"
    exit 1
fi

# 检查依赖
echo "📦 检查Python依赖..."
python3 -c "import yaml, json" 2>/dev/null || {
    echo "❌ 错误: 缺少必要的Python依赖，请安装: pip install pyyaml"
    exit 1
}

# 1. 需求文档校验
echo ""
echo "🔍 步骤1: 校验需求文档格式和内容..."
python3 scripts/validate_requirements_schema.py --quiet

# 2. 依赖关系分析
echo ""
echo "🔗 步骤2: 分析依赖关系和生成依赖图..."
python3 scripts/generate_dependency_graph.py --output reports/latest_dependency_analysis.json

# 3. 生成Mermaid图文件
echo ""
echo "📊 步骤3: 生成Mermaid依赖图..."
python3 scripts/generate_dependency_graph.py --mermaid-only > docs/diagrams/dependency_graph.mmd

# 4. 统计信息
echo ""
echo "📈 步骤4: 生成统计报告..."
python3 -c "
import yaml
import json
from pathlib import Path

# 加载最新的校验报告
try:
    with open('reports/latest_validation_report.json', 'r') as f:
        validation_report = json.load(f)
except FileNotFoundError:
    print('⚠️ 未找到校验报告')
    exit(1)

# 加载最新的依赖分析报告
try:
    with open('reports/latest_dependency_analysis.json', 'r') as f:
        dependency_report = json.load(f)
except FileNotFoundError:
    print('⚠️ 未找到依赖分析报告')
    exit(1)

# 生成综合统计报告
summary = {
    'validation_summary': validation_report['summary'],
    'dependency_summary': dependency_report['summary'],
    'total_epics': validation_report['summary']['total_epics'],
    'validation_status': validation_report['summary']['status'],
    'circular_dependencies': len(dependency_report['risk_analysis']['circular_dependencies']),
    'critical_path_length': len(dependency_report['critical_path']),
    'high_risk_epics': len(dependency_report['risk_analysis']['high_risk_epics'])
}

# 保存综合统计报告
with open('reports/latest_summary.json', 'w') as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

print('✅ 统计报告已生成')
"

# 5. 输出最终结果
echo ""
echo "📋 校验完成 - 最终结果"
echo "================================================"

# 读取并显示综合统计
if [ -f "reports/latest_summary.json" ]; then
    python3 -c "
import json
with open('reports/latest_summary.json', 'r') as f:
    summary = json.load(f)

print(f'📊 总EPIC数量: {summary[\"total_epics\"]}')
print(f'🔍 校验状态: {summary[\"validation_status\"]}')
print(f'🔗 总依赖关系: {summary[\"dependency_summary\"][\"total_dependencies\"]}')
print(f'⚠️ 循环依赖: {summary[\"circular_dependencies\"]}')
print(f'🎯 关键路径长度: {summary[\"critical_path_length\"]}')
print(f'🚨 高风险EPIC: {summary[\"high_risk_epics\"]}')
"

    # 检查是否有错误
    if [ "$(python3 -c "import json; print(json.load(open('reports/latest_summary.json'))['validation_status'])")" = "FAIL" ]; then
        echo ""
        echo "❌ 校验失败! 请查看详细报告:"
        echo "   - reports/latest_validation_report.json"
        echo "   - reports/latest_dependency_analysis.json"
        exit 1
    else
        echo ""
        echo "🎉 所有校验通过! 需求文档符合标准规范。"
    fi
else
    echo "❌ 错误: 无法生成统计报告"
    exit 1
fi

echo ""
echo "📄 生成的文件:"
echo "   - reports/latest_validation_report.json (需求校验报告)"
echo "   - reports/latest_dependency_analysis.json (依赖分析报告)"
echo "   - reports/latest_summary.json (综合统计报告)"
echo "   - docs/diagrams/dependency_graph.mmd (Mermaid依赖图)"

echo ""
echo "🎯 建议下一步:"
echo "   1. 查看生成的报告文件"
echo "   2. 将Mermaid图集成到文档中"
echo "   3. 根据风险分析结果优化EPIC依赖关系"
echo "   4. 将自动化校验集成到CI/CD流程中"

echo ""
echo "✅ 需求文档自动化校验完成!"