"""Mini Redis 명령어 파서.

사용자 입력 문자열을 명령어 및 인자 토큰으로 분리합니다.
공백 구분 및 큰따옴표/작은따옴표로 감싸진 문자열(내부 공백 포함)을 안전하게 파싱합니다.
"""

import shlex
from typing import List


def tokenize(line: str) -> List[str]:
    """명령줄 문자열을 토큰 목록으로 파싱합니다.

    따옴표로 묶인 문자열(예: "Alice", "Hello World")은 하나의 인자로 보존됩니다.

    Args:
        line: 입력 커맨드 라인 문자열

    Returns:
        파싱된 인자 리스트

    Raises:
        ValueError: 닫히지 않은 따옴표 등 구문 오류 발생 시
    """
    if not line or not line.strip():
        return []

    try:
        return shlex.split(line.strip(), posix=True)
    except ValueError as exc:
        raise ValueError(f"ERR syntax error in quotation: {exc}") from exc
