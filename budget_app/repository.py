"""저장소 계층: JSONL 파일을 읽고 쓰는 일만 한다.

- transactions.jsonl : 거래 (한 줄 = 거래 하나)
- categories.jsonl   : 카테고리 (한 줄 = {"name": ...})
- budgets.jsonl      : 월 예산 (한 줄 = {"month": ..., "amount": ...})
"""

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Iterator

from .decorators import AppError
from .models import Transaction

DEFAULT_CATEGORIES = ["food", "transport", "rent", "salary", "etc"]


def _prepare(data_dir: Path, filename: str) -> Path:
    """저장 폴더가 없으면 만들고, 파일 경로를 돌려준다."""
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / filename


def _read_jsonl(path: Path) -> list[dict]:
    """작은 파일(카테고리·예산)용: 한 번에 전부 읽는다."""
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    """임시 파일에 전부 쓴 뒤 원본과 한 번에 바꿔치기한다(원자적 교체).

    쓰는 도중 프로그램이 죽어도 원본 파일은 그대로 남는다.
    """
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())  # 디스크에 실제로 다 쓴 뒤에 교체한다
    os.replace(tmp, path)


class TransactionRepository:
    """거래 파일(transactions.jsonl)을 다룬다."""

    def __init__(self, data_dir: Path) -> None:
        self.path = _prepare(data_dir, "transactions.jsonl")
        self.path.touch(exist_ok=True)

    def iter_all(self) -> Iterator[Transaction]:
        with self.path.open(encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                if not line.strip():
                    continue
                try:
                    tx = Transaction(**json.loads(line))
                except (json.JSONDecodeError, TypeError):
                    raise AppError(f"{self.path} {line_no}번째 줄이 손상되었습니다.",
                                   "그 줄을 고치거나 지운 뒤 다시 실행하세요.")
                yield tx

    def append(self, tx: Transaction) -> None:
        """거래 한 건을 파일 끝에 한 줄 추가한다."""
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(tx), ensure_ascii=False) + "\n")

    def next_id(self) -> str:
        """지금까지 나온 가장 큰 번호 + 1로 새 id를 만든다. 예: TX-000013"""
        last = 0
        for tx in self.iter_all():
            last = max(last, int(tx.id.split("-")[1]))
        return f"TX-{last + 1:06d}"

    def rewrite(self, transactions: Iterable[Transaction]) -> None:
        """수정·삭제 후의 거래들로 파일 전체를 안전하게 다시 쓴다."""
        _write_jsonl(self.path, (asdict(tx) for tx in transactions))


class CategoryStore:
    """카테고리 파일(categories.jsonl)을 다룬다."""

    def __init__(self, data_dir: Path) -> None:
        self.path = _prepare(data_dir, "categories.jsonl")
        if not self.path.exists():  # 첫 실행: 기본 카테고리 자동 생성
            self.save(DEFAULT_CATEGORIES)

    def load(self) -> list[str]:
        return [row["name"] for row in _read_jsonl(self.path)]

    def save(self, names: list[str]) -> None:
        _write_jsonl(self.path, ({"name": n} for n in names))


class BudgetStore:
    """월 예산 파일(budgets.jsonl)을 다룬다."""

    def __init__(self, data_dir: Path) -> None:
        self.path = _prepare(data_dir, "budgets.jsonl")
        self.path.touch(exist_ok=True)

    def load(self) -> dict[str, int]:
        return {row["month"]: row["amount"] for row in _read_jsonl(self.path)}

    def save(self, budgets: dict[str, int]) -> None:
        _write_jsonl(self.path, ({"month": m, "amount": a} for m, a in budgets.items()))
