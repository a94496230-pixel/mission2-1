"""서비스 계층: 규칙(검증), 검색, 요약, 예산, 카테고리, import/export를 처리한다.

파일을 직접 열지 않고 저장소(repository)에게 맡긴다.
화면 입출력(input/print)은 하지 않고 CLI에게 맡긴다.
"""

import csv
from itertools import chain
from dataclasses import replace
from datetime import datetime
from heapq import nlargest
from pathlib import Path
from typing import Iterator

from .decorators import AppError
from .models import Transaction
from .repository import BudgetStore, CategoryStore, TransactionRepository

TYPES = ("income", "expense")
CSV_FIELDS = ["date", "type", "category", "amount", "memo", "tags"]


# ── 입력 검증: 잘못된 값이면 원인 + 힌트를 담은 AppError를 던진다 ──

def _check_format(text: str, fmt: str, label: str, shape: str, example: str) -> str:
    """달력에 있는 값이고, 자릿수까지 맞는지(2024-1 X, 2024-01 O) 검사한다."""
    text = text.strip()
    try:
        ok = datetime.strptime(text, fmt).strftime(fmt) == text
    except ValueError:
        ok = False
    if not ok:
        raise AppError(f"{label} 형식이 올바르지 않습니다 ({shape}).", f"예: {example}")
    return text


def validate_date(text: str) -> str:
    return _check_format(text, "%Y-%m-%d", "날짜", "YYYY-MM-DD", "2024-01-15")


def validate_month(text: str) -> str:
    return _check_format(text, "%Y-%m", "월", "YYYY-MM", "2024-01")


def validate_type(text: str) -> str:
    value = text.strip().lower()
    if value not in TYPES:
        raise AppError(f"허용되지 않은 타입입니다: {text}", "income 또는 expense 중 하나를 입력하세요.")
    return value


def validate_amount(text: str | int) -> int:
    text = str(text).strip()
    if not (text.isascii() and text.isdigit()) or int(text) == 0:
        raise AppError(f"금액은 양의 정수여야 합니다: {text}", "예: 15000 (쉼표·소수점·부호 없이)")
    return int(text)


def clean_memo(text: str) -> str:
    """줄바꿈·연속 공백을 공백 하나로 바꾼다(표가 깨지지 않게)."""
    return " ".join(text.split())


def parse_tags(text: str) -> list[str]:
    return [t.strip() for t in text.split(",") if t.strip()]


def newest_first(tx: Transaction) -> tuple[str, str]:
    """최신순 정렬 기준: 날짜가 같으면 나중에 만든 id가 먼저."""
    return (tx.date, tx.id)


class BudgetService:
    def __init__(self, data_dir: Path) -> None:
        self.transactions = TransactionRepository(data_dir)
        self.categories = CategoryStore(data_dir)
        self.budgets = BudgetStore(data_dir)
        self.category_names = self.categories.load()  # 한 번만 읽고 계속 쓴다
        # 거래의 각 필드를 검사·정리하는 함수 (add, import, update가 함께 쓴다)
        self.validators = {
            "date": validate_date, "type": validate_type,
            "category": self.validate_category, "amount": validate_amount,
            "memo": clean_memo, "tags": parse_tags,
        }

    def _validated(self, **fields: str) -> dict:
        """받은 필드만 검사해서 정리된 값으로 돌려준다."""
        return {name: self.validators[name](value) for name, value in fields.items()}

    # ── 카테고리 ──

    def validate_category(self, name: str) -> str:
        name = name.strip()
        if name not in self.category_names:
            raise AppError(
                f"등록되지 않은 카테고리입니다: {name}",
                f"등록된 카테고리: {', '.join(self.category_names)} / 새로 만들려면 category add",
            )
        return name

    def list_categories(self) -> list[str]:
        return self.category_names

    def require_categories(self) -> None:
        """카테고리 파일이 비어 있으면 거래 추가를 막는다."""
        if not self.category_names:
            raise AppError("등록된 카테고리가 없습니다.", "category add로 카테고리를 먼저 등록하세요.")

    def add_category(self, name: str) -> None:
        name = name.strip()
        if not name:
            raise AppError("카테고리명이 비어 있습니다.", "예: food")
        if name in self.category_names:
            raise AppError(f"이미 있는 카테고리입니다: {name}", "category list로 목록을 확인하세요.")
        self.category_names.append(name)
        self.categories.save(self.category_names)

    def remove_category(self, name: str) -> None:
        name = self.validate_category(name)
        used = sum(1 for tx in self.transactions.iter_all() if tx.category == name)
        if used:
            raise AppError(
                f"'{name}' 카테고리를 쓰는 거래가 {used}건 있어 삭제할 수 없습니다.",
                "해당 거래의 카테고리를 update로 바꾸거나 delete한 뒤 다시 시도하세요.",
            )
        self.category_names.remove(name)
        self.categories.save(self.category_names)

    # ── 거래 추가 ──

    def add(self, date: str, type_: str, category: str, amount: str | int,
            memo: str = "", tags: str = "") -> Transaction:
        tx = Transaction(id=self.transactions.next_id(), **self._validated(
            date=date, type=type_, category=category, amount=amount, memo=memo, tags=tags))
        self.transactions.append(tx)
        return tx

    # ── 조회·검색 (제너레이터로 한 건씩 흘려보낸다) ──

    def latest(self, limit: int) -> list[Transaction]:
        """최신 limit건만 남기며 훑는다. 파일 전체를 리스트로 올리지 않는다."""
        return nlargest(limit, self.transactions.iter_all(), key=newest_first)

    def filter(self, date_from: str | None = None, date_to: str | None = None,
               month: str | None = None, category: str | None = None,
               type_: str | None = None, q: str | None = None,
               tag: str | None = None) -> Iterator[Transaction]:
        """조건을 먼저 검사한 뒤, 조건에 맞는 거래만 하나씩 내보내는 제너레이터를 돌려준다."""
        date_from = validate_date(date_from) if date_from else None
        date_to = validate_date(date_to) if date_to else None
        month = validate_month(month) if month else None
        type_ = validate_type(type_) if type_ else None

        def matches(tx: Transaction) -> bool:
            return ((not date_from or tx.date >= date_from)
                    and (not date_to or tx.date <= date_to)
                    and (not month or tx.date.startswith(month))
                    and (not category or tx.category == category)
                    and (not type_ or tx.type == type_)
                    and (not q or q.lower() in tx.memo.lower())
                    and (not tag or tag in tx.tags))

        return (tx for tx in self.transactions.iter_all() if matches(tx))

    def search(self, **conditions: str | None) -> list[Transaction]:
        """조건에 맞는 거래만 모아 최신순으로 정렬한다."""
        return sorted(self.filter(**conditions), key=newest_first, reverse=True)

    # ── 수정·삭제 (임시 파일에 쓰고 교체: repository.rewrite) ──

    def _find(self, tx_id: str) -> Transaction:
        for tx in self.transactions.iter_all():
            if tx.id == tx_id:
                return tx
        raise AppError(f"없는 데이터입니다: id={tx_id}", "list나 search로 id를 확인하세요.")

    def update(self, tx_id: str, **fields: str | None) -> Transaction:
        """옵션으로 받은 필드(None이 아닌 것)만 검사해서 바꾼다."""
        old = self._find(tx_id)
        changes = self._validated(**{k: v for k, v in fields.items() if v is not None})
        if not changes:
            raise AppError("바꿀 항목이 없습니다.", "예: update --id TX-000001 --amount 20000")
        new = replace(old, **changes)
        self.transactions.rewrite(new if tx.id == tx_id else tx for tx in self.transactions.iter_all())
        return new

    def delete(self, tx_id: str) -> None:
        self._find(tx_id)
        self.transactions.rewrite(tx for tx in self.transactions.iter_all() if tx.id != tx_id)

    # ── 예산·요약 ──

    def set_budget(self, month: str, amount: str | int) -> tuple[str, int]:
        month, value = validate_month(month), validate_amount(amount)
        budgets = self.budgets.load()
        budgets[month] = value
        self.budgets.save(budgets)
        return month, value

    def list_budgets(self) -> dict[str, int]:
        return dict(sorted(self.budgets.load().items()))

    def summary(self, month: str, top: int) -> dict | None:
        """해당 월의 합계를 계산한다. 거래가 없으면 None."""
        month = validate_month(month)
        income = expense = count = 0
        by_category: dict[str, int] = {}
        for tx in self.filter(month=month):
            count += 1
            if tx.type == "income":
                income += tx.amount
            else:
                expense += tx.amount
                by_category[tx.category] = by_category.get(tx.category, 0) + tx.amount
        if count == 0:
            return None
        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
            "top": sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)[:top],
            "budget": self.budgets.load().get(month),
        }

    # ── import / export (CSV) ──

    def import_csv(self, path: Path) -> tuple[int, list[str]]:
        """CSV 거래를 일괄 등록한다. (등록 수, 건너뛴 줄과 이유) 반환.

        파일을 끝까지 읽고 검사한 뒤에 한 번에 저장한다(중간에 실패하면 아무것도 저장하지 않음).
        """
        if not path.exists():
            raise AppError(f"파일을 찾을 수 없습니다: {path}", "경로와 파일명을 확인하세요.")
        new_txs, skipped = [], []
        next_no = int(self.transactions.next_id().split("-")[1])
        try:
            with path.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                missing = set(CSV_FIELDS[:4]) - set(reader.fieldnames or [])
                if missing:
                    raise AppError(f"CSV에 필수 컬럼이 없습니다: {', '.join(sorted(missing))}",
                                   f"헤더 예: {','.join(CSV_FIELDS)}")
                for row in reader:
                    try:
                        fields = self._validated(**{k: row.get(k) or "" for k in CSV_FIELDS})
                    except AppError as e:
                        skipped.append(f"{reader.line_num}번째 줄: {e}")
                        continue
                    new_txs.append(Transaction(id=f"TX-{next_no + len(new_txs):06d}", **fields))
        except UnicodeDecodeError:
            raise AppError(f"UTF-8 파일이 아닙니다: {path}", "엑셀이라면 'CSV UTF-8' 형식으로 다시 저장하세요.")
        if new_txs:
            self.transactions.rewrite(chain(self.transactions.iter_all(), new_txs))
        return len(new_txs), skipped

    def export_csv(self, path: Path, month: str | None = None,
                   date_from: str | None = None, date_to: str | None = None) -> int:
        """조건에 맞는 거래를 CSV로 저장하고 건수를 반환한다."""
        if not (month or date_from or date_to):
            raise AppError("내보낼 기간 조건이 없습니다.",
                           "--month YYYY-MM 또는 --from YYYY-MM-DD --to YYYY-MM-DD 를 지정하세요.")
        rows = self.filter(date_from=date_from, date_to=date_to, month=month)  # 여기서 조건 검사
        count = 0
        try:
            f = path.open("w", encoding="utf-8", newline="")
        except OSError:
            raise AppError(f"파일을 만들 수 없습니다: {path}", "폴더가 있는지, 파일이 다른 프로그램에서 열려 있지 않은지 확인하세요.")
        with f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for tx in rows:
                writer.writerow({"date": tx.date, "type": tx.type, "category": tx.category,
                                 "amount": tx.amount, "memo": tx.memo, "tags": ",".join(tx.tags)})
                count += 1
        return count
