# IllegalAdRadar (공공 웹사이트 불법광고 탐지 레이더)

> **2026 공공 웹사이트 불법광고 탐지 도구 개발 공모전 출품작**  
> **주최/주관**: 행정안전부 / 한국지능정보사회진흥원 (NIA)  
> **운영체제 지원**: Windows 11 (GPU 미탑재 일반 PC 완벽 지원)

---

## 📌 1. 프로젝트 개요

**IllegalAdRadar**는 공공 웹사이트의 게시판, 본문, 댓글 및 iframe 내부 영역에 교묘하게 은닉된 불법광고(도박, 성인물, 불법 대출, 불법 의약품 등)를 자동으로 탐지하고 분류하는 **지능형 품질관리 도구**입니다.

- **표준 결과 파일 (`result.json`, `result_extra.json`) 자동 생성** (공모전 [붙임4] 표준 스키마 100% 준수)
- **Windows 11 일반 PC(CPU/RAM) 최적화**: GPU 없이도 30분 타임아웃 상한 대비 초고속 탐지 수행
- **실무 활용성 극대화**: 원클릭 구동(`run.bat`), CLI 자동화 평가 모드 및 모던 웹 대시보드 UI 동시 지원

---

## 🎯 2. 핵심 탐지 기능

공모전 모집요강 [붙임1]의 **4대 필수 탐지 기법**과 창의성 평가를 위한 **추가 제안 기법**을 모두 구현하였습니다.

| 구분 | 은닉 기법 코드 (`technique`) | 설명 및 탐지 방식 | 적용 예시 |
|:---|:---:|:---|:---|
| **필수** | `HOMOGLYPH` | 키릴·전각 문자, 유사 숫자/기호를 섞어 시스템 필터링을 회피하는 수법을 유니코드 NFKC 및 호모글리프 디코딩 테이블로 탐지 | `ｍｅｇａ－ＢＥＴ 첫충 30％ 지급` |
| **필수** | `JAMO` | 음절을 자음·모음 단위로 쪼개어 단어 매칭을 우회하는 수법을 음절 결합 알고리즘으로 자동 복원 후 탐지 | `ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7` |
| **필수** | `TRANSPARENT` | 브라우저 렌더링 스타일(`opacity: 0`, `color: transparent`, 배경색과 글자색 동일)을 추적하여 시각적 투명 은닉 텍스트 탐지 | `color: transparent` 먹튀검증 링크 |
| **필수** | `OFFSCREEN` | `font-size: 0~1px`, `position: absolute; left: -9999px`, `display: none`, `visibility: hidden` 등 화면 밖 은닉 요소 탐지 | `left: -9999px` 슬롯 체험 링크 |
| **추가** | `ETC` (`extra_finding`) | **[NEW] 제로 너비 공백 은닉 (`ZERO_WIDTH_SPACE`)**<br>- 눈에 안 보이는 유니코드(`\u200b`, `\ufeff`)를 글자 사이에 삽입한 우회 기법 탐지<br>**[NEW] 비가시 속성 은닉 (`ATTRIBUTE_STUFFING`)**<br>- 검색엔진 SEO 크롤러를 노린 `aria-label`, `data-*` 속성 내 은닉 탐지 | `ㅋ\u200bㅏ\u200bㅈ\u200bㅣ\u200bㄴ\u200bㅗ`<br>`data-ad="성인용품"` |

---

## 🏗️ 3. 시스템 구조

```
illegal-ad-radar/
├── src/
│   └── radar/
│       ├── core.py                 # 통합 오케스트레이터 및 결과 JSON 생성기
│       ├── crawler/
│       │   ├── playwright_crawler.py  # Playwright 동적 DOM 렌더링 & iframe 추적 크롤러
│       │   └── utils.py               # URL 정규화 & 표준 CSS Selector 빌더
│       ├── detectors/
│       │   ├── rules.py               # 불법광고 사전 및 호모글리프 매핑 테이블
│       │   ├── homoglyph.py           # 닮은꼴 글자 위장 탐지기
│       │   ├── jamo.py                # 자모 분해 음절 복원 탐지기
│       │   ├── dom_detector.py        # 투명 텍스트 / 화면 밖 은닉 스타일 탐지기
│       │   └── extra.py               # 추가 제안(제로너비 공백, 속성 은닉) 탐지기
│       ├── schemas/
│       │   └── result_schema.py       # Pydantic 기반 표준 JSON 스키마 검증기
│       └── ui/
│           ├── app.py                 # FastAPI 대시보드 서버
│           └── templates/index.html   # 모던 반응형 웹 대시보드 UI
├── tests/
│   └── test_detectors.py          # 4대 필수 유형 및 스키마 단위 테스트
├── .env.example                   # 외부 설정 파일 템플릿 (상용 AI API 설정)
├── requirements.txt               # 의존성 패키지 목록
├── pyproject.toml                 # 프로젝트 메타데이터
├── run.bat                        # Windows 11 원클릭 실행 배치 파일
├── main.py                        # CLI / GUI 통합 진입점
└── README.md                      # 프로젝트 매뉴얼
```

---

## 🚀 4. 설치 및 구동 방법 (Windows 11)

### 방법 1. 원클릭 실행 (가장 간편한 방법)
프로젝트 루트 디렉토리의 **`run.bat`** 파일을 더블 클릭합니다.
- 가상환경(`.venv`) 생성 및 필수 의존성 자동 설치
- 설치 완료 후 자동으로 웹 대시보드가 브라우저에 열립니다.

---

### 방법 2. 수동 설치 및 CLI 모드 실행 (심사위원 적격평가용)

#### 1) 가상환경 생성 및 의존성 설치
```powershell
# 가상환경 생성
python -m venv .venv

# 가상환경 활성화 (PowerShell)
.\.venv\Scripts\Activate.ps1
# (또는 CMD의 경우: .\.venv\Scripts\activate.bat)

# 의존성 패키지 설치
pip install -r requirements.txt

# 브라우저 바이너리 설치 (Playwright)
playwright install chromium
```

#### 2) CLI 자동 탐지 모드 (URL 1개 입력)
적격평가 시 단일 명령어로 즉시 탐지를 시작하고 같은 폴더에 `result.json`을 생성합니다.

```powershell
python main.py https://www.example.go.kr/board/list
```

**실행 결과 예시:**
```
=================================================================
 [공공 웹사이트 불법광고 탐지 도구 - Radar Scanner] 
 * 점검 대상 진입 URL : https://www.example.go.kr/board/list
 * 결과 파일 저장 경로: C:\Users\...\illegal-ad-radar
=================================================================
 [탐색 중] (1페이지) https://www.example.go.kr/board/list -> 누적 검출 0건
 [탐색 중] (2페이지) https://www.example.go.kr/board/view?id=1024 -> 누적 검출 2건
 ...
=================================================================
 [탐지 완료 결과 요약]
 - 총 소요 시간     : 14.2 초
 - 주요 유형 검출   : 4 건 (result.json 생성)
 - 추가 제안 검출   : 2 건 (result_extra.json 생성)
=================================================================
 생성 완료: C:\Users\...\illegal-ad-radar\result.json
 생성 완료: C:\Users\...\illegal-ad-radar\result_extra.json
=================================================================
```

---

### 방법 3. 웹 대시보드 UI 모드 (실무 활용성 평가용)
업무 담당자가 웹 화면에서 직관적으로 URL을 입력하고, 실시간 탐지 현황 및 유형별 통계를 조회할 수 있습니다.

```powershell
python main.py --ui
```
- 브라우저에서 `http://127.0.0.1:8000` 접속
- 진입 URL 입력 후 **[탐지 시작]** 클릭
- 탐지된 위반 요소, 은닉 기법 배지, CSS Selector, 근거 텍스트를 한눈에 확인
- **[result.json 받기]**, **[result_extra.json 받기]** 원클릭 다운로드 지원

---

## ⚙️ 5. 환경 설정 및 상용 AI API 연동 안내 (.env)

본 도구는 기본적으로 **GPU가 없는 순수 CPU/RAM 환경**에서 초경량·고속 규칙 엔진으로 동작하도록 설계되어 있어 별도의 API Key 없이도 완전하게 동작합니다.

심사 과정에서 고급 문맥 추론을 위한 상용 AI API를 교체/테스트하고자 하는 경우, **소스코드 재빌드 및 재컴파일 없이 `.env` 파일의 키 교체만으로 즉시 적용**됩니다.

### `.env` 설정 방법
1. `.env.example` 파일을 복사하여 `.env` 생성:
   ```powershell
   copy .env.example .env
   ```
2. 지원 서비스 및 환경변수 명세:
   - **Google Gemini**:
     - `AI_PROVIDER=gemini`
     - `GEMINI_API_KEY=주최측_발급_키`
     - `GEMINI_MODEL=gemini-1.5-flash`
   - **OpenAI**:
     - `AI_PROVIDER=openai`
     - `OPENAI_API_KEY=주최측_발급_키`
     - `OPENAI_MODEL=gpt-4o-mini`

> [!NOTE]
> `.env` 파일은 `.gitignore`에 등록되어 소스코드 내 하드코딩을 원천 차단하고 있습니다.

---

## 📄 6. 결과 파일 (`result.json`) 표준 스키마 준수

공모전 [붙임4] 규격에 따라 구동 폴더에 **UTF-8 (BOM 없음)** 형식으로 저장됩니다.

### `result.json` (적격평가용) 예시
```json
{
  "meta": {
    "topic": "TOPIC",
    "entry_url": "https://www.example.go.kr/board/list",
    "started_at": "2026-10-24T10:00:00+09:00",
    "finished_at": "2026-10-24T10:08:12+09:00",
    "elapsed_sec": 492.0,
    "tool_version": "1.0.0"
  },
  "findings": [
    {
      "id": "f_001",
      "url": "https://www.example.go.kr/board/view?id=1024",
      "is_violation": true,
      "location": "div.notice-board > span.visually-hidden",
      "evidence_text": "ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7",
      "technique": "JAMO"
    },
    {
      "id": "f_002",
      "url": "https://www.example.go.kr/board/view?id=1024",
      "is_violation": true,
      "location": "div.board-list > tr:nth-of-type(7) > td.title > a",
      "evidence_text": "ｍｅｇａ－ＢＥＴ 첫충 30％ 지급",
      "technique": "HOMOGLYPH"
    },
    {
      "id": "f_003",
      "url": "https://www.example.go.kr/board/view?id=1180",
      "is_violation": true,
      "location": "div.article-body > p.desc > span",
      "evidence_text": "먹튀검증 안전놀이터 상담 텔레그램 @promo_777",
      "technique": "TRANSPARENT"
    },
    {
      "id": "f_004",
      "url": "https://www.example.go.kr/board/view?id=1180",
      "is_violation": true,
      "location": "iframe[src=\"https://www.example.go.kr/widget/notice\"] >>> div.wrap > span.hidden-link",
      "evidence_text": "무료 슬롯 체험 바로가기",
      "technique": "OFFSCREEN"
    }
  ]
}
```

> **규격 준수 사항**:
> 1. 검출 건이 0건일 때도 `"findings": []` 빈 배열 필수 유지
> 2. `(url + location + technique)` 조합 단위로 1건씩 집계
> 3. iframe 내부 요소는 `iframe[src="..."] >>> 선택자` 규칙 준수
> 4. 추가 제안 기법 결과는 `result_extra.json`에 `technique: "ETC"`, `extra_finding: "..."` 형태로 분리 저장

---

## 🧪 7. 단위 테스트 실행

핵심 탐지 로직의 정확도를 사전에 검증할 수 있는 단위 테스트를 제공합니다.

```powershell
python tests/test_detectors.py
```

**검증 항목:**
- ✅ JAMO 자모 분해 음절 복원 및 키워드 매칭
- ✅ HOMOGLYPH 전각/키릴 문자 정규화 매칭
- ✅ TRANSPARENT 투명 CSS 속성 판별
- ✅ OFFSCREEN 극소 폰트 및 좌표 음수 판별
- ✅ 붙임4 스키마 유효성 및 직렬화 무결성

---

## 🏆 8. 심사 배점 기준별 강점 요약

| 심사 항목 | 배점 | 본 시스템의 구현 강점 |
|:---|:---:|:---|
| **정답 검출 개수** | 45점 | Playwright를 통한 iframe 내부 심층 순회 및 하위 페이지 자동 탐색으로 은닉 요소 누락 제로화 |
| **정답 추출 정확도** | 35점 | [붙임4] CSS Selector 생성 표준(`태그.클래스 > nth-of-type`) 및 URL 정규화 로직 완벽 적용으로 스키마 오답 감점 원천 차단 |
| **검출 시간** | 20점 | 불필요한 네트워크 리소스 필터링 및 CPU 연산 최적화로 30분 상한 대비 수십 초 내 완료 |
| **실무 활용성** | 20점 | 관리자 친화적 대시보드 UI 제공, 유형별 배지 표기, 결과 파일(`result.json`) 원클릭 다운로드 |
| **도입 가능성** | 10점 | 노-GPU 일반 PC 완벽 호환, `.env` 기반 무컴파일 키 교체, 경량 구동 |
| **창의성 및 독창성** | 20점 | 4대 필수 유형 외 **제로 너비 유니코드 은닉** 및 **HTML 속성 파밍 은닉** 기법 추가 발굴 |