#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recommend/build.py — products.json 하나만 고치면 카드·필터·개수가 함께 갱신된다.

사용법:
    python3 recommend/build.py            # recommend/index.html 안의 AUTO 구간을 다시 채운다
    python3 recommend/build.py --check    # 현재 HTML이 products.json과 일치하는지 확인만 한다

21~40번 상품 추가 방법:
    1) 이미지 파일을 recommend/img/itemN.jpg 로 넣는다
    2) recommend/products.json 의 "items" 배열에 {num, cat, ...} 를 이어서 추가한다
       (cat 은 categories 의 key. '소형 가전'은 "appliance")
    3) python3 recommend/build.py 실행 → 커밋/푸시
    ※ 개수가 0인 카테고리는 버튼이 만들어지지 않고, 상품이 들어오면 자동으로 나타난다.
"""
import json, pathlib, sys, html

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "products.json"
PAGE = ROOT / "index.html"

MARKERS = {
    "pills": ("<!-- AUTO:PILLS:START -->", "<!-- AUTO:PILLS:END -->"),
    "cards": ("<!-- AUTO:CARDS:START -->", "<!-- AUTO:CARDS:END -->"),
    "chips": ("<!-- AUTO:CHIPS:START -->", "<!-- AUTO:CHIPS:END -->"),
    "count": ("<!-- AUTO:COUNT:START -->", "<!-- AUTO:COUNT:END -->"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def build():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    cats = data["categories"]
    items = data["items"]
    by_key = {c["key"]: c for c in cats}

    # 번호 오름차순 · 중복 번호 금지
    nums = [it["num"] for it in items]
    assert len(nums) == len(set(nums)), "중복된 상품 번호: %s" % nums
    items = sorted(items, key=lambda it: it["num"])

    counts = {}
    for it in items:
        assert it["cat"] in by_key, "알 수 없는 카테고리 key: %s (%s번)" % (it["cat"], it["num"])
        counts[it["cat"]] = counts.get(it["cat"], 0) + 1

    visible = [c for c in cats if counts.get(c["key"], 0) > 0]   # 0개 카테고리는 버튼 미생성
    total = len(items)

    # ---- 카테고리 필터 버튼 ----
    pills = ['<button type="button" class="rec-pill is-active" data-filter="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>' % total]
    for c in visible:
        pills.append(
            '<button type="button" class="rec-pill" data-filter="%s" aria-pressed="false">%s %s <span class="cnt">%d</span></button>'
            % (esc(c["key"]), c["emoji"], esc(c["label"]), counts[c["key"]]))
    pills_html = "\n".join("          " + p for p in pills)

    # ---- 히어로 카테고리 칩 ----
    chips_html = "\n".join(
        '          <span class="rec-chip">%s %s %d</span>' % (c["emoji"], esc(c["label"]), counts[c["key"]])
        for c in visible)

    # ---- 상품 카드 ----
    cards = []
    for it in items:
        label = by_key[it["cat"]]["label"]
        kw = " ".join(x for x in [it.get("keywords", ""), label, it["brand"], it["title"], it.get("desc", "")] if x)
        note = ('\n            <p class="rec-note">%s</p>' % esc(it["note"])) if it.get("note") else ""
        review = ""
        if it.get("review"):
            review = ('\n              <a class="rec-btn-sub" href="%s" target="_blank" rel="noopener">후기 글</a>'
                      % esc(it["review"]))
        cards.append("""        <article class="rec-card" data-num="{num}" data-cat="{cat}" data-keywords="{kw}">
          <div class="rec-thumb">
            <img src="{img}" alt="{alt}" loading="lazy" width="{w}" height="{h}" />
            <span class="rec-num">{num}</span>
            <span class="rec-cat">{label}</span>
          </div>
          <div class="rec-body">
            <span class="rec-brand">{brand}</span>
            <h3 class="rec-title">{title}</h3>
            <p class="rec-desc">{desc}</p>{note}
            <div class="rec-price-row">
              <span class="rec-price">{price}</span>
              <span class="rec-price-sub">{price_sub}</span>
            </div>
            <div class="rec-actions">
              <a class="rec-btn-main" href="{href}" target="_blank" rel="noopener sponsored">쿠팡에서 바로 보기 →</a>{review}
            </div>
          </div>
        </article>""".format(
            num=esc(it["num"]), cat=esc(it["cat"]), kw=esc(kw), img=esc(it["image"]), alt=esc(it["alt"]),
            w=it.get("width", "900"), h=it.get("height", "675"), label=esc(label), brand=esc(it["brand"]),
            title=esc(it["title"]), desc=esc(it["desc"]), note=note, price=esc(it["price"]),
            price_sub=esc(it["priceSub"]), href=esc(it["href"]), review=review))
    cards_html = "\n".join(cards)

    count_text = ("전체 %d종 · 로켓배송" % total) if len(visible) == len(cats) else ("전체 %d종 · %d가지 종류" % (total, len(visible)))

    blocks = {"pills": pills_html, "cards": cards_html, "chips": chips_html, "count": count_text}
    page = PAGE.read_text(encoding="utf-8")
    out = page
    for key, (start, end) in MARKERS.items():
        i, j = out.index(start), out.index(end)
        assert i < j, key
        out = out[:i + len(start)] + "\n" + blocks[key] + "\n" + out[j:]

    summary = " | ".join("%s %d" % (c["label"], counts[c["key"]]) for c in visible)
    empty = [c["label"] for c in cats if counts.get(c["key"], 0) == 0]
    return out, page, total, summary, empty


def main():
    out, page, total, summary, empty = build()
    if "--check" in sys.argv:
        print("OK" if out == page else "MISMATCH — build.py 를 실행하세요")
        print("총 %d종 | %s" % (total, summary))
        return 0 if out == page else 1
    PAGE.write_text(out, encoding="utf-8")
    print("wrote %s — 총 %d종" % (PAGE.name, total))
    print("카테고리: " + summary)
    if empty:
        print("0개라 버튼 미표시(상품 추가 시 자동 표시): " + ", ".join(empty))
    return 0


if __name__ == "__main__":
    sys.exit(main())
