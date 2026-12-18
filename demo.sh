#!/usr/bin/env bash
# README "3. 기능 시연"의 순서대로 모든 명령을 실행하고, 결과를 그대로 보여 준다.
# 실행: bash demo.sh 2>&1 | tee 실행결과.txt
# 주의: 처음에 data/ 폴더를 지우고 시작한다.

export PYTHONIOENCODING=utf-8   # 파이프로 저장해도 한글이 깨지지 않게

run() {        # 명령을 보여 주고 실행한 뒤 종료 코드를 남긴다
    echo
    echo "\$ python -m budget_app $*"
    python -m budget_app "$@"
    echo "[종료 코드] $?"
}

run_input() {  # 대화형 명령: 입력값을 먼저 보여 주고, 그 값을 넣어 실행한다
    local input="$1"; shift
    echo
    echo "\$ python -m budget_app $*"
    echo "(입력한 값: $(printf '%s' "$input" | tr '\n' '/' ))"
    printf '%s\n' "$input" | python -m budget_app "$@"
    echo "[종료 코드] $?"
}

section() { echo; echo "=================================================="; echo "## $*"; echo "=================================================="; }

section "실행 환경"
echo "실행 시각: $(date '+%Y-%m-%d %H:%M:%S')"
python --version

section "3-0. 시작 전 정리 (data 폴더 삭제)"
rm -rf data
echo "\$ ls data"
ls data 2>&1

section "3-1. import: 예시 거래 가져오기 (첫 실행이라 저장 파일 3개 자동 생성)"
run import --from sample_import.csv
echo
echo "\$ ls data"
ls data

section "3-2. add: 대화형 추가 (틀린 날짜를 먼저 넣어 재입력 확인)"
run_input $'2026-13-40\n2026-12-18\nexpense\nfood\n8000\n커피\ncafe' add

section "3-3. list: 최신순"
run list --limit 5

section "3-4. search: 조건 검색"
run search --from 2026-12-05 --to 2026-12-15
run search --category food --tag meal
run search --q 월세 --type expense

section "3-5. budget: 예산 저장과 조회"
run budget set --month 2026-12 --amount 500000
run budget list

section "3-6. summary: 월별 요약 + 예산 사용률 + 초과 경고"
run summary --month 2026-12 --top 3
run summary --month 2026-11

section "3-7. category: 추가 / 목록 / 삭제 (사용 중이면 삭제 막기)"
run category list
run_input 'hobby' category add
run category list
run_input 'food' category remove
run_input 'hobby' category remove
run category list

section "3-8. update: 옵션 방식 수정"
run update --id TX-000003 --amount 15000 --memo "점심 김밥, 음료"

section "3-9. delete: 있는 id / 없는 id"
run delete --id TX-000004
run delete --id TX-999999

section "3-10. export: 월 / 기간 / 조건 없음"
run export --out export.csv --month 2026-12
echo
echo "\$ cat export.csv"
cat export.csv
run export --out export.csv --from 2026-12-01 --to 2026-12-10
run export --out export.csv

section "3-11. --help"
run --help
run search --help

section "영구 저장 확인: 저장 파일 내용"
for f in data/transactions.jsonl data/categories.jsonl data/budgets.jsonl; do
    echo
    echo "\$ cat $f"
    cat "$f"
done

section "영구 저장 확인: 프로그램을 새로 실행해도 데이터가 그대로인지"
echo "(위의 명령들은 모두 각각 따로 실행된 프로그램입니다. 아래도 새로 실행한 프로그램입니다.)"
run list
run budget list
run category list
run summary --month 2026-12 --top 3
