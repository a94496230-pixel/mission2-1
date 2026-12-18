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

## 저장 포맷 선택: JSONL vs CSV

미션은 저장 포맷으로 JSONL과 CSV 중 하나를 고르게 합니다. 고른 포맷은 **내부 저장 파일**(`data/*.<fmt>`)에만 해당하고, import/export는 어느 쪽을 골라도 원문 규칙대로 CSV입니다.

### 두 포맷은 어떻게 생겼나

같은 거래 1건을 저장한 모습입니다.

JSONL (한 줄에 JSON 객체 하나)

```json
{"id": "TX-000001", "date": "2024-01-15", "type": "expense", "category": "food", "amount": 15000, "memo": "점심, 김밥", "tags": ["meal", "work"]}
```

CSV (첫 줄은 헤더, 이후 쉼표로 칸을 나눔)

```csv
id,date,type,category,amount,memo,tags
TX-000001,2024-01-15,expense,food,15000,"점심, 김밥","meal,work"
```

### 차이 비교

| 비교 항목 | JSONL | CSV |
|---|---|---|
| 값의 종류(타입) | 숫자는 숫자로, 목록은 목록으로 그대로 저장되고 읽힘 | 모든 값이 **문자열**로 읽힘. 금액은 숫자로, 태그는 목록으로 매번 바꿔야 함 |
| 쉼표가 든 값 | 문제없음 | 칸 구분 쉼표와 겹쳐 큰따옴표로 감싸야 함(`csv` 모듈이 처리하지만 파일이 읽기 어려워짐) |
| 한 줄씩 읽기(스트리밍) | 한 줄 = 거래 하나라 `json.loads` 후 바로 `yield` | `csv.DictReader`로 가능. 다만 줄마다 타입 변환이 추가됨 |
| 필드 추가 | 새 줄에만 필드를 넣어도 기존 줄과 함께 읽힘 | 헤더가 고정이라 칸을 늘리면 기존 파일 전체를 맞춰야 함 |
| 사람이 보기 | 메모장으로 읽히지만 표처럼 정렬되지 않음 | **엑셀·스프레드시트로 바로 열려 표로 보임** |
| 파일 크기 | 줄마다 필드 이름(`"date":` 등)이 반복되어 더 큼 | **필드 이름은 헤더에 한 번만 있어 더 작음** |
| 다른 프로그램과 주고받기 | 개발 도구·로그·AI 데이터셋에서 흔히 씀 | **엑셀, 은행·카드사 내역 등 일반 사용자 도구와 바로 호환** |

**CSV만의 장점**: 사람이 엑셀로 바로 열어 표로 볼 수 있고, 필드 이름이 반복되지 않아 파일이 작으며, 일반 사용자 도구와 가장 쉽게 주고받을 수 있습니다. 그래서 이 프로그램도 **외부와 주고받는 import/export는 CSV**를 씁니다.

### JSONL을 고른 이유

1. **숫자·목록이 그대로 저장된다.** 금액은 숫자로, 태그는 목록으로 읽혀서 읽을 때마다 타입을 바꾸는 코드가 필요 없습니다.
2. **한 줄 = 거래 하나라 제너레이터와 잘 맞는다.** "한 줄 읽기 → 변환 → `yield`"가 바로 이어져 스트리밍 처리가 단순합니다(`repository.py`의 `iter_all`).
3. **쉼표가 섞인 메모·태그가 안전하다.** `"점심, 김밥"`이나 `meal,work`의 쉼표가 칸 구분과 섞이지 않습니다.
4. **저장과 import/export의 역할이 나뉜다.** 내부 저장은 JSONL, 외부 교환은 CSV라서 저장소 계층과 입출력 기능의 경계가 분명합니다. 저장 형식을 바꾸더라도 `repository.py`만 고치면 됩니다.

## 주요 명령 예시

아래 순서대로 하나씩 복사해 실행하면 10개 기능을 모두 시연할 수 있습니다. 깨끗한 상태에서 시작하려면 `data/` 폴더를 지운 뒤 시작하세요. id는 깨끗한 상태에서 1번부터 실행했을 때 기준입니다.

### 0. 시작 전 정리 (선택)

**저장 데이터 지우기**  
PowerShell에서는 `Remove-Item -Recurse -Force data`

```bash
rm -rf data
```

### 1. 가져오기 (import)

**예시 거래 5건 가져오기**  
`sample_import.csv`의 마지막 줄은 날짜가 틀린 줄이라 건너뜁니다.

```bash
python -m budget_app import --from sample_import.csv
```

### 2. 거래 추가 (add)

**대화형으로 추가**  
날짜 → 타입 → 카테고리 → 금액 → 메모 → 태그 순서로 입력합니다. 잘못 입력하면 다시 물어봅니다. 예: `2026-12-18` / `expense` / `food` / `8000` / `커피` / `cafe`

```bash
python -m budget_app add
```

### 3. 목록 (list)

**최신순 5건**

```bash
python -m budget_app list --limit 5
```

### 4. 검색 (search)

**기간으로 검색**

```bash
python -m budget_app search --from 2026-12-05 --to 2026-12-15
```

**카테고리 + 태그로 검색**

```bash
python -m budget_app search --category food --tag meal
```

**메모 키워드 + 타입으로 검색**

```bash
python -m budget_app search --q 월세 --type expense
```

### 5. 예산 (budget)

**12월 예산 저장**

```bash
python -m budget_app budget set --month 2026-12 --amount 500000
```

**예산 목록**

```bash
python -m budget_app budget list
```

### 6. 월별 요약 (summary)

**12월 요약 + 지출 TOP 3**  
예산을 넘었으므로 사용률과 초과 경고가 함께 나옵니다.

```bash
python -m budget_app summary --month 2026-12 --top 3
```

**데이터가 없는 달**

```bash
python -m budget_app summary --month 2026-11
```

### 7. 카테고리 (category)

**목록**

```bash
python -m budget_app category list
```

**추가**  
카테고리명에 `hobby`를 입력합니다.

```bash
python -m budget_app category add
```

**삭제**  
`food`를 입력하면 쓰는 거래가 있어 막히고, `hobby`를 입력하면 삭제됩니다.

```bash
python -m budget_app category remove
```

### 8. 수정 (update)

**금액과 메모 바꾸기**

```bash
python -m budget_app update --id TX-000003 --amount 15000 --memo "점심 김밥, 음료"
```

### 9. 삭제 (delete)

**있는 거래 삭제**

```bash
python -m budget_app delete --id TX-000004
```

**없는 거래 삭제 (오류 안내)**

```bash
python -m budget_app delete --id TX-999999
```

**바로 앞 명령의 종료 코드 확인**  
오류였으므로 `1`이 나옵니다(정상 종료는 `0`). PowerShell에서는 `$LASTEXITCODE`

```bash
echo $?
```

### 10. 내보내기 (export)

**월 단위로 내보내기**

```bash
python -m budget_app export --out export.csv --month 2026-12
```

**기간으로 내보내기**

```bash
python -m budget_app export --out export.csv --from 2026-12-01 --to 2026-12-10
```

**조건 없이 내보내기 (오류 안내)**

```bash
python -m budget_app export --out export.csv
```

### 11. 도움말 (--help)

**전체 명령 목록**

```bash
python -m budget_app --help
```

**명령별 사용법 (예: search)**

```bash
python -m budget_app search --help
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

## 대용량(10만 건) 병목과 개선 방향

거래가 10만 건으로 늘어나면 어디서 느려지는지, 어떻게 고칠 수 있는지, 이 구조의 한계는 무엇인지 코드 기준으로 정리했습니다(실측 수치 없이 구조로 분석).

> **병목(bottleneck)**: 병의 목이 좁으면 병이 아무리 커도 물이 그곳에서 막혀 천천히 나옵니다. 프로그램에서 전체 속도를 붙잡는 가장 느린 지점을 병목이라고 합니다.

### 핵심 원인: 무엇을 하든 파일 전체를 처음부터 끝까지 읽는다

`transactions.jsonl`에는 날짜나 id로 바로 찾아가는 **목차(인덱스)**가 없습니다. 그래서 거의 모든 명령이 파일 전체를 훑습니다(`iter_all`).

| 명령 | 하는 일 | 10만 건일 때 |
|---|---|---|
| `add` | 새 id를 정하려고 전체를 훑어 가장 큰 번호를 찾음(`next_id`) | 1건 추가에 10만 줄 읽기 |
| `update` / `delete` | 대상을 찾으려고 전체를 훑고(`_find`), 파일 전체를 새로 씀(`rewrite`) | 1건 수정에 10만 줄 읽기 + 10만 줄 쓰기 |
| `list` / `search` / `summary` | 매번 전체를 훑음 | 한 달만 보고 싶어도 10만 줄 읽기 |
| `search` | 조건에 맞는 결과를 모두 모아 정렬 | 맞는 건수가 많으면 그만큼 메모리 사용 |
| `import` | 원자적 저장을 위해 기존 파일 전체를 복사하며 새 거래를 붙임 | 10건만 가져와도 10만 줄 다시 쓰기 |
| `category remove` | 사용 중인지 확인하려고 전체를 훑음 | 10만 줄 읽기 |

**잘 버티는 부분**: 제너레이터로 한 줄씩 읽기 때문에 **메모리**는 거래 수가 늘어도 거의 늘지 않습니다(`list`는 `heapq.nlargest`로 필요한 N건만 유지). 문제는 메모리가 아니라 **매번 전체를 읽고 쓰는 시간**입니다.

### 개선 방향

1. **마지막 번호를 따로 저장하기**: 마지막 id를 별도 파일에 적어 두면 `add`가 전체를 훑지 않아도 됩니다.
2. **월별로 파일 나누기**: `transactions/2026-12.jsonl`처럼 나누면 월별 요약·검색은 해당 월 파일만 읽고, 수정·삭제도 그 달 파일만 다시 쓰면 됩니다.
3. **인덱스가 있는 데이터베이스로 옮기기 (근본적 해결)**: Python 표준 라이브러리의 **SQLite**(`sqlite3`)를 쓰면 인덱스로 원하는 행에 바로 찾아가고, 한 행만 수정할 수 있습니다. 외부 설치가 필요 없어 미션 제약도 지킵니다. 계층을 나눠 두었기 때문에 이 경우 `repository.py`만 바꾸면 되고 서비스·CLI는 그대로 둘 수 있습니다.

### 구조의 한계

- **인덱스가 없다**: 텍스트 파일 저장은 결국 "처음부터 읽기"만 할 수 있습니다.
- **한 줄만 고칠 수 없다**: 텍스트 파일은 중간의 한 줄만 바꿔 끼울 수 없어, 안전하게 고치려면 파일 전체를 다시 써야 합니다.
- **동시에 여러 프로그램이 쓰면 위험하다**: 파일에 잠금(lock)이 없어서 두 터미널에서 동시에 `add`하면 같은 id가 나오거나, 한쪽의 수정이 사라질 수 있습니다.

### 한 줄 정리

> 지금 구조는 **작은 데이터에서 단순하고 안전한 대신**, 10만 건이 되면 모든 명령이 파일 전체를 읽거나 다시 써야 해서 느려진다. 마지막 번호 저장과 월별 파일 분리로 부담을 줄일 수 있고, 근본적으로는 인덱스가 있는 DB(SQLite)로 옮겨야 한다.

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
