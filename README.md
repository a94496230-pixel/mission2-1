# 나만의 용돈 기입장 (budget_app)

수입과 지출을 기록하는 콘솔 가계부입니다. Python 표준 라이브러리만 사용합니다.

## 실행 방법

- Python 3.10 이상
- 이 README가 있는 폴더(`2-1/`)에서 실행합니다.

```bash
python -m budget_app <command> [options]
python -m budget_app --help          # 전체 명령 목록
python -m budget_app <command> --help  # 명령별 사용법
```

- 정상 종료 시 종료 코드 `0`, 오류 시 `1`(예상한 오류) 또는 `2`(예상하지 못한 오류·잘못된 옵션)입니다.
- 오류는 스택트레이스 대신 `[오류] 원인`과 `[힌트] 해결 방법`으로 출력합니다.

## 저장 파일

| 파일 | 내용 | 한 줄의 형식 |
|---|---|---|
| `data/transactions.jsonl` | 거래 내역 | `{"id": "TX-000001", "date": "2024-01-15", "type": "expense", "category": "food", "amount": 15000, "memo": "점심", "tags": ["meal"]}` |
| `data/categories.jsonl` | 카테고리 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월 예산 | `{"month": "2024-01", "amount": 500000}` |

- 형식: **JSONL**(한 줄에 JSON 하나), UTF-8
- 기본 폴더는 `./data`이며, 모든 명령에서 `--data-dir <폴더>`로 바꿀 수 있습니다.
  예: `python -m budget_app list --data-dir mydata`
- **처음 실행할 때** 폴더와 파일이 없으면 자동으로 만듭니다. 이때 카테고리 파일에는 기본 카테고리 `food, transport, rent, salary, etc`를 넣습니다. 그 뒤로는 `category add/remove`로 자유롭게 바꿀 수 있습니다.
- 수정·삭제·카테고리·예산 저장은 **임시 파일(`*.tmp`)에 전부 쓴 뒤 원본과 교체**(`os.replace`)합니다. 쓰는 도중 프로그램이 멈춰도 원본 파일은 망가지지 않습니다.

## 주요 명령 예시

```bash
# 거래 추가 (대화형: 날짜 → 타입 → 카테고리 → 금액 → 메모 → 태그 순서로 입력, 잘못 입력하면 다시 물어봄)
python -m budget_app add

# 목록 (최신순, 기본 10건)
python -m budget_app list --limit 5

# 검색 (조건은 함께 써도 됨, 결과는 최신순)
python -m budget_app search --from 2024-01-01 --to 2024-01-31
python -m budget_app search --category food --type expense
python -m budget_app search --q 점심 --tag meal

# 월별 요약 (총수입/총지출/잔액 + 지출 TOP N, 예산이 있으면 사용률과 초과 경고)
python -m budget_app summary --month 2024-01 --top 3

# 예산
python -m budget_app budget set --month 2024-01 --amount 500000
python -m budget_app budget list

# 카테고리 (add/remove는 대화형으로 이름 입력)
python -m budget_app category add
python -m budget_app category list
python -m budget_app category remove

# 수정 (옵션 방식으로 고정: 바꿀 항목만 지정)
python -m budget_app update --id TX-000001 --amount 20000 --memo "점심 회식"

# 삭제
python -m budget_app delete --id TX-000001

# 가져오기 / 내보내기
python -m budget_app import --from import.csv
python -m budget_app export --out export.csv --month 2024-01
python -m budget_app export --out export.csv --from 2024-01-01 --to 2024-03-31
```

### 보너스 과제

- **출력 표 정렬**: list·search 결과를 표로 보여 줍니다(외부 라이브러리 없음, 한글 폭 반영, 금액은 오른쪽 정렬).
- **저장 원자성 강화**: update·delete 등은 임시 파일에 쓴 뒤 `os.replace`로 교체합니다.

### 정해 둔 동작

- **update**: 옵션 방식(`--id` 필수, `--date --type --category --amount --memo --tags` 중 바꿀 것만). 없는 id는 `[오류] 없는 데이터입니다`로 끝납니다.
- **delete**: 없는 id는 `[오류] 없는 데이터입니다`로 끝납니다.
- **category remove**: 그 카테고리를 쓰는 거래가 있으면 **삭제를 막고**, 거래를 먼저 바꾸거나 지우라고 안내합니다.
- **summary**: 거래가 없는 달은 `데이터 없음`을 출력합니다.
- **export**: `--month` 또는 `--from`/`--to` 중 하나 이상이 반드시 필요합니다.

## import / export CSV 스키마

UTF-8, 헤더 포함.

| column | required | 설명 |
|---|---|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 |

예:
```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"meal,work"
2024-01-14,income,salary,3000000,,
```

- import할 때 규칙에 맞지 않는 줄(날짜 오류, 미등록 카테고리 등)은 건너뛰고, 몇 번째 줄이 왜 건너뛰어졌는지 출력합니다.
- id는 CSV에 넣지 않습니다. 가져올 때 새로 붙습니다.

## 구조

호출 방향: **CLI → 서비스 → 저장소 → 모델**

| 파일 | 계층 | 책임 |
|---|---|---|
| `budget_app/models.py` | 모델 | 거래 데이터의 모양(`Transaction` dataclass, 타입 힌트) |
| `budget_app/repository.py` | 저장소 | JSONL 파일 읽기·쓰기. 거래는 제너레이터(`iter_all`)로 한 줄씩 읽음. 원자적 교체 |
| `budget_app/services.py` | 서비스 | 입력 검증, 검색, 요약, 예산, 카테고리 규칙, CSV import/export |
| `budget_app/cli.py` | CLI | 명령·옵션 해석(argparse), 대화형 입력, 화면 출력 |
| `budget_app/formatter.py` | 출력 포맷 | (보너스) list·search 결과를 칸이 맞는 표로 만듦. 한글은 2칸으로 계산 |
| `budget_app/decorators.py` | 공통 관심사 | `handle_errors`: 모든 명령의 오류를 원인+힌트로 바꾸고 종료 코드를 정함 |
| `budget_app/errors.py` | 공통 | `AppError`(원인 + 힌트를 담는 오류) |
| `budget_app/__main__.py` | 시작점 | `python -m budget_app` 실행 시 `cli.main()` 호출 |
