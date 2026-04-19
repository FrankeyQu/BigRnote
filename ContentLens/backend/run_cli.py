#!/usr/bin/env python
"""
ContentLens CLI 工具
后台管理和数据采集命令行工具

使用方法:
    python run_cli.py --help
    python run_cli.py status
    python run_cli.py database --stats
    python run_cli.py collect --categories
    python run_cli.py collect --category -c 美妆 -p xhs
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli.main import cli

if __name__ == '__main__':
    cli()
