#!/usr/bin/env python3
"""
AI执行平台主入口脚本
提供统一的CLI界面来执行各种操作
"""

import sys
import os
import click
import subprocess
from pathlib import Path
from typing import Optional

# 添加项目根目录到Python路径
base_dir = Path(__file__).parent.parent
sys.path.insert(0, str(base_dir))

@click.group()
@click.version_option(version="2.0.0", prog_name="AI执行平台")
def cli():
    """
    LJWX-Stock AI执行平台

    从需求到Claude可执行任务的全链路工程化体系
    """
    pass

@cli.command()
@click.option('--requirement', '-r', type=click.Path(exists=True),
              help='需求文件路径 (YAML格式)')
@click.option('--parallel', is_flag=True, help='并行执行任务')
@click.option('--max-concurrent', default=3, help='最大并发任务数')
@click.option('--stage', help='执行特定阶段')
@click.option('--stage-input', help='阶段输入文件')
def run(requirement: Optional[str], parallel: bool, max_concurrent: int,
        stage: Optional[str], stage_input: Optional[str]):
    """运行完整的8阶段流水线或特定阶段"""

    pipeline_script = base_dir / 'tools' / 'pipeline' / 'pipeline_orchestrator.py'

    if not pipeline_script.exists():
        click.echo("❌ 流水线脚本不存在", err=True)
        return

    cmd = [sys.executable, str(pipeline_script)]

    if requirement:
        cmd.extend(['--requirement', requirement])
    if parallel:
        cmd.append('--parallel')
        cmd.extend(['--max-concurrent', str(max_concurrent)])
    if stage:
        cmd.extend(['--stage', stage])
    if stage_input:
        cmd.extend(['--stage-input', stage_input])

    try:
        click.echo("🚀 启动AI执行流水线...")
        subprocess.run(cmd, check=True)
        click.echo("✅ 流水线执行完成")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 流水线执行失败: {e}", err=True)
    except FileNotFoundError:
        click.echo("❌ Python解释器未找到", err=True)

@cli.command()
@click.option('--input', '-i', type=click.Path(exists=True), required=True,
              help='输入需求文件路径')
@click.option('--output', '-o', type=click.Path(),
              help='输出目录路径 (默认: development/tasks/)')
@click.option('--reviewers', help='审核人员列表 (逗号分隔)')
@click.option('--quality', default='standard',
              type=click.Choice(['strict', 'standard', 'relaxed']),
              help='质量要求级别')
def generate(input: str, output: Optional[str], reviewers: Optional[str],
             quality: str):
    """基于需求生成执行契约"""

    contract_script = base_dir / 'utils' / 'generate_execution_contract.py'

    if not contract_script.exists():
        click.echo("❌ 契约生成脚本不存在", err=True)
        return

    cmd = [sys.executable, str(contract_script)]
    cmd.extend(['--req', input])

    if output:
        cmd.extend(['--output', output])
    if reviewers:
        cmd.extend(['--reviewers'] + reviewers.split(','))
    cmd.extend(['--quality', quality])

    try:
        click.echo("📄 生成执行契约...")
        subprocess.run(cmd, check=True)
        click.echo("✅ 契约生成完成")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 契约生成失败: {e}", err=True)

@cli.command()
@click.option('--contract', '-c', type=click.Path(exists=True), multiple=True,
              help='执行契约文件路径 (可多个)')
@click.option('--parallel', is_flag=True, help='并行执行任务')
def execute(contract: tuple, parallel: bool):
    """执行Claude任务"""

    executor_script = base_dir / 'tools' / 'execution-engine' / 'claude_executor.py'

    if not executor_script.exists():
        click.echo("❌ 执行器脚本不存在", err=True)
        return

    cmd = [sys.executable, str(executor_script)]

    if len(contract) == 1:
        cmd.extend(['--contract', contract[0]])
    else:
        cmd.extend(['--contracts'] + list(contract))

    if parallel:
        cmd.append('--parallel')

    try:
        click.echo("🤖 执行Claude任务...")
        subprocess.run(cmd, check=True)
        click.echo("✅ 任务执行完成")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 任务执行失败: {e}", err=True)

@cli.command()
@click.option('--contract', '-c', type=click.Path(exists=True), required=True,
              help='执行契约文件路径')
@click.option('--result', '-r', type=click.Path(exists=True), required=True,
              help='执行结果文件路径')
@click.option('--output', '-o', type=click.Path(),
              help='验证报告输出路径')
def validate(contract: str, result: str, output: Optional[str]):
    """验证任务执行结果"""

    validator_script = base_dir / 'tools' / 'validators' / 'process_gatekeeper.py'

    if not validator_script.exists():
        click.echo("❌ 验证器脚本不存在", err=True)
        return

    cmd = [sys.executable, str(validator_script)]
    cmd.extend(['--contract', contract])
    cmd.extend(['result', result])

    if output:
        cmd.extend(['--output', output])

    try:
        click.echo("🔍 验证执行结果...")
        subprocess.run(cmd, check=True)
        click.echo("✅ 验证完成")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 验证失败: {e}", err=True)

@cli.command()
def dashboard():
    """打开Web监控面板"""

    dashboard_path = base_dir / 'tools' / 'web' / 'execution_dashboard.html'

    if dashboard_path.exists():
        try:
            if os.name == 'nt':  # Windows
                os.startfile(dashboard_path)
            elif sys.platform == 'darwin':  # macOS
                subprocess.run(['open', str(dashboard_path)], check=True)
            else:  # Linux
                subprocess.run(['xdg-open', str(dashboard_path)], check=True)
            click.echo("🌐 监控面板已打开")
        except Exception as e:
            click.echo(f"❌ 无法打开监控面板: {e}", err=True)
    else:
        click.echo("❌ 监控面板文件不存在", err=True)

@cli.command()
def verify():
    """验证环境设置和工具链完整性"""

    verify_script = base_dir / 'scripts' / 'verify_setup.py'

    if not verify_script.exists():
        click.echo("❌ 验证脚本不存在", err=True)
        return

    try:
        click.echo("🔍 验证环境设置...")
        subprocess.run([sys.executable, str(verify_script)], check=True)
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 验证失败: {e}", err=True)

@cli.command()
def setup():
    """重新运行环境设置"""

    setup_script = base_dir / 'scripts' / 'setup.py'

    if not setup_script.exists():
        click.echo("❌ 设置脚本不存在", err=True)
        return

    try:
        click.echo("🔧 运行环境设置...")
        subprocess.run([sys.executable, str(setup_script)], check=True)
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ 设置失败: {e}", err=True)

@cli.command()
def status():
    """显示系统状态"""

    click.echo("📊 AI执行平台状态")
    click.echo("=" * 40)

    # 检查核心文件
    core_files = [
        'utils/generate_execution_contract.py',
        'tools/pipeline/pipeline_orchestrator.py',
        'tools/execution-engine/claude_executor.py',
        'tools/validators/process_gatekeeper.py',
        'prompts/design-mode-enhanced.md',
        'prompts/development-mode-enhanced.md',
        'prompts/review-mode-enhanced.md'
    ]

    click.echo("\n📁 核心文件状态:")
    for file_path in core_files:
        full_path = base_dir / file_path
        status = "✅" if full_path.exists() else "❌"
        click.echo(f"   {status} {file_path}")

    # 检查目录
    directories = [
        'requirements/raw',
        'requirements/parsed',
        'development/tasks',
        'reports',
        'results'
    ]

    click.echo("\n📂 目录状态:")
    for dir_path in directories:
        full_path = base_dir / dir_path
        status = "✅" if full_path.exists() else "❌"
        click.echo(f"   {status} {dir_path}")

    # 统计信息
    click.echo("\n📈 统计信息:")

    req_dir = base_dir / 'requirements' / 'raw'
    if req_dir.exists():
        req_count = len(list(req_dir.glob('*.yaml')))
        click.echo(f"   原始需求数: {req_count}")

    tasks_dir = base_dir / 'development' / 'tasks'
    if tasks_dir.exists():
        task_count = len(list(tasks_dir.glob('*.json')))
        click.echo(f"   任务契约数: {task_count}")

    reports_dir = base_dir / 'reports'
    if reports_dir.exists():
        report_count = len(list(reports_dir.glob('*.json')))
        click.echo(f"   报告数量: {report_count}")

@cli.command()
@click.argument('path', type=click.Path())
def docs(path: str):
    """查看文档"""

    if path == 'pipeline':
        doc_path = base_dir / 'docs' / 'process' / 'requirement-to-execution-pipeline.md'
    elif path == 'engine':
        doc_path = base_dir / 'docs' / 'engine' / 'claude-execution-engine-blueprint.md'
    elif path == 'readme':
        doc_path = base_dir / 'README.md'
    else:
        doc_path = base_dir / 'docs' / f'{path}.md'

    if doc_path.exists():
        try:
            if os.name == 'nt':  # Windows
                os.startfile(doc_path)
            elif sys.platform == 'darwin':  # macOS
                subprocess.run(['open', str(doc_path)], check=True)
            else:  # Linux
                subprocess.run(['xdg-open', str(doc_path)], check=True)
            click.echo(f"📖 文档已打开: {doc_path}")
        except Exception as e:
            click.echo(f"❌ 无法打开文档: {e}", err=True)
    else:
        click.echo(f"❌ 文档不存在: {doc_path}", err=True)
        click.echo("可用文档: pipeline, engine, readme")

if __name__ == '__main__':
    # 确保在正确的目录中
    os.chdir(base_dir)
    cli()