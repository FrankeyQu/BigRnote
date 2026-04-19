"""
ContentLens CLI 入口点

使用方法:
    python -m cli --help
    python -m cli status
    python -m cli database --stats
    python -m cli collect --categories
    python -m cli collect --category -c 美妆 -p xhs
"""
from cli.main import cli

if __name__ == '__main__':
    cli()
