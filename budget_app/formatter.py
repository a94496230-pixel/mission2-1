"""출력 포맷터: 결과를 칸이 맞는 표 문자열로 만든다(외부 라이브러리 없이).

한글·한자 같은 글자는 터미널에서 영어·숫자보다 2배 넓게 보인다.
그래서 글자 수(len)가 아니라 '화면에서 차지하는 칸 수'로 너비를 잰다.
"""

import unicodedata


def display_width(text: str) -> int:
    """화면 칸 수: 넓은 글자(W, F)는 2칸, 나머지는 1칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text: str, width: int, right: bool = False) -> str:
    """모자란 칸만큼 공백을 붙인다. right=True면 오른쪽 정렬(숫자용)."""
    gap = " " * (width - display_width(text))
    return gap + text if right else text + gap


def format_table(headers: list[str], rows: list[list[str]],
                 right_columns: frozenset[int] = frozenset()) -> str:
    """머리글 + 구분선 + 행들을 칸이 맞는 표로 만든다."""
    widths = [max(display_width(row[i]) for row in [headers, *rows])
              for i in range(len(headers))]

    def line(cells: list[str]) -> str:
        return " | ".join(
            pad(cell, width, i in right_columns)
            for i, (cell, width) in enumerate(zip(cells, widths))
        ).rstrip()

    separator = "-+-".join("-" * w for w in widths)
    return "\n".join([line(headers), separator, *(line(row) for row in rows)])
