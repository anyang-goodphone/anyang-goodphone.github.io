# 추천템 페이지 데이터 관리

`recommend/index.html`의 상품 카드·카테고리 필터·개수 표시는 **`products.json` 하나에서 생성**됩니다.
HTML을 직접 고치지 말고 데이터를 고친 뒤 빌드하세요.

## 21~40번 상품 추가

1. 이미지를 `recommend/img/item21.jpg` 처럼 넣습니다(권장 900px 폭).
2. `products.json`의 `items` 배열에 이어서 추가합니다.

```json
{
  "num": "21",
  "cat": "appliance",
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

## 카테고리

`products.json`의 `categories`에 순서대로 정의되어 있습니다.
`cat` 값은 이 목록의 `key`를 씁니다.

| key | 라벨 | 현재 |
|---|---|---|
| case | 케이스·지갑 | 01 · 08 · 20 |
| film | 보호필름 | 07 · 10 |
| charger | 충전기 | 05 · 06 |
| cable | 케이블 | 02 |
| powerbank | 보조배터리 | 04 · 15 |
| stand | 거치대·그립 | 11 · 16 |
| car | 차량용 | 03 · 09 |
| audio | 워치·이어폰 | 14 · 17 |
| living | 생활·관리 | 12 · 13 · 18 · 19 |
| appliance | 소형 가전 | (아직 없음 — 상품이 들어오면 버튼 자동 표시) |

개수가 0인 카테고리는 필터 버튼이 만들어지지 않고, 상품이 추가되면 자동으로 나타납니다.
새 카테고리가 필요하면 `categories`에 `{"key","label","emoji"}`를 추가하고 `items`의 `cat`에 그 key를 쓰면 됩니다.

`python3 recommend/build.py --check` 로 HTML이 데이터와 어긋났는지 확인할 수 있습니다.
