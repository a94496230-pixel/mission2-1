"""사용자에게 보여 줄 오류. 원인(message)과 해결 힌트(hint)를 함께 담는다."""


class AppError(Exception):
    def __init__(self, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.hint = hint
