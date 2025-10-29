#!/usr/bin/env python3
"""
从enhanced YAML文件中提取EPIC信息并更新系统概览
"""

import yaml
from pathlib import Path
import json

def extract_epic_info():
    """提取所有enhanced YAML文件中的EPIC信息"""
    epic_files = list(Path('requirements/epics').glob('*-enhanced.yaml'))
    epics = []

    for epic_file in epic_files:
        try:
            with open(epic_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if data and 'requirement' in data:
                req = data['requirement']
                epic_info = {
                    'id': req.get('id', ''),
                    'module': req.get('module', ''),
                    'title': req.get('title', ''),
                    'type': req.get('type', ''),
                    'priority': req.get('priority', ''),
                    'complexity': req.get('complexity', ''),
                    'story_points': req.get('story_points', 0),
                }

                # 从metadata中提取更多信息
                metadata = req.get('metadata', {})
                epic_info.update({
                    'epic': metadata.get('epic', ''),
                    'status': metadata.get('status', 'draft'),
                    'author': metadata.get('author', ''),
                    'reviewers': metadata.get('reviewers', []),
                    'tags': metadata.get('tags', []),
                    'updated_at': metadata.get('updated_at', ''),
                })

                # 从overview中提取业务价值
                overview = req.get('overview', {})
                epic_info['business_value'] = overview.get('business_value', '')

                # 从technical_requirements中估算工期
                tech_req = req.get('technical_requirements', {})
                features = tech_req.get('features', [])
                estimated_weeks = max(1, len(features) // 2 + 1)
                epic_info['estimated_weeks'] = estimated_weeks

                epics.append(epic_info)

        except Exception as e:
            print(f"错误: 无法解析 {epic_file}: {e}")

    # 按优先级排序
    priority_order = {'P0': 1, 'P1': 2, 'P2': 3, 'P3': 4}
    epics.sort(key=lambda x: (priority_order.get(x['priority'], 5), x['id']))

    return epics

def generate_system_overview(epics):
    """生成系统概览的EPIC汇总矩阵"""
    print("## 📊 EPIC汇总矩阵")
    print("")
    print("| EPIC ID | 模块名称 | 优先级 | Story Points | 状态 | 负责人 | 预计工期 | 核心价值 |")
    print("|---------|----------|--------|--------------|------|--------|----------|----------|")

    for epic in epics:
        module_name = epic['title'][:20] + "..." if len(epic['title']) > 20 else epic['title']
        business_value = epic['business_value'][:15] + "..." if len(epic['business_value']) > 15 else epic['business_value']
        reviewers = ', '.join(epic['reviewers']) if epic['reviewers'] else 'Bruno Gao'

        print(f"| {epic['id']} | {module_name} | {epic['priority']} | {epic['story_points']} | {epic['status']} | {reviewers} | {epic['estimated_weeks']}周 | {business_value} |")

def generate_epic_categorization(epics):
    """生成EPIC分类"""
    # 按模块分组
    module_groups = {}
    for epic in epics:
        module = epic['module']
        if module not in module_groups:
            module_groups[module] = []
        module_groups[module].append(epic)

    print("\n## 🏗️ 系统架构分层")
    print("")

    # 基础设施层
    infra_modules = ['user_management', 'configuration', 'infrastructure', 'monitoring', 'security']
    core_modules = ['task_management', 'workflow_engine', 'collaboration_platform']
    ai_modules = ['ai_execution_engine', 'ai_model_management', 'ai_quality_assurance', 'ai_analytics']
    integration_modules = ['integration_platform']

    print("### 基础设施层 (Infrastructure Layer)")
    for module in infra_modules:
        if module in module_groups:
            for epic in module_groups[module]:
                short_id = epic['id'].replace('REQ-EPIC-', '').replace('-001', '').replace('-002', '').replace('-003', '').replace('-004', '')
                print(f"- **{epic['title']}** ({short_id})")

    print("\n### 核心业务层 (Core Business Layer)")
    for module in core_modules:
        if module in module_groups:
            for epic in module_groups[module]:
                short_id = epic['id'].replace('REQ-EPIC-', '').replace('-001', '').replace('-002', '')
                print(f"- **{epic['title']}** ({short_id})")

    print("\n### AI能力层 (AI Capabilities Layer)")
    for module in ai_modules:
        if module in module_groups:
            for epic in module_groups[module]:
                short_id = epic['id'].replace('REQ-EPIC-', '').replace('-001', '').replace('-002', '').replace('-003', '').replace('-004', '')
                print(f"- **{epic['title']}** ({short_id})")

    print("\n### 集成扩展层 (Integration & Extension Layer)")
    for module in integration_modules:
        if module in module_groups:
            for epic in module_groups[module]:
                short_id = epic['id'].replace('REQ-EPIC-', '').replace('-001', '')
                print(f"- **{epic['title']}** ({short_id})")

if __name__ == "__main__":
    print("🔍 提取enhanced EPIC信息...")
    epics = extract_epic_info()

    print(f"\n📊 找到 {len(epics)} 个EPIC:")
    for epic in epics:
        print(f"  - {epic['id']}: {epic['title']}")

    print("\n" + "="*60)
    generate_system_overview(epics)
    generate_epic_categorization(epics)

    # 保存JSON格式供其他工具使用
    with open('reports/extracted_epics.json', 'w', encoding='utf-8') as f:
        json.dump(epics, f, indent=2, ensure_ascii=False)

    print(f"\n📄 EPIC信息已保存到: reports/extracted_epics.json")