# 추천템 페이지 데이터 관리 (현재 01~42번 42종)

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
- 소분류가 없는 대분류(생활·관리, 소형 가전)는 `sub` 를 `""` 로 둡니다.
- 번호는 문자열("21")로, 중복 없이 넣으세요. 정렬은 번호 기준으로 자동입니다.

## 대분류 · 소분류 (2026-12 기준)

| 대분류 | key | 소분류 | 현재 상품 (42종) |
|---|---|---|---|
| 케이스 | case | 다이어리 `case-diary` · 맥세이프 `case-magsafe` · 일반 `case-normal` | 8 (38·39 다이어리, 01·08·42 맥세이프, 20·40·41 일반) |
| 보호필름 | film | 액정보호 `film-screen` · 카메라 보호 `film-camera` | 3 (07·36 액정, 10 카메라) |
| 충전용품 | charge | 충전기 `charger` · 케이블 `cable` · 보조배터리 `powerbank` | 10 (05·06·09·35 충전기, 02·29 케이블, 04·15·33·34 보조배터리) |
| 거치대 | stand | 일반 `stand-normal` · 무선충전 `stand-wireless` · 맥세이프 `stand-magsafe` | 4 (16·37 일반, 03 무선충전, 11 맥세이프) |
| 워치·이어폰 | audio | 이어폰 `audio-buds` · 워치 밴드 `audio-watch` | 2 (14 이어폰, 17 워치) |
| 생활·관리 | living | — (단일) | 4 (12·13·18·19) |
| 차량용품 | car | — (단일) | 1 (30 카플레이 동글) |
| 소형 가전 | appliance | — (단일) | 10 (21·32 전기장판·전기요, 22·24·31 히터·온풍기, 23 가습기, 25 손난로, 26 청소기, 27 제습기, 28 찜질기) |

- **개수가 0인 대분류·소분류 버튼은 만들어지지 않습니다.** 상품이 추가되면 그때 자동으로 나타납니다.
  (예: 다른 소분류에 상품이 없는 동안에는 그 버튼이 보이지 않음)
- 새 분류가 필요하면 `groups` 에 `{"key","label","emoji","subgroups":[{"key","label"}]}` 를 추가하고 `items` 의 `group`/`sub` 에 그 key를 쓰면 됩니다.

## 동작

- 대분류 버튼 → 그 대분류 상품 전체, `전체` → 42종 전부.
- 대분류를 고르면 그 아래 소분류 줄이 나타나 한 번 더 좁힐 수 있습니다.
- 검색은 상품명·브랜드·설명·분류명을 대상으로 하며, **고른 대분류·소분류 안에서 함께 적용**됩니다.
- 결과가 0건이면 안내 문구가 나옵니다.
- 히어로의 총 개수·상품 번호 범위는 `<!-- AUTO:TOTAL:START -->42<!-- AUTO:TOTAL:END -->` 토큰이 자동 치환됩니다.
  (`<head>` 의 meta description 은 수동이므로 상품이 크게 늘면 함께 손봐 주세요.)

`python3 recommend/build.py --check` 로 HTML이 데이터와 어긋났는지 확인할 수 있습니다.
