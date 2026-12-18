"""CLI 계층: 명령과 옵션을 해석하고, 입력을 받고, 결과를 화면에 보여 준다.

계산과 규칙은 서비스(services)에게 맡긴다.
"""

import argparse
from pathlib import Path
from typing import Callable, TypeVar

from .decorators import handle_errors
from .errors import AppError
from .formatter import format_table
from .models import Transaction
from .services import (BudgetService, parse_tags, validate_amount, validate_date,
                       validate_type)

T = TypeVar("T")


# ── 화면 도우미 ──

def ask(prompt: str, check: Callable[[str], T]) -> T:
    """올바른 값이 들어올 때까지 다시 물어본다(재입력 요구)."""
    while True:
        try:
            return check(input(prompt))
        except EOFError:
            raise AppError("입력이 중단되었습니다.", "명령을 다시 실행하세요.")
        except AppError as e:
            print(f"[오류] {e}")
            if e.hint:
                print(f"[힌트] {e.hint}")


def format_tx(tx: Transaction) -> str:
    tags = " ".join(f"#{t}" for t in tx.tags)
    return " | ".join([tx.id, tx.date, f"{tx.type:<7}", tx.category, str(tx.amount), tx.memo, tags]).rstrip(" |")


def print_txs(txs: list[Transaction]) -> None:
    if not txs:
        print("(조건에 맞는 거래가 없습니다)")
        return
    headers = ["ID", "날짜", "타입", "카테고리", "금액", "메모", "태그"]
    rows = [[tx.id, tx.date, tx.type, tx.category, str(tx.amount), tx.memo,
             " ".join(f"#{t}" for t in tx.tags)] for tx in txs]
    print(format_table(headers, rows, right_columns=frozenset({4})))


def service_of(args: argparse.Namespace) -> BudgetService:
    return BudgetService(Path(args.data_dir))


# ── 명령 (모든 명령에 오류 처리 데코레이터를 붙인다) ──

@handle_errors
def cmd_add(args: argparse.Namespace) -> None:
    service = service_of(args)
    date = ask("날짜(YYYY-MM-DD): ", validate_date)
    type_ = ask("타입(income/expense): ", validate_type)
    category = ask("카테고리: ", service.validate_category)
    amount = ask("금액(양수): ", validate_amount)
    memo = input("메모(선택): ")
    tags = parse_tags(input("태그(쉼표로 구분, 없으면 엔터): "))
    tx = service.add(date, type_, category, amount, memo, tags)
    print(f"[저장 완료] id={tx.id}")


@handle_errors
def cmd_list(args: argparse.Namespace) -> None:
    if args.limit <= 0:
        raise AppError("--limit은 1 이상이어야 합니다.", "예: list --limit 5")
    print_txs(service_of(args).latest(args.limit))


@handle_errors
def cmd_search(args: argparse.Namespace) -> None:
    print_txs(service_of(args).search(
        date_from=args.date_from, date_to=args.date_to, category=args.category,
        type_=args.type, q=args.q, tag=args.tag,
    ))


@handle_errors
def cmd_summary(args: argparse.Namespace) -> None:
    if args.top <= 0:
        raise AppError("--top은 1 이상이어야 합니다.", "예: summary --month 2024-01 --top 3")
    result = service_of(args).summary(args.month, args.top)
    if result is None:
        print(f"{args.month}: 데이터 없음")
        return
    print(f"총 수입: {result['income']}원")
    print(f"총 지출: {result['expense']}원")
    print(f"잔액: {result['balance']}원")
    budget = result["budget"]
    if budget:
        rate = result["expense"] / budget * 100
        print(f"예산: {budget}원 (사용률 {rate:.1f}%)")
        if result["expense"] > budget:
            print(f"[경고] 예산을 {result['expense'] - budget}원 초과했습니다!")
    print()
    print(f"지출 TOP {args.top}")
    if not result["top"]:
        print("(지출 없음)")
    for rank, (category, total) in enumerate(result["top"], start=1):
        print(f"{rank}) {category} {total}원")


@handle_errors
def cmd_budget_set(args: argparse.Namespace) -> None:
    amount = service_of(args).set_budget(args.month, args.amount)
    print(f"[저장 완료] {args.month} 예산 {amount}원")


@handle_errors
def cmd_budget_list(args: argparse.Namespace) -> None:
    budgets = service_of(args).list_budgets()
    if not budgets:
        print("(설정된 예산이 없습니다)")
    for month, amount in budgets.items():
        print(f"- {month}: {amount}원")


@handle_errors
def cmd_category_add(args: argparse.Namespace) -> None:
    name = input("카테고리명: ").strip()
    service_of(args).add_category(name)
    print(f"[저장 완료] category={name}")


@handle_errors
def cmd_category_list(args: argparse.Namespace) -> None:
    for name in service_of(args).list_categories():
        print(f"- {name}")


@handle_errors
def cmd_category_remove(args: argparse.Namespace) -> None:
    name = input("삭제할 카테고리명: ").strip()
    service_of(args).remove_category(name)
    print(f"[삭제 완료] category={name}")


@handle_errors
def cmd_update(args: argparse.Namespace) -> None:
    tx = service_of(args).update(
        args.id, date=args.date, type_=args.type, category=args.category,
        amount=args.amount, memo=args.memo, tags=args.tags,
    )
    print(f"[수정 완료] {format_tx(tx)}")


@handle_errors
def cmd_delete(args: argparse.Namespace) -> None:
    service_of(args).delete(args.id)
    print(f"[삭제 완료] id={args.id}")


@handle_errors
def cmd_import(args: argparse.Namespace) -> None:
    imported, skipped, reasons = service_of(args).import_csv(Path(args.source))
    for reason in reasons:
        print(f"[건너뜀] {reason}")
    print(f"[완료] imported={imported}, skipped={skipped}")


@handle_errors
def cmd_export(args: argparse.Namespace) -> None:
    count = service_of(args).export_csv(
        Path(args.out), month=args.month, date_from=args.date_from, date_to=args.date_to,
    )
    print(f"[완료] {args.out} ({count} records)")


# ── 명령·옵션 정의 ──

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data-dir", default="data", help="저장 폴더 (기본값: ./data)")

    parser = argparse.ArgumentParser(prog="python -m budget_app", description="나만의 용돈 기입장")
    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    p = sub.add_parser("add", parents=[common], help="거래 추가 (대화형 입력)")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", parents=[common], help="거래 목록 (최신순)")
    p.add_argument("--limit", type=int, default=10, help="보여 줄 개수 (기본값: 10)")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("search", parents=[common], help="조건 검색 (최신순)")
    p.add_argument("--from", dest="date_from", help="시작 날짜 YYYY-MM-DD")
    p.add_argument("--to", dest="date_to", help="끝 날짜 YYYY-MM-DD")
    p.add_argument("--category", help="카테고리")
    p.add_argument("--type", help="income 또는 expense")
    p.add_argument("--q", help="메모에 들어간 키워드")
    p.add_argument("--tag", help="태그")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("summary", parents=[common], help="월별 요약")
    p.add_argument("--month", required=True, help="YYYY-MM")
    p.add_argument("--top", type=int, default=3, help="지출 상위 카테고리 개수 (기본값: 3)")
    p.set_defaults(func=cmd_summary)

    budget = sub.add_parser("budget", help="월 예산 설정/조회")
    budget_sub = budget.add_subparsers(dest="action", required=True, metavar="<action>")
    p = budget_sub.add_parser("set", parents=[common], help="월 예산 저장")
    p.add_argument("--month", required=True, help="YYYY-MM")
    p.add_argument("--amount", required=True, help="예산 금액 (양수)")
    p.set_defaults(func=cmd_budget_set)
    p = budget_sub.add_parser("list", parents=[common], help="설정된 예산 목록")
    p.set_defaults(func=cmd_budget_list)

    category = sub.add_parser("category", help="카테고리 관리")
    category_sub = category.add_subparsers(dest="action", required=True, metavar="<action>")
    p = category_sub.add_parser("add", parents=[common], help="카테고리 추가 (대화형)")
    p.set_defaults(func=cmd_category_add)
    p = category_sub.add_parser("list", parents=[common], help="카테고리 목록")
    p.set_defaults(func=cmd_category_list)
    p = category_sub.add_parser("remove", parents=[common], help="카테고리 삭제 (대화형, 사용 중이면 막음)")
    p.set_defaults(func=cmd_category_remove)

    p = sub.add_parser("update", parents=[common], help="거래 수정 (옵션 방식)")
    p.add_argument("--id", required=True, help="수정할 거래 id")
    p.add_argument("--date", help="새 날짜 YYYY-MM-DD")
    p.add_argument("--type", help="새 타입 income/expense")
    p.add_argument("--category", help="새 카테고리")
    p.add_argument("--amount", help="새 금액 (양수)")
    p.add_argument("--memo", help="새 메모")
    p.add_argument("--tags", help="새 태그 (쉼표 구분, 빈 값이면 태그 삭제)")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("delete", parents=[common], help="거래 삭제")
    p.add_argument("--id", required=True, help="삭제할 거래 id")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("import", parents=[common], help="CSV에서 거래 가져오기")
    p.add_argument("--from", dest="source", required=True, help="가져올 CSV 파일")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("export", parents=[common], help="거래를 CSV로 내보내기")
    p.add_argument("--out", required=True, help="저장할 CSV 파일")
    p.add_argument("--month", help="YYYY-MM")
    p.add_argument("--from", dest="date_from", help="시작 날짜 YYYY-MM-DD")
    p.add_argument("--to", dest="date_to", help="끝 날짜 YYYY-MM-DD")
    p.set_defaults(func=cmd_export)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\n[취소] 사용자가 중단했습니다.")
        return 130
    return 0
