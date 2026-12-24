#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recommend/build.py — products.json(models.json) 하나만 고치면 카드·대분류/소분류/기종별 필터·개수·홈페이지 모달 추천 인덱스가 함께 갱신된다.

사용법:
    python3 recommend/build.py            # recommend/index.html 의 AUTO 구간 + recommend/acc-index.json 을 다시 채운다
    python3 recommend/build.py --check    # 현재 HTML·acc-index.json 이 데이터와 일치하는지 확인만 한다

상품 추가 방법:
    1) 이미지 파일을 recommend/img/itemN.jpg 로 넣는다
    2) recommend/products.json 의 "items" 배열에 {num, group, sub, ...} 를 이어서 추가한다
       - group: groups[].key (대분류)  ·  sub: 그 대분류의 subgroups[].key (소분류, 없으면 "")
       - 선택 필드: device_brand(samsung|apple|universal) · series · models(기종 id 배열, recommend/models.json)
                    · style(케이스·필름 세부 유형) · item_type(기본=group) · universal_fallback(true=공용 필수템)
    3) python3 recommend/build.py 실행 → 커밋/푸시
    ※ 개수가 0인 대분류·소분류·스타일 버튼은 만들어지지 않고, 상품이 들어오면 자동으로 나타난다.
"""
import json, pathlib, re, sys, html

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "products.json"
MODELS = ROOT / "models.json"
PAGE = ROOT / "index.html"
ACC_INDEX = ROOT / "acc-index.json"

TOTAL_START = "<!-- AUTO:TOTAL:START -->"
TOTAL_END = "<!-- AUTO:TOTAL:END -->"

MARKERS = {
    "pills": ("<!-- AUTO:PILLS:START -->", "<!-- AUTO:PILLS:END -->"),
    "subgroups": ("<!-- AUTO:SUBGROUPS:START -->", "<!-- AUTO:SUBGROUPS:END -->"),
    "stylerows": ("<!-- AUTO:STYLEROWS:START -->", "<!-- AUTO:STYLEROWS:END -->"),
    "modelfinder": ("<!-- AUTO:MODELFINDER:START -->", "<!-- AUTO:MODELFINDER:END -->"),
    "cards": ("<!-- AUTO:CARDS:START -->", "<!-- AUTO:CARDS:END -->"),
    "fallback": ("<!-- AUTO:FALLBACK:START -->", "<!-- AUTO:FALLBACK:END -->"),
    "modeldata": ("<!-- AUTO:MODELDATA:START -->", "<!-- AUTO:MODELDATA:END -->"),
    "chips": ("<!-- AUTO:CHIPS:START -->", "<!-- AUTO:CHIPS:END -->"),
    "count": ("<!-- AUTO:COUNT:START -->", "<!-- AUTO:COUNT:END -->"),
}

DEVICE_BRANDS = ("samsung", "apple", "universal")
ITEM_TYPES = ("case", "film", "charge", "stand", "audio", "living", "car", "appliance")

# 케이스·필름 세부 유형(style) — 표시 라벨 → URL/필터용 key. 이 순서대로 칩이 만들어진다.
CASE_STYLES = [
    ("다이어리", "diary"),
    ("맥세이프", "magsafe"),
    ("투명/맥세이프", "clear-magsafe"),
    ("슬림/하드", "slim-hard"),
    ("카드/지갑형", "card-wallet"),
    ("범퍼/충격방지", "bumper"),
    ("키즈/스트랩", "kids-strap"),
    ("일반", "normal"),
]
FILM_STYLES = [
    ("강화유리", "glass"),
    ("AR 저반사", "ar"),
    ("사생활 보호", "privacy"),
    ("지문방지", "anti-fingerprint"),
    ("방탄", "armor"),
    ("카메라", "camera"),
    ("기타", "etc"),
]
STYLE_KEY = dict(CASE_STYLES + FILM_STYLES)


def esc(s):
    return html.escape(str(s), quote=True)


def load_models():
    md = json.loads(MODELS.read_text(encoding="utf-8"))
    models = md["models"]
    ids = [m["id"] for m in models]
    assert len(ids) == len(set(ids)), "models.json 중복 id: %s" % ids
    for m in models:
        assert m["brand"] in ("samsung", "apple"), "models.json 알 수 없는 brand: %s" % m
    return md


def item_keywords(it, gmap, model_map):
    """카드 검색 키워드 — 기존 방식 그대로 + 기종 이름·모델코드·별칭을 붙인다."""
    g = gmap[it["group"]]
    sub = it.get("sub", "") or ""
    label = next((s["label"] for s in g["subgroups"] if s["key"] == sub), g["label"]) if sub else g["label"]
    parts = [it.get("keywords", ""), g["label"], label, it["brand"], it["title"], it.get("desc", "")]
    for mid in it.get("models", []) or []:
        m = model_map.get(mid)
        if not m:
            continue
        parts.append(" ".join([m["name"], m["id"]] + list(m.get("aliases", [])) + list(m.get("codes", []))))
    return " ".join(x for x in parts if x)


def card_html(it, gmap, model_map, fallback=False):
    g = gmap[it["group"]]
    sub = it.get("sub", "") or ""
    label = next((s["label"] for s in g["subgroups"] if s["key"] == sub), g["label"]) if sub else g["label"]
    kw = item_keywords(it, gmap, model_map)
    note = ('\n            <p class="rec-note">%s</p>' % esc(it["note"])) if it.get("note") else ""
    review = ""
    if it.get("review"):
        review = ('\n              <a class="rec-btn-sub" href="%s" target="_blank" rel="noopener">후기 글</a>'
                  % esc(it["review"]))
    style_label = it.get("style", "") or ""
    style_key = STYLE_KEY.get(style_label, "")
    item_type = it.get("item_type") or it["group"]
    device = it.get("device_brand") or "universal"
    series = it.get("series", "") or ""
    models = " ".join(it.get("models", []) or [])
    extra = ' data-fallback="1"' if fallback else ""
    return """        <article class="rec-card{fb}" data-num="{num}" data-group="{group}" data-sub="{sub}" data-type="{itype}" data-device="{device}" data-series="{series}" data-models="{models}" data-style="{style}" data-keywords="{kw}">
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
        fb=(' rec-card--fallback' if fallback else ''), num=esc(it["num"]), group=esc(it["group"]), sub=esc(sub),
        itype=esc(item_type), device=esc(device), series=esc(series), models=esc(models), style=esc(style_key),
        kw=esc(kw), img=esc(it["image"]), alt=esc(it["alt"]), w=it.get("width", "900"), h=it.get("height", "675"),
        label=esc(label), brand=esc(it["brand"]), title=esc(it["title"]), desc=esc(it["desc"]), note=note,
        price=esc(it["price"]), price_sub=esc(it["priceSub"]), href=esc(it["href"]), review=review)


def build():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    md = load_models()
    groups = data["groups"]
    items = sorted(data["items"], key=lambda it: int(it["num"]))
    gmap = {g["key"]: g for g in groups}
    model_map = {m["id"]: m for m in md["models"]}

    nums = [it["num"] for it in items]
    assert len(nums) == len(set(nums)), "중복된 상품 번호: %s" % nums

    # 데이터 정합성 + 개수 집계
    gcount, scount, stcount = {}, {}, {}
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
        # ---- 선택 필드 검증 (하위 호환: 없어도 전혀 문제없다) ----
        db = it.get("device_brand")
        assert db in (None,) + DEVICE_BRANDS, "알 수 없는 device_brand: %r (%s번)" % (db, it["num"])
        for mid in it.get("models", []) or []:
            assert mid in model_map, "models.json 에 없는 기종 id: %r (%s번)" % (mid, it["num"])
        style = it.get("style", "") or ""
        if style:
            allowed = [l for l, _ in (CASE_STYLES if g == "case" else FILM_STYLES if g == "film" else [])]
            assert style in allowed, "알 수 없는 style: %r (%s번 / %s)" % (style, it["num"], g)
            stcount[(g, style)] = stcount.get((g, style), 0) + 1
        itype = it.get("item_type") or g
        assert itype in ITEM_TYPES, "알 수 없는 item_type: %r (%s번)" % (itype, it["num"])
        assert isinstance(it.get("universal_fallback", False), bool), "universal_fallback 은 boolean (%s번)" % it["num"]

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

    # ---- 케이스·필름 세부 유형(style) 줄 — 상품이 있는 유형만 ----
    srows = []
    for gkey, g_label, styles in (("case", "케이스", CASE_STYLES), ("film", "보호필름", FILM_STYLES)):
        present = [(label, key) for label, key in styles if stcount.get((gkey, label), 0) > 0]
        if not present:
            continue
        btns = ['<button type="button" class="rec-stylepill is-active" data-style="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>' % gcount[gkey]]
        for label, key in present:
            btns.append(
                '<button type="button" class="rec-stylepill" data-style="%s" data-style-label="%s" aria-pressed="false">%s <span class="cnt">%d</span></button>'
                % (esc(key), esc(label), esc(label), stcount[(gkey, label)]))
        srows.append(
            '        <div class="rec-subrow rec-stylerow" data-group="%s" hidden>\n'
            '          <span class="rec-sublabel rec-sublabel--style">%s 유형</span>\n'
            '          <div class="rec-subpills" role="group" aria-label="%s 세부 유형">\n'
            '%s\n'
            '          </div>\n'
            '        </div>' % (esc(gkey), esc(g_label), esc(g_label), "\n".join("            " + b for b in btns)))
    srows_html = "\n".join(srows)

    # ---- 기종별 찾기 (브랜드 → 시리즈 → 모델) ----
    current = [m for m in md["models"] if m.get("current")]
    mf = []
    mf.append('          <div class="rec-mf-row rec-mf-row--brand">')
    mf.append('            <span class="rec-mf-label">브랜드</span>')
    mf.append('            <div class="rec-mf-pills" role="group" aria-label="브랜드 선택">')
    mf.append('              <button type="button" class="rec-mf-pill is-active" data-brand="all" aria-pressed="true">전체</button>')
    brand_meta = {}
    for b in md["brands"]:
        brand_meta[b["key"]] = b
        mf.append('              <button type="button" class="rec-mf-pill" data-brand="%s" aria-pressed="false">%s %s</button>'
                  % (esc(b["key"]), esc(b["emoji"]), esc(b["label"])))
    mf.append('            </div>')
    mf.append('          </div>')
    mf.append('')
    mf.append('          <div class="rec-mf-row rec-mf-row--series" hidden>')
    mf.append('            <span class="rec-mf-label">시리즈</span>')
    mf.append('            <div class="rec-mf-pills" role="group" aria-label="시리즈 선택">')
    for b in md["brands"]:
        bkey = b["key"]
        bseries = [s for s in b["series"] if any(m["brand"] == bkey and m["series"] == s["key"] for m in current)]
        if not bseries:
            continue
        mf.append('              <button type="button" class="rec-mf-pill is-active" data-series-brand="%s" data-series="all" aria-pressed="true">전체</button>' % esc(bkey))
        for s in bseries:
            mf.append('              <button type="button" class="rec-mf-pill" data-series-brand="%s" data-series="%s" aria-pressed="false">%s</button>'
                      % (esc(bkey), esc(s["key"]), esc(s["label"])))
    mf.append('            </div>')
    mf.append('          </div>')
    mf.append('')
    mf.append('          <div class="rec-mf-row rec-mf-row--models" hidden>')
    mf.append('            <span class="rec-mf-label">기종</span>')
    mf.append('            <div class="rec-mf-pills rec-mf-pills--models" id="recModelPills" role="group" aria-label="기종 선택">')
    for b in md["brands"]:
        bkey = b["key"]
        bseries = [s for s in b["series"] if any(m["brand"] == bkey and m["series"] == s["key"] for m in current)]
        for s in bseries:
            skey = s["key"]
            mf.append('              <button type="button" class="rec-mf-pill rec-mf-pill--all is-active" data-brand="%s" data-series="%s" data-model="all" aria-pressed="true">%s 전체</button>'
                      % (esc(bkey), esc(skey), esc(s["label"])))
            for m in current:
                if m["brand"] != bkey or m["series"] != skey:
                    continue
                tip = " / ".join(m.get("codes", []) or [m.get("id", "")])
                mf.append('              <button type="button" class="rec-mf-pill" data-brand="%s" data-series="%s" data-model="%s" aria-pressed="false" title="%s">%s</button>'
                          % (esc(bkey), esc(skey), esc(m["id"]), esc(tip), esc(m["name"])))
    mf.append('            </div>')
    mf.append('          </div>')
    modelfinder_html = "\n".join(mf)

    # ---- 히어로 대분류 칩 ----
    chips_html = "\n".join(
        '          <span class="rec-chip">%s %s %d</span>' % (g["emoji"], esc(g["label"]), gcount[g["key"]])
        for g in visible_groups)

    # ---- 상품 카드 ----
    cards_html = "\n".join(card_html(it, gmap, model_map) for it in items)

    # ---- 공용 필수 추천템(universal_fallback) — 기종 전용 상품이 없을 때 / 함께 보여 줄 카드 ----
    fb_items = [it for it in items if it.get("universal_fallback")]
    fallback_html = "\n".join(card_html(it, gmap, model_map, fallback=True) for it in fb_items)

    # ---- 기종 카탈로그 데이터 (recommend/index.html 안에 JS 상수로 주입) ----
    cat_json = json.dumps({
        "brands": md["brands"],
        "models": [
            {"id": m["id"], "brand": m["brand"], "series": m.get("series", ""), "name": m["name"],
             "codes": m.get("codes", []) or [], "aliases": m.get("aliases", []) or [],
             "current": bool(m.get("current"))}
            for m in md["models"]
        ],
    }, ensure_ascii=False)
    modeldata_html = "window.REC_CATALOG = %s;" % cat_json

    count_text = "전체 %d종 · %d가지 분류" % (total, len(visible_groups))

    blocks = {"pills": pills_html, "subgroups": rows_html, "stylerows": srows_html,
              "modelfinder": modelfinder_html, "cards": cards_html, "fallback": fallback_html,
              "modeldata": modeldata_html, "chips": chips_html, "count": count_text}
    page = PAGE.read_text(encoding="utf-8")
    out = page
    for key, (start, end) in MARKERS.items():
        i, j = out.index(start), out.index(end)
        assert i < j, key
        out = out[:i + len(start)] + "\n" + blocks[key] + "\n" + out[j:]

    # 총 개수는 문장 안에 들어가므로 줄바꿈 없이 여러 곳을 한꺼번에 치환한다
    total_re = re.compile(re.escape(TOTAL_START) + r".*?" + re.escape(TOTAL_END), re.S)
    out = total_re.sub(TOTAL_START + str(total) + TOTAL_END, out)

    # ---- 홈페이지·VIP 모달 추천용 경량 인덱스 (단일 소스: products.json + models.json) ----
    def badge_of(it):
        if it.get("style"):
            return it["style"]
        g = gmap[it["group"]]
        sub = it.get("sub", "") or ""
        if sub:
            return next((s["label"] for s in g["subgroups"] if s["key"] == sub), g["label"])
        return g["label"]

    def acc_item(it):
        return {
            "num": it["num"], "title": it["title"], "price": it["price"], "image": it["image"],
            "href": it["href"], "badge": badge_of(it), "item_type": it.get("item_type") or it["group"],
            "device_brand": it.get("device_brand") or "universal", "series": it.get("series", "") or "",
            "models": it.get("models", []) or [], "style": it.get("style", "") or "",
        }

    acc = {
        "version": 1,
        "disclosure": "쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
        "models": [
            {"id": m["id"], "brand": m["brand"], "series": m.get("series", ""), "name": m["name"],
             "codes": m.get("codes", []) or [], "aliases": m.get("aliases", []) or []}
            for m in current
        ],
        "fallback": [acc_item(it) for it in fb_items],
        "items": [acc_item(it) for it in items],
    }
    acc_text = json.dumps(acc, ensure_ascii=False, separators=(",", ":"))

    summary = " | ".join(
        "%s %d" % (g["label"], gcount[g["key"]]) +
        ("(" + ", ".join("%s %d" % (s["label"], scount[(g["key"], s["key"])])
                         for s in g["subgroups"] if scount.get((g["key"], s["key"]), 0) > 0) + ")"
         if any(scount.get((g["key"], s["key"]), 0) for s in g["subgroups"]) else "")
        for g in visible_groups)
    empty = [g["label"] for g in groups if gcount.get(g["key"], 0) == 0]
    return out, page, acc_text, total, summary, empty


def main():
    out, page, acc_text, total, summary, empty = build()
    if "--check" in sys.argv:
        ok = (out == page)
        print("HTML", "OK" if ok else "MISMATCH — build.py 를 실행하세요")
        acc_now = ACC_INDEX.read_text(encoding="utf-8") if ACC_INDEX.exists() else ""
        acc_ok = (acc_now.strip() == acc_text.strip())
        print("ACC-INDEX", "OK" if acc_ok else "MISMATCH — build.py 를 실행하세요")
        print("총 %d종 | %s" % (total, summary))
        return 0 if (ok and acc_ok) else 1
    PAGE.write_text(out, encoding="utf-8")
    ACC_INDEX.write_text(acc_text + "\n", encoding="utf-8")
    print("wrote %s — 총 %d종" % (PAGE.name, total))
    print("wrote %s" % ACC_INDEX.name)
    print("대분류: " + summary)
    if empty:
        print("0개라 버튼 미표시(상품 추가 시 자동 표시): " + ", ".join(empty))
    return 0


if __name__ == "__main__":
    sys.exit(main())
