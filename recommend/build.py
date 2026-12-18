#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recommend/build.py — products.json 하나만 고치면 카드·대분류/소분류 필터·개수가 함께 갱신된다.

사용법:
    python3 recommend/build.py            # recommend/index.html 안의 AUTO 구간을 다시 채운다
    python3 recommend/build.py --check    # 현재 HTML이 products.json과 일치하는지 확인만 한다

21~40번 상품 추가 방법:
    1) 이미지 파일을 recommend/img/itemN.jpg 로 넣는다
    2) recommend/products.json 의 "items" 배열에 {num, group, sub, ...} 를 이어서 추가한다
       - group: groups[].key (대분류)  ·  sub: 그 대분류의 subgroups[].key (소분류, 없으면 "")
       - 휴대폰 액세서리가 아닌 것(겨울 소형 난방용품 등)은 group="appliance"
    3) python3 recommend/build.py 실행 → 커밋/푸시
    ※ 개수가 0인 대분류·소분류 버튼은 만들어지지 않고, 상품이 들어오면 자동으로 나타난다.
"""
import json, pathlib, re, sys, html

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "products.json"
PAGE = ROOT / "index.html"

TOTAL_START = "<!-- AUTO:TOTAL:START -->"
TOTAL_END = "<!-- AUTO:TOTAL:END -->"

MARKERS = {
    "pills": ("<!-- AUTO:PILLS:START -->", "<!-- AUTO:PILLS:END -->"),
    "subgroups": ("<!-- AUTO:SUBGROUPS:START -->", "<!-- AUTO:SUBGROUPS:END -->"),
    "cards": ("<!-- AUTO:CARDS:START -->", "<!-- AUTO:CARDS:END -->"),
    "chips": ("<!-- AUTO:CHIPS:START -->", "<!-- AUTO:CHIPS:END -->"),
    "count": ("<!-- AUTO:COUNT:START -->", "<!-- AUTO:COUNT:END -->"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def build():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    groups = data["groups"]
    items = sorted(data["items"], key=lambda it: int(it["num"]))
    gmap = {g["key"]: g for g in groups}

    nums = [it["num"] for it in items]
    assert len(nums) == len(set(nums)), "중복된 상품 번호: %s" % nums

    # 데이터 정합성 + 개수 집계
    gcount, scount = {}, {}
    for it in items:
        g = it["group"]
        assert g in gmap, "알 수 없는 대분류 key: %s (%s번)" % (g, it["num"])
        subs = [s["key"] for s in gmap[g]["subgroups"]]
        sub = it.get("sub", "") or ""
        if subs:
            assert sub in subs, "알 수 없는 소분류 key: %r (%s번 / %s)" % (sub, it["num"], g)
        else:
            assert sub == "", "소분류가 없는 대분류인데 sub=%r (%s번)" % (sub, it["num"])
        gcount[g] = gcount.get(g, 0) + 1
        if sub:
            scount[(g, sub)] = scount.get((g, sub), 0) + 1

    total = len(items)
    visible_groups = [g for g in groups if gcount.get(g["key"], 0) > 0]   # 0개는 버튼 미생성

    # ---- 대분류 필터 버튼 ----
    pills = ['<button type="button" class="rec-pill is-active" data-group="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>' % total]
    for g in visible_groups:
        pills.append(
            '<button type="button" class="rec-pill" data-group="%s" aria-pressed="false">%s %s <span class="cnt">%d</span></button>'
            % (esc(g["key"]), g["emoji"], esc(g["label"]), gcount[g["key"]]))
    pills_html = "\n".join("          " + p for p in pills)

    # ---- 소분류 줄 (대분류를 골랐을 때만 보임) ----
    rows = []
    for g in visible_groups:
        subs = [s for s in g["subgroups"] if scount.get((g["key"], s["key"]), 0) > 0]
        if not subs:
            continue
        btns = ['<button type="button" class="rec-subpill is-active" data-sub="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>' % gcount[g["key"]]]
        for s in subs:
            btns.append(
                '<button type="button" class="rec-subpill" data-sub="%s" aria-pressed="false">%s <span class="cnt">%d</span></button>'
                % (esc(s["key"]), esc(s["label"]), scount[(g["key"], s["key"])]))
        rows.append(
            '        <div class="rec-subrow" data-group="%s" hidden>\n'
            '          <span class="rec-sublabel">%s 소분류</span>\n'
            '          <div class="rec-subpills" role="group" aria-label="%s 소분류">\n'
            '%s\n'
            '          </div>\n'
            '        </div>' % (esc(g["key"]), esc(g["label"]), esc(g["label"]),
                               "\n".join("            " + b for b in btns)))
    rows_html = "\n".join(rows)

    # ---- 히어로 대분류 칩 ----
    chips_html = "\n".join(
        '          <span class="rec-chip">%s %s %d</span>' % (g["emoji"], esc(g["label"]), gcount[g["key"]])
        for g in visible_groups)

    # ---- 상품 카드 ----
    cards = []
    for it in items:
        g = gmap[it["group"]]
        sub = it.get("sub", "") or ""
        label = next((s["label"] for s in g["subgroups"] if s["key"] == sub), g["label"]) if sub else g["label"]
        kw = " ".join(x for x in [it.get("keywords", ""), g["label"], label, it["brand"],
                                  it["title"], it.get("desc", "")] if x)
        note = ('\n            <p class="rec-note">%s</p>' % esc(it["note"])) if it.get("note") else ""
        review = ""
        if it.get("review"):
            review = ('\n              <a class="rec-btn-sub" href="%s" target="_blank" rel="noopener">후기 글</a>'
                      % esc(it["review"]))
        cards.append("""        <article class="rec-card" data-num="{num}" data-group="{group}" data-sub="{sub}" data-keywords="{kw}">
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
            num=esc(it["num"]), group=esc(it["group"]), sub=esc(sub), kw=esc(kw), img=esc(it["image"]),
            alt=esc(it["alt"]), w=it.get("width", "900"), h=it.get("height", "675"), label=esc(label),
            brand=esc(it["brand"]), title=esc(it["title"]), desc=esc(it["desc"]), note=note,
            price=esc(it["price"]), price_sub=esc(it["priceSub"]), href=esc(it["href"]), review=review))
    cards_html = "\n".join(cards)

    count_text = "전체 %d종 · %d가지 분류" % (total, len(visible_groups))

    blocks = {"pills": pills_html, "subgroups": rows_html, "cards": cards_html,
              "chips": chips_html, "count": count_text}
    page = PAGE.read_text(encoding="utf-8")
    out = page
    for key, (start, end) in MARKERS.items():
        i, j = out.index(start), out.index(end)
        assert i < j, key
        out = out[:i + len(start)] + "\n" + blocks[key] + "\n" + out[j:]

    # 총 개수는 문장 안에 들어가므로 줄바꿈 없이 여러 곳을 한꺼번에 치환한다
    total_re = re.compile(re.escape(TOTAL_START) + r".*?" + re.escape(TOTAL_END), re.S)
    out = total_re.sub(TOTAL_START + str(total) + TOTAL_END, out)

    summary = " | ".join(
        "%s %d" % (g["label"], gcount[g["key"]]) +
        ("(" + ", ".join("%s %d" % (s["label"], scount[(g["key"], s["key"])])
                         for s in g["subgroups"] if scount.get((g["key"], s["key"]), 0) > 0) + ")"
         if any(scount.get((g["key"], s["key"]), 0) for s in g["subgroups"]) else "")
        for g in visible_groups)
    empty = [g["label"] for g in groups if gcount.get(g["key"], 0) == 0]
    return out, page, total, summary, empty


def main():
    out, page, total, summary, empty = build()
    if "--check" in sys.argv:
        print("OK" if out == page else "MISMATCH — build.py 를 실행하세요")
        print("총 %d종 | %s" % (total, summary))
        return 0 if out == page else 1
    PAGE.write_text(out, encoding="utf-8")
    print("wrote %s — 총 %d종" % (PAGE.name, total))
    print("대분류: " + summary)
    if empty:
        print("0개라 버튼 미표시(상품 추가 시 자동 표시): " + ", ".join(empty))
    return 0


if __name__ == "__main__":
    sys.exit(main())
