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
- **처음 실행할 때** 폴더와 파일이 없으면 자동으로 만듭니다. 이때 카테고리 파일에는 기본 카테고리 `food, transport, rent, salary, etc`를 넣습니다. 그 뒤로는 `category add/remove`로 자유롭게 바꿀 수 있습니다. 카테고리를 모두 지워 파일이 **비어 있으면** `add`를 막고 `category add`를 먼저 하라고 안내합니다.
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
- **금액**: 0보다 큰 정수만 받습니다(쉼표·소수점·부호 불가).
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
- import는 파일을 끝까지 읽고 검사한 뒤 **한 번에** 저장합니다. 중간에 실패하면(예: UTF-8이 아닌 파일) 아무것도 저장하지 않습니다.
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
| `budget_app/decorators.py` | 공통 관심사 | `AppError`(원인 + 힌트를 담는 오류)와 `handle_errors`(모든 명령의 오류를 원인+힌트로 바꾸고 종료 코드를 정함) |
| `budget_app/__main__.py` | 시작점 | `python -m budget_app` 실행 시 `cli.main()` 호출 |

## 안정성 개선 기록

첫 버전(커밋 `201dd98`)을 완성한 뒤 재검토하면서, 예외 상황에서 데이터가 위험해지거나 프로그램이 멈추는 문제를 찾아 고쳤습니다.

| 문제 | 어떤 상황에서 생겼나 | 고친 방법 |
|---|---|---|
| import가 중간에 실패하면 일부만 저장됨 | CSV 뒷부분에 UTF-8이 아닌 줄(엑셀 기본 저장 등)이 있으면 오류가 나도 앞부분은 이미 저장됨. 다시 import하면 중복 등록 | 파일을 끝까지 읽고 검사한 뒤 임시 파일 교체 방식으로 **한 번에** 저장. 실패하면 아무것도 저장하지 않음. UTF-8이 아니면 원인과 힌트 출력 |
| 저장 파일의 줄 하나가 손상되면 모든 명령이 멈춤 | 저장 도중 프로그램이 꺼져 마지막 줄이 반만 써진 경우 | `iter_all`이 몇 번째 줄이 손상되었는지 알려 주고, 고치거나 지우도록 안내 |
| 임시 파일 교체가 디스크 기록을 보장하지 않음 | 교체 직후 전원이 꺼지는 경우 | 교체 전에 `flush` + `os.fsync`로 디스크에 다 쓴 뒤 `os.replace` |
| 자릿수가 빠진 날짜·월이 통과됨 | `2026-1`, `2026-12-5`처럼 0이 빠진 값. 날짜를 문자열로 비교·정렬하므로 순서가 틀어짐 | 형식뿐 아니라 자릿수까지 같은지 검사(`2026-01`만 통과) |
| 금액 검증이 느슨함 | `1_000`, `+5`, 전각 숫자 `１２`가 금액으로 저장됨 | 0보다 큰 ASCII 숫자만 허용 |
| 카테고리 파일이 비면 add가 끝없이 다시 물음 | 카테고리를 모두 삭제한 경우 | add 시작 전에 막고 `category add`를 먼저 하도록 안내 |
| 입력이 끊기면 예상하지 못한 오류 | 메모·태그·카테고리명 입력 중 입력이 끝난 경우(Ctrl+Z, 파이프 입력) | 모든 대화형 입력에서 "입력이 중단되었습니다" 안내 |
| 메모의 줄바꿈이 표를 깨뜨림 | CSV로 가져온 메모에 줄바꿈이 있는 경우 | 줄바꿈·연속 공백을 공백 하나로 정리 |
| import가 줄마다 카테고리 파일을 다시 읽음 | 큰 CSV를 가져올 때(3,000줄이면 3,000번) | 카테고리 목록을 한 번만 읽어서 재사용 |

일부러 그대로 둔 것:
- update/delete는 파일을 두 번 읽습니다(대상 찾기 → 다시 쓰기). 한 번으로 줄일 수 있지만, 이 규모에서는 코드를 이해하기 쉬운 쪽을 택했습니다.
