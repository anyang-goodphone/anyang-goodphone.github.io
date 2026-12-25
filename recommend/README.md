# 추천템 페이지 데이터 관리 (현재 01~60번 중 54종)

`recommend/index.html`의 상품 카드·대분류/소분류 필터·개수는 **`products.json` 하나에서 생성**됩니다.
HTML을 직접 고치지 말고 데이터를 고친 뒤 빌드하세요.

```
recommend/
  products.json   ← 상품 데이터 (대분류 groups + 상품 items)
  build.py        ← 카드·필터·개수를 HTML의 AUTO 구간에 채우는 스크립트
  index.html      ← 결과 페이지 (AUTO 구간 밖은 손으로 관리)
  img/itemN.jpg   ← 상품 이미지
```

## 상품 추가 (다음 번호부터)

1. 이미지를 `recommend/img/item21.jpg` 처럼 넣습니다(권장 900px 폭).
2. `products.json`의 `items` 배열에 이어서 추가합니다.

```json
{
  "num": "21",
  "group": "appliance",
  "sub": "",
  "brand": "브랜드명",
  "title": "상품명",
  "desc": "설명",
  "note": "선택 안내(없으면 빈 문자열)",
  "price": "29,900원",
  "priceSub": "로켓배송",
  "image": "img/item21.jpg",
  "width": 900,
  "height": 675,
  "alt": "이미지 대체 텍스트",
  "href": "https://link.coupang.com/a/...",
  "review": "",
  "keywords": "21 21 검색어 검색어"
}
```

3. `python3 recommend/build.py` 실행 → 커밋·푸시.

- `group` 은 대분류 key, `sub` 는 그 대분류의 소분류 key 입니다.
- 소분류가 있는 대분류에 넣을 때는 `sub` 를 반드시 그중 하나로 지정하세요(예: 충전기 → `"charger"`).
- 소분류가 없는 대분류(생활·관리, 차량용품, 소형 가전)는 `sub` 를 `""` 로 둡니다.
- 번호는 문자열("21")로, 중복 없이 넣으세요. 정렬은 번호 기준으로 자동입니다.
- **사진을 실제로 확인하지 못한 상품은 넣지 않습니다**(2026-12-17 기준 11·13·19·27·33·39번 6종 제외). 제외한 번호는 다시 쓰지 않고 비워 둡니다.

## 대분류 · 소분류 (2026-12 기준)

| 대분류 | key | 소분류 | 현재 상품 (54종) |
|---|---|---|---|
| 케이스 | case | 다이어리 `case-diary` · 맥세이프 `case-magsafe` · 일반 `case-normal` | 10 (38·53·54 다이어리, 01·08·42 맥세이프, 20·40·41·55 일반) |
| 보호필름 | film | 액정보호 `film-screen` · 카메라 보호 `film-camera` | 6 (07·36·47·48·49 액정, 10 카메라) |
| 충전용품 | charge | 충전기 `charger` · 케이블 `cable` · 보조배터리 `powerbank` | 16 (05·06·09·35·50·51·52 충전기, 02·29·43·44·45·46 케이블, 04·15·34 보조배터리) |
| 거치대 | stand | 일반 `stand-normal` · 무선충전 `stand-wireless` · 맥세이프 `stand-magsafe` | 3 (16·37 일반, 03 무선충전) |
| 워치·이어폰 | audio | 이어폰 `audio-buds` · 워치 밴드 `audio-watch` | 2 (14 이어폰, 17 워치) |
| 생활·관리 | living | — (단일) | 2 (12·18) |
| 차량용품 | car | — (단일) | 1 (30 카플레이 동글) |
| 소형 가전 | appliance | — (단일) | 14 (21·32 전기장판·전기요, 22·24·31 히터·온풍기, 23 가습기, 25 손난로, 26 청소기, 28 찜질기, 56 전기담요, 57 보풀제거기, 58 공기청정기, 59 라면포트, 60 스팀다리미) |

- **개수가 0인 대분류·소분류 버튼은 만들어지지 않습니다.** 상품이 추가되면 그때 자동으로 나타납니다.
  (예: 맥세이프 거치대는 상품이 빠지면 버튼도 사라짐)
- 새 분류가 필요하면 `groups` 에 `{"key","label","emoji","subgroups":[{"key","label"}]}` 를 추가하고 `items` 의 `group`/`sub` 에 그 key를 쓰면 됩니다.

## 동작

- 대분류 버튼 → 그 대분류 상품 전체, `전체` → 54종 전부.
- 대분류를 고르면 그 아래 소분류 줄이 나타나 한 번 더 좁힐 수 있습니다.
- 검색은 상품명·브랜드·설명·분류명을 대상으로 하며, **고른 대분류·소분류 안에서 함께 적용**됩니다.
- 결과가 0건이면 안내 문구가 나옵니다.
- 히어로의 총 개수·상품 번호 범위는 `<!-- AUTO:TOTAL:START -->54<!-- AUTO:TOTAL:END -->` 토큰이 자동 치환됩니다.
  (`<head>` 의 meta description 은 수동이므로 상품이 크게 늘면 함께 손봐 주세요.)

`python3 recommend/build.py --check` 로 HTML이 데이터와 어긋났는지 확인할 수 있습니다.

## 2026-12-24 추가 — 기종별 액세서리 연동 뼈대

### 파일

```
recommend/
  products.json    ← 상품 데이터 (기존 150종 100% 유지 + 선택 필드)
  models.json      ← 기종 카탈로그 (브랜드·시리즈·기종 id·모델코드·별칭) — 단일 기준
  build.py         ← index.html AUTO 구간 + acc-index.json 생성
  acc-index.json   ← 공식몰·VIP몰 기종 상세 모달 하단 추천 블록이 읽는 경량 인덱스 (build.py 가 생성, 직접 수정 금지)
```

### products.json 선택 필드 (기존 150종은 그대로, 새 상품부터 채우면 됨)

| 필드 | 값 | 설명 |
|---|---|---|
| `device_brand` | `"samsung"` · `"apple"` · `"universal"` | 범용 상품은 생략(또는 `"universal"`). **주의: 기존 `brand` 는 제조사(신지모루 등)라 그대로 둔다.** |
| `series` | `"S"` · `"Z"` · `"A"` · `"kids"` (삼성) / `"18"` · `"17"` · `"air"` · `"15"` (아이폰) | 기종 시리즈. 브랜드 공통 상품이면 `""` 또는 생략 |
| `models` | `["s26", "s26plus"]` 처럼 `models.json` 의 기종 `id` 배열 | 제목에 특정 기종이 명확할 때만 채운다. 모르면 비워 둔다(범용) |
| `style` | 케이스: `다이어리` · `맥세이프` · `투명/맥세이프` · `슬림/하드` · `카드/지갑형` · `범퍼/충격방지` · `키즈/스트랩` · `일반` / 필름: `강화유리` · `AR 저반사` · `사생활 보호` · `지문방지` · `방탄` · `카메라` · `기타` | 케이스·필름 세부 유형 필터 (허용 목록은 `build.py`의 `CASE_STYLES`·`FILM_STYLES`) |
| `item_type` | 생략 시 `group` 값 | `case` `film` `charge` `stand` `audio` `living` `car` `appliance` |
| `universal_fallback` | `true` | 공용 필수 추천템(충전기·케이블·거치대 4종 = 06·50·66·70번) |

### 기종 추가·링크 연동 방법 (비서3 인계용)

1. 새 기종이 홈페이지 `phoneData` 에 생기면 `recommend/models.json` 의 `models` 배열에
   `{"id":"...", "brand":"samsung|apple", "series":"...", "name":"표시명", "codes":["SM-..."], "aliases":["검색어"], "current":true}` 를 추가한다.
   `codes`·`aliases` 는 `/recommend/?model=...` 검색과 모달 매칭에 함께 쓰인다.
2. 새 쿠팡 상품은 `products.json` 에 넣고 `device_brand`·`series`·`models`·`style` 을 채운다.
3. `python3 recommend/build.py` → 커밋·푸시. (홈페이지·VIP 모달 하단 추천 및 `acc-index.json` 까지 한 번에 갱신)

### URL 파라미터 (`/recommend/`)

- `?model=s26` 또는 `?model=SM-S942N` 또는 `?model=플립8` → 기종 선택(모델 id·모델코드·별칭·이름 모두 매칭)
- `?brand=samsung&series=S` · `?cat=film&sub=사생활` · `?style=privacy` · `?style=ar`(AR 저반사) · `?style=kids-strap`(키즈/스트랩) · 기존 `?item=01` · `?q=검색어` 조합 지원
- 전용 상품이 0건인 기종으로 들어오면 "준비 중" 배너와 공용 필수 추천템(universal_fallback) 4종이 자동 노출된다.


### 2026-12-24 1차 51종 배치 (비서3 `@parkgwangugai32` 발급 링크)

- 151~199번 49종 추가(케이스 36 · 보호필름 10 · 보조배터리 1 · 거치대 2). 기존 150종은 무손실 유지.
- 사진 미확보 2종(배치 8번 갤럭시 s26 카드 케이스 · 배치 42번 플레스 갤럭시S26 사생활 보호 필름)은 번호를 부여하지 않고 보류.
- `AR 저반사`(`ar`), `키즈/스트랩`(`kids-strap`) 유형을 `build.py` 허용 목록에 추가.
- 공용 3종(보조배터리·차량용 맥세이프 거치대 2종)은 `universal_fallback=false`로 두고 일반 분류(보조배터리·무선충전 거치대)에만 노출.

### 2026-12-25 2차 33종 배치 (비서3 `@parkgwangugai32` 발급 링크)

- 200~230번 31종 추가(케이스 17 · 보호필름 14). 기존 199종은 무손실 유지.
- 2차 배치 17번·18번 2종은 상품ID(`9165442040`·`9281634026`)와 제목·가격이 어긋나(4UPrice 기준 9165442040=쥬땜스 A17 지갑 케이스 21,880원, 9281634026=그레이스 A17 다이어리 29,500원, 배치 18번 제목의 A17 방탄필름은 9774517641 1,980원) 번호를 부여하지 않고 보류.
- 삼성 정품 AR 필름 4종(EF-US942·EF-US937·EF-UF776·EF-UF971)은 `style=AR 저반사`, note 에 `매장 사장님 2년째 실사용 추천(삼성 정품 AR 필름)` 표기.
- 2차 배치 7번(삼성 AR 2p 세트)은 제목에 기종이 없어 `models=[]` 유지.
- 사진 출처: 쿠팡 상품ID 대조(4UPrice·바닥가·로우차트·최저가) → 쿠팡 CDN 900×675 변환.
