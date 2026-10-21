#!/usr/bin/env python3
"""Mini Redis 진입점 스크립트."""

import sys
import os

# 현재 디렉토리를 모듈 검색 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mini_redis.cli import repl

if __name__ == "__main__":
    repl()
