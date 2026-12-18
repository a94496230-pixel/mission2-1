"""서비스 계층: 규칙(검증), 검색, 요약, 예산, 카테고리, import/export를 처리한다.

파일을 직접 열지 않고 저장소(repository)에게 맡긴다.
화면 입출력(input/print)은 하지 않고 CLI에게 맡긴다.
"""

import csv
from dataclasses import replace
from datetime import datetime
from heapq import nlargest
from pathlib import Path
from typing import Iterator

from .errors import AppError
from .models import Transaction
from .repository import BudgetStore, CategoryStore, TransactionRepository

TYPES = ("income", "expense")
CSV_FIELDS = ["date", "type", "category", "amount", "memo", "tags"]


# ── 입력 검증: 잘못된 값이면 원인 + 힌트를 담은 AppError를 던진다 ──

def validate_date(text: str) -> str:
    try:
        datetime.strptime(text.strip(), "%Y-%m-%d")
    except ValueError:
        raise AppError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).", "예: 2024-01-15")
    return text.strip()


def validate_month(text: str) -> str:
    try:
        datetime.strptime(text.strip(), "%Y-%m")
    except ValueError:
        raise AppError("월 형식이 올바르지 않습니다 (YYYY-MM).", "예: 2024-01")
    return text.strip()


def validate_type(text: str) -> str:
    value = text.strip().lower()
    if value not in TYPES:
        raise AppError(f"허용되지 않은 타입입니다: {text}", "income 또는 expense 중 하나를 입력하세요.")
    return value


def validate_amount(text: str | int) -> int:
    try:
        value = int(str(text).strip())
    except ValueError:
        raise AppError(f"금액은 숫자여야 합니다: {text}", "예: 15000 (쉼표 없이 정수)")
    if value <= 0:
        raise AppError("금액은 0보다 커야 합니다.", "양수를 입력하세요. 예: 15000")
    return value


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

    # ── 카테고리 ──

    def validate_category(self, name: str) -> str:
        name = name.strip()
        names = self.categories.load()
        if name not in names:
            raise AppError(
                f"등록되지 않은 카테고리입니다: {name}",
                f"등록된 카테고리: {', '.join(names)} / 새로 만들려면 category add",
            )
        return name

    def list_categories(self) -> list[str]:
        return self.categories.load()

    def add_category(self, name: str) -> None:
        name = name.strip()
        if not name:
            raise AppError("카테고리명이 비어 있습니다.", "예: food")
        names = self.categories.load()
        if name in names:
            raise AppError(f"이미 있는 카테고리입니다: {name}", "category list로 목록을 확인하세요.")
        self.categories.save(names + [name])

    def remove_category(self, name: str) -> None:
        name = self.validate_category(name)
        used = sum(1 for tx in self.transactions.iter_all() if tx.category == name)
        if used:
            raise AppError(
                f"'{name}' 카테고리를 쓰는 거래가 {used}건 있어 삭제할 수 없습니다.",
                "해당 거래의 카테고리를 update로 바꾸거나 delete한 뒤 다시 시도하세요.",
            )
        self.categories.save([n for n in self.categories.load() if n != name])

    # ── 거래 추가 ──

    def add(self, date: str, type_: str, category: str, amount: int,
            memo: str = "", tags: list[str] | None = None) -> Transaction:
        tx = Transaction(
            id=self.transactions.next_id(),
            date=validate_date(date),
            type=validate_type(type_),
            category=self.validate_category(category),
            amount=validate_amount(amount),
            memo=memo.strip(),
            tags=tags or [],
        )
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
        """조건에 맞는 거래만 하나씩 내보내는 제너레이터."""
        if date_from:
            date_from = validate_date(date_from)
        if date_to:
            date_to = validate_date(date_to)
        if month:
            month = validate_month(month)
        if type_:
            type_ = validate_type(type_)
        for tx in self.transactions.iter_all():
            if date_from and tx.date < date_from:
                continue
            if date_to and tx.date > date_to:
                continue
            if month and not tx.date.startswith(month):
                continue
            if category and tx.category != category:
                continue
            if type_ and tx.type != type_:
                continue
            if q and q.lower() not in tx.memo.lower():
                continue
            if tag and tag not in tx.tags:
                continue
            yield tx

    def search(self, **conditions: str | None) -> list[Transaction]:
        """조건에 맞는 거래만 모아 최신순으로 정렬한다."""
        return sorted(self.filter(**conditions), key=newest_first, reverse=True)

    # ── 수정·삭제 (임시 파일에 쓰고 교체: repository.rewrite) ──

    def _find(self, tx_id: str) -> Transaction:
        for tx in self.transactions.iter_all():
            if tx.id == tx_id:
                return tx
        raise AppError(f"없는 데이터입니다: id={tx_id}", "list나 search로 id를 확인하세요.")

    def update(self, tx_id: str, date: str | None = None, type_: str | None = None,
               category: str | None = None, amount: str | None = None,
               memo: str | None = None, tags: str | None = None) -> Transaction:
        old = self._find(tx_id)
        changes: dict = {}
        if date is not None:
            changes["date"] = validate_date(date)
        if type_ is not None:
            changes["type"] = validate_type(type_)
        if category is not None:
            changes["category"] = self.validate_category(category)
        if amount is not None:
            changes["amount"] = validate_amount(amount)
        if memo is not None:
            changes["memo"] = memo.strip()
        if tags is not None:
            changes["tags"] = parse_tags(tags)
        if not changes:
            raise AppError("바꿀 항목이 없습니다.", "예: update --id TX-000001 --amount 20000")
        new = replace(old, **changes)
        self.transactions.rewrite(
            new if tx.id == tx_id else tx for tx in self.transactions.iter_all()
        )
        return new

    def delete(self, tx_id: str) -> None:
        self._find(tx_id)
        self.transactions.rewrite(tx for tx in self.transactions.iter_all() if tx.id != tx_id)

    # ── 예산·요약 ──

    def set_budget(self, month: str, amount: str | int) -> int:
        month = validate_month(month)
        value = validate_amount(amount)
        budgets = self.budgets.load()
        budgets[month] = value
        self.budgets.save(budgets)
        return value

    def list_budgets(self) -> dict[str, int]:
        return dict(sorted(self.budgets.load().items()))

    def summary(self, month: str, top: int) -> dict | None:
        """해당 월의 합계를 계산한다. 거래가 없으면 None."""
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
        top_items = sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)[:top]
        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
            "top": top_items,
            "budget": self.budgets.load().get(month),
        }

    # ── import / export (CSV) ──

    def import_csv(self, path: Path) -> tuple[int, int, list[str]]:
        """CSV 거래를 일괄 등록한다. (등록 수, 건너뛴 수, 건너뛴 이유) 반환."""
        if not path.exists():
            raise AppError(f"파일을 찾을 수 없습니다: {path}", "경로와 파일명을 확인하세요.")
        imported, skipped, reasons = 0, 0, []
        next_no = int(self.transactions.next_id().split("-")[1])
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = {"date", "type", "category", "amount"} - set(reader.fieldnames or [])
            if missing:
                raise AppError(
                    f"CSV에 필수 컬럼이 없습니다: {', '.join(sorted(missing))}",
                    "헤더 예: date,type,category,amount,memo,tags",
                )
            for line_no, row in enumerate(reader, start=2):
                try:
                    tx = Transaction(
                        id=f"TX-{next_no:06d}",
                        date=validate_date(row["date"] or ""),
                        type=validate_type(row["type"] or ""),
                        category=self.validate_category(row["category"] or ""),
                        amount=validate_amount(row["amount"] or ""),
                        memo=(row.get("memo") or "").strip(),
                        tags=parse_tags(row.get("tags") or ""),
                    )
                except AppError as e:
                    skipped += 1
                    reasons.append(f"{line_no}번째 줄: {e}")
                    continue
                self.transactions.append(tx)
                next_no += 1
                imported += 1
        return imported, skipped, reasons

    def export_csv(self, path: Path, month: str | None = None,
                   date_from: str | None = None, date_to: str | None = None) -> int:
        """조건에 맞는 거래를 CSV로 저장하고 건수를 반환한다."""
        if not (month or date_from or date_to):
            raise AppError("내보낼 기간 조건이 없습니다.",
                           "--month YYYY-MM 또는 --from YYYY-MM-DD --to YYYY-MM-DD 를 지정하세요.")
        # 파일을 만들기 전에 조건부터 검사한다(잘못된 조건으로 빈 파일이 생기지 않게).
        month = validate_month(month) if month else None
        date_from = validate_date(date_from) if date_from else None
        date_to = validate_date(date_to) if date_to else None
        count = 0
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for tx in self.filter(date_from=date_from, date_to=date_to, month=month):
                writer.writerow({
                    "date": tx.date, "type": tx.type, "category": tx.category,
                    "amount": tx.amount, "memo": tx.memo, "tags": ",".join(tx.tags),
                })
                count += 1
        return count
