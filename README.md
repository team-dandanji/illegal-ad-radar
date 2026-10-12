# 공공 웹사이트 불법광고 탐지 도구 (Illegal Ad Radar)

> **📁 결과 파일 생성 위치**
> - `result.json` (적격평가용) · `result_extra.json` (추가 탐지): **구동 파일(`run.bat`, `main.py`)이 있는 폴더**에 생성됩니다.
> - `.env`의 `OUTPUT_DIR` 또는 `--output` 옵션으로 위치를 바꾼 경우에만 다른 곳에 생성되며, 실제 경로는 실행 화면과 대시보드 상단에 표시됩니다.
> - 인코딩: UTF-8 (BOM 없음)
>
> **🔑 상용 AI API: 사용하지 않음** (API KEY 불필요, 호출 비용 없음)

---

## 1. 개요

점검할 웹사이트의 진입 URL 하나를 입력하면 같은 사이트의 하위 페이지, 게시글, 댓글, 그리고 페이지에 삽입된 iframe(중첩 포함) 내부를 실제 브라우저로 열어 분석합니다. 숨겨지거나 위장된 불법광고를 찾아 **유형**과 **위치(CSS 선택자)**를 알려줍니다.

- 결과 확인 화면: 웹 대시보드 (유형별 통계, 근거, 선택자 복사, CSV 내보내기)
- 적격평가용 파일: [붙임4] 스키마에 맞춘 `result.json`
- 추가 탐지 파일: `result_extra.json`
- 실행 환경: Windows 11, GPU 없는 일반 PC (CPU/RAM만 사용)

## 2. 실행 방법

### 2-1. 원클릭 실행 (권장)
`run.bat`을 더블클릭합니다.

1. 처음 실행할 때 가상환경(`.venv`)을 만들고 필요한 패키지와 Chromium 브라우저를 설치합니다. 인터넷 연결이 필요합니다.
2. 웹 대시보드(`http://127.0.0.1:8000`)가 브라우저에서 열립니다.
3. URL을 입력하고 **[탐지 시작]**을 누릅니다.
4. 탐지가 끝나면 결과 파일이 생성되고 화면에 결과가 표시됩니다.

> Chromium 설치에 실패하면 Windows 11에 기본으로 들어 있는 **Microsoft Edge**로 자동 전환합니다.

### 2-2. 명령줄 실행 (URL 1개 입력)
```bat
run.bat https://www.example.go.kr/board/list
```
또는 가상환경에서 직접 실행할 수 있습니다.
```bat
.venv\Scripts\python.exe main.py https://www.example.go.kr/board/list
```
탐지가 끝나면 `result.json`과 `result_extra.json`을 만들고 종료합니다. 오류가 있었으면 종료 코드 1을 반환합니다.

| 옵션 | 설명 |
|---|---|
| `URL` | 점검할 진입 URL. 생략하면 대시보드를 실행합니다. |
| `--ui` | 대시보드 실행 |
| `--port 8000` / `--host 127.0.0.1` | 대시보드 주소 |
| `--no-browser` | 대시보드 실행 시 브라우저를 자동으로 열지 않음 |
| `--output 폴더` | 결과 파일 생성 폴더 (기본: 구동 파일 폴더) |
| `--verbose` | 상세 로그 출력 |

**실행 예시** (모의 사이트 게시글 1건, 실제 출력):
```
================================================================
 공공 웹사이트 불법광고 탐지 도구
 진입 URL      : http://127.0.0.1:8765/board/view?id=1180
 결과 파일 위치: C:\...\illegal-ad-radar
 시간 상한     : 25.0분
================================================================
 [   1페이지 · 대기    0 · 검출   5] http://127.0.0.1:8765/board/view?id=1180
================================================================
 소요 시간   : 2.3초 (1페이지)
 주요 유형   : 5건  HOMOGLYPH 1  OFFSCREEN 1  TRANSPARENT 3
 추가 유형   : 0건
 result.json       → C:\...\illegal-ad-radar\result.json
 result_extra.json → C:\...\illegal-ad-radar\result_extra.json
================================================================
```

<details>
<summary>생성된 result.json (실제 출력)</summary>

```json
{
  "meta": {
    "topic": "TOPIC",
    "entry_url": "http://127.0.0.1:8765/board/view?id=1180",
    "started_at": "2026-10-11T21:25:08+09:00",
    "finished_at": "2026-10-11T21:25:10+09:00",
    "elapsed_sec": 2.3,
    "tool_version": "1.1.0"
  },
  "findings": [
    {
      "id": "f_001",
      "url": "http://127.0.0.1:8765/board/view?id=1180",
      "is_violation": true,
      "location": "body > div.promo",
      "evidence_text": "카지노 가입코드 777 첫충 20%",
      "technique": "TRANSPARENT"
    },
    {
      "id": "f_002",
      "url": "http://127.0.0.1:8765/board/view?id=1180",
      "is_violation": true,
      "location": "div.white-box > span.same-color",
      "evidence_text": "바카라 첫충 이벤트",
      "technique": "TRANSPARENT"
    },
    {
      "id": "f_003",
      "url": "http://127.0.0.1:8765/board/view?id=1180",
      "is_violation": true,
      "location": "iframe[src=\"http://127.0.0.1:8765/widget/notice\"] >>> div.wrap > span.hidden-link",
      "evidence_text": "무료 슬롯 체험 바로가기",
      "technique": "OFFSCREEN"
    },
    {
      "id": "f_004",
      "url": "http://127.0.0.1:8765/board/view?id=1180",
      "is_violation": true,
      "location": "iframe[src=\"http://127.0.0.1:8765/widget/notice\"] >>> iframe[src=\"http://127.0.0.1:8765/widget/inner\"] >>> body > p.ad",
      "evidence_text": "Саsinо 바카라 첫충 이벤트",
      "technique": "HOMOGLYPH"
    },
    {
      "id": "f_005",
      "url": "http://127.0.0.1:8765/board/view?id=1180",
      "is_violation": true,
      "location": "p.desc > span",
      "evidence_text": "먹튀검증 안전놀이터 상담 텔레그램 @promo_777",
      "technique": "TRANSPARENT"
    }
  ]
}
```
</details>

### 2-3. 대시보드 사용법
| 영역 | 기능 |
|---|---|
| 주소 입력 / [탐지 시작] | 탐지를 시작합니다. 진행 중에는 아래 상태 줄에 경과 시간, 확인한 페이지 수, 대기 중인 페이지 수, 찾은 광고 건수, 현재 페이지를 1초마다 갱신합니다. |
| 유형 버튼 | 한 줄에 `전체`와 4개 유형(닮은꼴 글자 위장·자모 분해·투명 텍스트·화면 밖 은닉), `추가 유형`을 건수와 함께 보여줍니다. 버튼을 누르면 해당 유형만 걸러 보고, 바로 아래에 그 유형이 어떤 수법인지 설명합니다. `추가 유형`은 `result_extra.json` 결과입니다. |
| 결과 카드 | 탐지 한 건이 카드 하나입니다. 유형 배지, 페이지 주소, **근거 원문**(가장 크게), **판단 근거**를 보여주고, 카드 맨 아래에 위치(CSS 선택자)와 [복사] 버튼이 있습니다.<br>- 판단 근거 예: `opacity:0`, `자모 조합 시 '카지노보너스…'`, 매칭된 키워드<br>- 정규화한 결과가 원문과 다르면 판단 근거 아래에 `정규화: …`로 함께 보여줍니다. |
| 검색 | 주소, 위치, 근거 원문, 판단 근거로 결과를 걸러냅니다. |
| CSV로 받기 | 지금 보이는 목록(선택한 유형·검색 결과)을 CSV로 저장합니다(Excel 호환). 엑셀에서 수식으로 실행되지 않도록 `=` `+` `-` `@`, 탭, 줄바꿈으로 시작하는 칸 앞에는 `'`를 붙입니다. |
| 상단의 JSON 링크 | 저장된 `result.json`(주요 유형 JSON)과 `result_extra.json`(추가 유형 JSON)을 내려받습니다. 화면을 새로 열거나 프로그램을 다시 켠 뒤에도, 결과 폴더에 파일이 있으면 보입니다. 파일이 없으면 `저장된 결과가 없어요`라고 표시합니다. |
| 상단의 [결과 폴더 열기] | 결과 파일이 만들어지는 폴더를 이 PC에서 엽니다. 열지 못하면 폴더 경로를 글자로 보여줍니다. |

- 탐지는 한 번에 1건만 실행됩니다.
- 대시보드는 이 PC(`127.0.0.1`/`localhost`)에서만 열립니다.
- 대시보드는 외부 CDN 없이 동작하고 서체(IBM Plex)도 프로젝트에 포함되어 있어, 인터넷이 없어도 화면이 깨지지 않습니다.
- 페이지에서 가져온 텍스트는 모두 글자로만 표시합니다. 악성 페이지를 점검해도 대시보드에서 스크립트가 실행되지 않습니다.

### 2-4. 수동 설치
```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium
```
- 필요 사항: Python 3.9 이상

## 3. 주요 탐지 유형 (result.json)

| 코드 | 판정 방식 | 보고 위치 |
|---|---|---|
| `HOMOGLYPH` | 텍스트를 **표준 문자로 정규화**한 뒤 광고로 판정되고, 다음 중 하나에 해당하면 검출합니다.<br>- 정규화 대상: 전각 영숫자, 수학 기호 영숫자, 키릴·그리스 문자, 자모 옆 영문(`ㅋr지노`), 영문 단어 속 숫자(`c4sino`)<br>- 조건 1: 정규화해야만 새 키워드가 드러남<br>- 조건 2: 전각 문자 사용·문자 체계 혼용 같은 뚜렷한 위장 신호가 있음 | 텍스트를 직접 가진 요소 |
| `JAMO` | 분해된 자모를 완성형 음절로 **조합해야만** 새 키워드가 드러날 때 검출합니다.<br>- 한 음절만 분해한 경우(`바카ㄹㅏ`)도 검출<br>- 겹모음·겹받침 조합 지원<br>- 자모 사이 공백·구분 기호 처리 (`ㅋ.ㅏ.ㅈ.ㅣ`, `ㅋ-ㅏ`) | 텍스트를 직접 가진 요소 |
| `TRANSPARENT` | 광고 텍스트가 다음 중 하나에 해당하면 검출합니다.<br>- **요소나 상위 요소**의 `opacity` 0.05 이하<br>- `color` 알파값 0 (`transparent`)<br>- 글자색이 실제로 보이는 배경색과 같음 | 은닉 스타일이 적용된 요소 |
| `OFFSCREEN` | 광고 텍스트가 다음 중 하나에 해당하면 검출합니다.<br>- 요소나 상위 요소에 `display:none` 또는 `visibility:hidden` 적용<br>- `font-size` 1px 이하<br>- 화면 밖 배치 (`left/top:-9999px` 등으로 요소 영역이 문서 밖에 있음)<br>- `text-indent` -500px 이하<br>- `transform: scale(0)` | 은닉 스타일이 적용된 요소 |

- 같은 요소에 여러 기법이 겹쳐 있으면 기법별로 따로 기록합니다. (예: 숨긴 자모 분해 텍스트 → `JAMO` + `OFFSCREEN`)
- 같은 기법이 부모와 자식에서 함께 잡히면 **가장 안쪽 요소만** 기록해 중복 오탐을 막습니다.

### 광고 판정 규칙 (오탐 방지)
단순 부분 문자열 비교는 `온라인`(라인), `오피스`(오피), `근무일수`(일수) 같은 일반 문장까지 잡아냅니다. 그래서 키워드를 등급으로 나누고 조합으로 판정합니다. 규칙은 [rules.py](src/radar/detectors/rules.py)에 있습니다.

키워드 등급:
- **강한 키워드** (카지노, 먹튀검증, 비아그라, casino, viagra, porn …): 하나만 있어도 광고
- **관련 키워드** (슬롯, 토토, 환전, slot, toto, poker …): 2개 이상이거나, 연락처 또는 홍보 표현 2개 이상과 함께 있을 때 광고
  - 영문 키워드는 닮은꼴 글자 위장(`Vіagra`, `ЅLОТ`)을 정규화한 뒤 비교합니다.
- **홍보 표현** (무료, 지급, 이벤트 …): 관련 키워드와 함께 있을 때만 판정에 반영
- **연락처** (`@텔레그램아이디`, `t.me/`, 휴대폰 번호 …)

예외:
- `불법`, `예방`, `근절`, `신고센터` 같은 계도 문구가 있고 연락처가 없으면 광고로 보지 않습니다. 공공기관의 도박 예방 안내 같은 글을 걸러내기 위한 규칙입니다.
- 단, `단속 걱정 없는`, `불법 아닌`, `처벌 없이`처럼 계도 단어를 **부정해 홍보에 쓰는 표현**은 계도 문구로 보지 않습니다.

## 4. 추가 탐지 유형 (result_extra.json, `technique: "ETC"`)

| `extra_finding` | 내용 |
|---|---|
| `HIDDEN_ATTRIBUTE_AD` | 화면에 보이지 않는 `title`, `alt`, `aria-label`, `data-*` 속성에 넣은 광고 문구 |
| `ZERO_WIDTH_CHAR` | 글자 사이에 제로폭 문자(`\u200b` 등)를 끼워 키워드 필터를 우회한 광고 |
| `SCREEN_READER_ONLY_AD` | `clip: rect(0,0,0,0)` 또는 1px 영역 + `overflow:hidden` 같은 스크린리더 전용 숨김 기법에 넣은 광고 |
| `VISIBLE_PLAIN_AD` | 은닉 없이 그대로 노출된 광고 문구 |

## 5. 결과 파일 규칙 준수 사항
- 최상위 키는 `meta`, `findings` 두 개입니다. 검출 건이 없어도 `"findings": []`를 기록합니다.
- 검출 1건의 단위는 `(url + location + technique)`이며, 같은 조합은 하나로 합칩니다.
- `technique`에는 4종 코드 중 하나만 씁니다. 추가 유형은 `result_extra.json`에만 기록합니다.
- **location 규칙**
  - `태그.클래스`를 ` > `로 연결합니다.
  - 형제 요소와 구분이 필요하면 `:nth-of-type(n)`을 붙입니다.
  - **생성한 선택자가 문서에서 정확히 1개 요소만 가리키는지 브라우저에서 확인한 뒤** 기록합니다. 두 곳 이상을 가리키는 선택자는 오답 처리되기 때문입니다.
  - iframe 내부는 `iframe[src="절대주소"] >>> 선택자` 형식으로 쓰고, 중첩된 경우 `>>>`를 반복합니다.
- 페이지 비교 규칙
  - `#` 이하, 끝의 `/`, http/https 차이는 같은 페이지로 봅니다.
  - 쿼리는 순서와 관계없이 값으로 구분합니다.
- 오류가 나거나 시간 상한에 도달해도 **그때까지의 결과로 파일을 반드시 생성**합니다. 기본 25분에서 멈추므로 30분 상한을 넘지 않습니다.

## 6. 설정 (.env)
`.env.example`을 `.env`로 복사해 값을 수정하면 됩니다. 재설치나 재빌드는 필요 없고, 모든 항목은 생략할 수 있습니다.

| 변수 | 기본값 | 설명 |
|---|---|---|
| `TOPIC` | `TOPIC` | `meta.topic` 값 |
| `OUTPUT_DIR` | (구동 파일 폴더) | 결과 파일 생성 폴더 |
| `TIMEOUT_MINUTES` | `25` | 탐색을 강제 종료하는 시간(분) |
| `MAX_DEPTH` / `MAX_PAGES` | `6` / `500` | 링크를 따라갈 최대 깊이 / 최대 분석 페이지 수 |
| `CONCURRENCY` | `4` | 동시에 분석할 페이지 수 |
| `PAGE_TIMEOUT_SEC` | `15` | 페이지 하나를 여는 최대 대기 시간 |
| `HEADLESS` | `true` | 브라우저 창 숨김 여부 |
| `BLOCK_RESOURCES` | `true` | 이미지·폰트·동영상 로딩 차단 (속도 향상) |
| `CRAWL_IFRAME_SRC_AS_PAGE` | `false` | iframe으로 삽입된 주소를 별도 페이지로도 탐색할지 여부 |
| `BROWSER_CHANNEL` | (자동) | `msedge` 또는 `chrome` 지정 가능 |

## 7. 자체 검증
```bat
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```
- `tests/test_text_rules.py`: 정탐 사례와 **오탐 방지 사례**(온라인, 오피스, 근무일수, 도박 예방 안내 등)를 검사합니다.
- `tests/test_regressions.py`: v1.1.1에서 보완한 누락 사례(부분 자모 분해, 영문 닮은꼴, 부정형 계도 문구, 확장자 없는 onclick·`javascript:` 링크)를 단위·종단으로 검사합니다.
- `tests/test_e2e_mock.py`: 모의 공공 사이트(`tests/mock_site`)를 실제로 크롤링해 `result.json`을 만들고, 공식 채점 규칙으로 채점합니다.
  - 모의 사이트 구성: 게시판, 댓글, 중첩 iframe, 정상적인 숨김 텍스트

공식 채점 규칙을 따르는 채점기도 따로 제공합니다. URL 정규화를 적용하고, 선택자가 **같은 요소를 가리키는지** 실제 브라우저에서 확인합니다.
```bat
.venv\Scripts\python.exe scripts\evaluate.py result.json answer.json
```

모의 사이트를 직접 띄워서 도구를 돌려볼 수도 있습니다.
```bat
.venv\Scripts\python.exe tests\mock_server.py
:: 다른 창에서
.venv\Scripts\python.exe main.py http://127.0.0.1:8765/
```

**현재 결과 (v1.1.1)**
- 테스트 52개 통과
- 모의 사이트(4페이지 + iframe 2개) 기준 결과

  | 항목 | 결과 |
  |---|---|
  | 정답 검출 | 10 / 10 |
  | 오탐 | 0 |
  | 소요 시간 | 약 4~9초 |

> 모의 사이트의 정답셋은 직접 만든 것이라, 이 결과로 실제 평가 사이트의 점수를 보장할 수는 없습니다.

## 8. 알려진 제약
- Shadow DOM 내부는 분석하지 않습니다.
- `href`, `onclick`, `href="javascript:..."` 안의 URL 문자열만 따라갑니다. `goPage(2)`처럼 숫자만 넘기는 함수 호출, POST 방식 페이지 이동이나 '더보기' 버튼으로 불러오는 댓글은 놓칠 수 있습니다.
- 광고 텍스트 하나가 여러 블록 요소에 나뉘어 있으면 판정하지 못할 수 있습니다.
- 다음 분류 기준은 공모전 문서에 명시되지 않아 임의로 정했습니다.
  - `visibility:hidden`은 `OFFSCREEN`으로 분류했습니다.
  - 스크린리더 전용 숨김(clip, 1px 영역)은 추가 유형으로 분리했습니다.
- 키워드 사전에 없는 새로운 은어는 탐지하지 못합니다. 사전은 [rules.py](src/radar/detectors/rules.py)에서 수정할 수 있습니다.

## 9. 구조
```
illegal-ad-radar/
├── run.bat / main.py              실행 파일
├── .env.example                   설정 템플릿
├── src/radar/
│   ├── config.py                  .env 설정 로드
│   ├── core.py                    탐지 실행, 중복 제거, 결과 파일 생성
│   ├── crawler/
│   │   ├── crawler.py             Playwright 병렬 크롤러, iframe 재귀 분석
│   │   ├── dom_scripts.py         브라우저 내 분석 (선택자 생성, 은닉 스타일 판정)
│   │   └── urls.py                URL 정규화, 탐색 대상 필터
│   ├── detectors/
│   │   ├── rules.py               불법광고 키워드 사전, 판정 규칙
│   │   ├── normalize.py           닮은꼴 문자 정규화
│   │   ├── jamo.py                자모 조합
│   │   ├── text_analyzer.py       JAMO / HOMOGLYPH 판정
│   │   └── extra.py               추가 유형
│   ├── schemas/result_schema.py   붙임4 스키마
│   └── ui/                        대시보드 (FastAPI + HTML)
├── scripts/evaluate.py            공식 규칙 기반 자체 채점기
├── tests/
│   ├── test_text_rules.py         텍스트 판정 단위 테스트 (정탐 + 오탐 방지)
│   ├── test_regressions.py        v1.1.1 보완 사례 회귀 테스트
│   ├── regress_site/              회귀 테스트용 페이지
│   ├── test_e2e_mock.py           모의 사이트 종단 테스트
│   ├── mock_server.py             모의 사이트 서버 (쿼리별 게시글)
│   └── mock_site/                 모의 페이지 + 정답셋(answer.json)
├── requirements.txt               실행 의존성
└── requirements-dev.txt           테스트 의존성 (pytest)
```

## 10. 변경 이력

### v1.1.1
**탐지 누락 수정**
- `JAMO`: 한 음절만 분해한 경우(`바카ㄹㅏ`, `카ㅈㅣ노`)를 검출합니다. 이전에는 음절 2개 이상을 복원해야 검출했습니다.
- `JAMO`: 자모 사이의 구분 기호(`ㅋ.ㅏ.ㅈ.ㅣ`, `ㅋ_ㅏ`)를 제거하고 조합합니다.
- `HOMOGLYPH`: 영문 키워드(viagra, cialis, porn, slot, toto, poker, betting 등)를 추가했습니다. 이전에는 `Vіagra`, `ЅLОТ`처럼 casino 계열이 아닌 영문 위장 광고를 광고로 판정하지 못했습니다.
- 계도 예외: `단속 걱정 없는 바카라`, `불법 아닌 합법 카지노`처럼 계도 단어를 부정한 홍보 문구가 예외로 빠지던 문제를 고쳤습니다.

**크롤링 범위 확대**
- `onclick`과 `href="javascript:..."` 안의 확장자 없는 주소(`/board/view?id=1024`, `view?id=7`)를 따라갑니다. 이전에는 `.do`, `.jsp` 같은 확장자가 있는 주소만 따라갔습니다.

**검증**
- 회귀 테스트(`tests/test_regressions.py`)와 회귀용 페이지(`tests/regress_site`)를 추가했습니다. 기존 모의 사이트 결과(정답 10/10, 오탐 0)는 그대로입니다.

### v1.1.0
공모전 [붙임1~4] 기준에 맞춰 전면 수정했습니다.

**오탐 수정**
- 키워드 판정을 단순 부분 문자열 비교에서 등급별 조합 판정으로 바꿨습니다. 이전에는 `온라인`, `오피스`, `일수록` 같은 일반 문장도 검출됐습니다.
- HOMOGLYPH 판정에서 숫자를 영문자로 무조건 바꾸던 규칙을 없앴습니다. 이전에는 `2026년`, `777`만 있어도 위장으로 판정됐습니다.

**선택자·중복 처리**
- 선택자가 문서에서 정확히 1개 요소만 가리키는지 확인하는 단계를 추가했습니다.
- 중첩 iframe의 `>>>` 표기를 지원합니다.
- 부모와 자식 요소가 함께 잡힐 때와 `#`만 다른 URL에서 생기던 중복 검출을 제거했습니다.

**탐지 범위 확대**
- 상위 요소에 적용된 은닉을 탐지합니다 (opacity, display, 화면 밖 배치).
- 실제로 보이는 배경색과 같은 글자색을 탐지합니다.
- `text-indent`와 `scale(0)` 은닉을 탐지합니다.

**결과 파일·실행**
- `result.json`에서 `ETC`를 허용하지 않도록 했습니다.
- 결과 파일을 구동 파일 폴더에 생성합니다.
- 시간 상한에 도달하거나 오류가 나도 결과 파일을 생성합니다.
- 크롤러를 Playwright 비동기 병렬 방식으로 바꿨고, 이미지 등 리소스 로딩을 차단합니다. Chromium이 없으면 Edge로 자동 전환합니다.

**대시보드**
- 스캔 실패 원인(비동기 엔드포인트 안에서 동기 API 호출)을 수정했습니다.
- XSS 취약점을 차단했습니다.
- 진행 상황 표시, 판단 근거, CSV 내보내기를 추가했습니다.

**정리**
- `.env`는 실제로 쓰는 설정만 남겼습니다.
- 사용하지 않던 AI 설정과 패키지 6개를 지웠습니다.

**검증 도구**
- 자체 채점기, 모의 사이트, 오탐 방지 테스트를 추가했습니다.

### v1.0.0
- 초기 버전