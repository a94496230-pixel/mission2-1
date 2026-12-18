"""공통 관심사: 모든 명령에 똑같이 필요한 오류 처리를 한곳에 모은다."""

import sys
from typing import Callable


class AppError(Exception):
    """사용자에게 보여 줄 오류. 원인(message)과 해결 힌트(hint)를 함께 담는다."""

    def __init__(self, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.hint = hint


def print_error(e: AppError) -> None:
    """오류를 [오류] 원인 / [힌트] 해결 방법 형식으로 보여 준다."""
    print(f"[오류] {e}")
    if e.hint:
        print(f"[힌트] {e.hint}")


# ── 핵심 코드 ③
def handle_errors(func: Callable) -> Callable:
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AppError as e:
            print_error(e)
            sys.exit(1)
        except Exception as e:
            print_error(AppError(f"예상하지 못한 문제가 생겼습니다: {e}",
                                 "입력값과 data 폴더의 파일을 확인하세요."))
            sys.exit(2)
    return wrapper