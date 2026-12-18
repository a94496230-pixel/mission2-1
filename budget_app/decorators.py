"""공통 관심사: 모든 명령에 똑같이 필요한 오류 처리를 한곳에 모은다."""

import sys
from typing import Callable

from .errors import AppError


# ── 핵심 코드 
def handle_errors(func: Callable) -> Callable:
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AppError as e:
            print(f"[오류] {e}")
            if e.hint:
                print(f"[힌트] {e.hint}")
            sys.exit(1)
        except Exception as e:
            print(f"[오류] 예상하지 못한 문제가 생겼습니다: {e}")
            print("[힌트] 입력값과 data 폴더의 파일을 확인하세요.")
            sys.exit(2)
    return wrapper