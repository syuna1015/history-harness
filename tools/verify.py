#!/usr/bin/env python3
"""verify.py — 역사 연구 하네스 검사기 (공개판)

원고가 규칙(RULES.md)을 어겼는지 기계로 검사한다. 어긴 것이 있으면 FAIL을 내고
종료 코드 1로 끝난다. 하네스는 FAIL이 있으면 다음 단계로 넘어가지 않는다.

사용
    python tools/verify.py                # _workspace/ 아래 논문 폴더 전부
    python tools/verify.py _workspace/논문A  # 지정한 폴더만
    python tools/verify.py --registry 등록부.csv _workspace/논문A  # 등록부 실재 대조에 쓸 CSV 지정

FAIL (진행을 막는다)
    - 초고가 화이트리스트 밖 P-키를 인용
    - 초고가 原文이 비어 있는 카드를 인용
    - 화이트리스트가 가리키는 카드 파일이 없음
    - 원고가 카드 키를 붙여 인용한 문장이 그 카드 본문에 글자 그대로 없음 (2026-11-09)
    - 카드가 적은 등록부 ID가 등록부에 없음 (2026-11-09)
    - 각주 표제가 서지 화이트리스트(02_biblio_whitelist.md)에 없음
    - 좌표 표의 source 칸이 비어 있음
    - 관찰(observations.csv)의 p_key 카드가 없음 / quote_ref가 카드 본문에 없음
      / place_id·obs_id·cat_id가 미등록 / 배제(rejected)된 장소를 인용
    - 파일 손상(NUL·제어문자)

GC (경고. 진행은 막지 않지만 투고 전에 없앨 계획을 처리 이력에 적는다)
    - 화이트리스트에 없는 카드(orphan), 原文 미완 카드, 면수·전거 미해결 표시
    - [GAP:좌표] 미해결, 약한 출처·저확신 좌표, 매니페스트 없는 도표
    - 좌표 없는 장소, 관찰에 연결되지 않은 장소, 쓰이지 않은 범주
    - 파생 산출물이 있는데 처리 이력(_provenance.md)이 없음

검사는 형태를 본다. 카드 안의 原文이 정말 그 판본의 그 면에 있는지는 사람이 대조한다.
"""
import csv
import glob
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── 표시 규약 ────────────────────────────────────────────────────────────────
PKEY = re.compile(r"P-\d{3}")                                   # 카드 키
WON = re.compile(r"\[[^\]]*?(?:원문|原文)\s*삽입|\[GAP:\s*(?:원문|原文)[^\]]*\]")  # 原文 빈칸
CHK = re.compile(r"\[[^\]]*?확인\]|\[[^\]]*?보강 필요\]|\[GAP:\s*(?:면수|전거)[^\]]*\]")  # 면수·전거 미해결
TITLE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)|『([^』\n]+)』")   # *이탤릭 표제* 또는 『서명』
GAPC = re.compile(r"\[GAP:\s*좌표\]")
WEAK = re.compile(r"통설|관례|추정|미상|불명|\?")

fails = []


# ── 읽기 ─────────────────────────────────────────────────────────────────────
def read(path):
    """BOM이 있어도 같은 결과가 나오게 utf-8-sig로 읽는다. 없으면 빈 문자열."""
    try:
        with open(path, encoding="utf-8-sig", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def csv_rows(path):
    """CSV를 dict 행 목록으로. 파일이 없으면 None."""
    try:
        with open(path, encoding="utf-8-sig", errors="ignore", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return None


# 화이트리스트 파일 이름
SOURCES_WL = ("01_sources_whitelist.md",)
BIBLIO_WL = ("02_biblio_whitelist.md",)


def first_file(d, names):
    for n in names:
        p = os.path.join(d, n)
        if os.path.exists(p):
            return p
    return os.path.join(d, names[0])


def drafts_of(d):
    """P-키·서지 검사 대상 초고: 논문 폴더 바로 아래의 .md 가운데
    화이트리스트·처리 이력(_로 시작)·매니페스트·README를 뺀 것."""
    out = []
    for f in sorted(glob.glob(os.path.join(d, "*.md"))):
        b = os.path.basename(f).lower()
        if "whitelist" in b or b.startswith("_") or b.endswith(".manifest.md") or b == "readme.md":
            continue
        out.append(f)
    return out


# ── 검사 1: 카드와 화이트리스트 ──────────────────────────────────────────────
def scan_cards(d):
    name = os.path.basename(d)
    wl = set(PKEY.findall(read(first_file(d, SOURCES_WL))))
    cards = {}
    for f in sorted(glob.glob(os.path.join(d, "passages", "P-*.md"))):
        m = PKEY.search(os.path.basename(f))
        if not m:
            continue
        t = read(f)
        cards[m.group(0)] = {"won": len(WON.findall(t)), "chk": len(CHK.findall(t))}
    if not wl and not cards:
        return
    orphan = sorted(set(cards) - wl)
    missing = sorted(wl - set(cards))
    won_cards = sorted(k for k, c in cards.items() if c["won"])
    chk_cards = [k for k, c in cards.items() if c["chk"]]
    nchk = sum(c["chk"] for c in cards.values())
    print(f"\n## {name}: 화이트리스트 P-키 {len(wl)} · 카드 {len(cards)}")
    print(f"   [GC] 화이트리스트에 없는 카드: {orphan or '없음'}")
    print(f"   [GC] 原文 미완(인용 불가): {won_cards or '없음'}")
    print(f"   [GC] 면수·전거 미해결: {len(chk_cards)}장 / {nchk}건")
    if missing:
        fails.append(f"{name}: 화이트리스트가 가리키나 카드 파일 없음 {missing}")
    for draft in drafts_of(d):
        cited = set(PKEY.findall(read(draft)))
        outside = sorted(cited - wl)
        empty = sorted(k for k in cited if cards.get(k, {}).get("won"))
        print(f"   [초고] {os.path.basename(draft)}: 인용 {len(cited)}키")
        if outside:
            fails.append(f"{name}/{os.path.basename(draft)}: 화이트리스트 밖 인용 {outside}")
        if empty:
            fails.append(f"{name}/{os.path.basename(draft)}: 原文 미완 카드 인용 {empty}")



# ── 검사 1-b: 원고 인용문 ↔ 카드 원문 문자 대조 · 카드 ↔ 등록부 실재 (2026-11-09) ──
QUOTE_INLINE = re.compile(r'["“「『]([^"”」』\n]{4,})["”」』]\s*[\(\[](P-\d{3})[\)\]]')
QUOTE_BLOCK = re.compile(r'^>\s*(.+?)\s*[\(\[](P-\d{3})[\)\]]\s*$', re.M)
REG_ID = re.compile(r'등록부\s*ID\**\s*[:：]\s*\**\s*(ID_[0-9a-f]{8})')


def _squash(s):
    """비교 전에 공백만 없앤다. 글자·구두점·이체자는 그대로 둔다."""
    return re.sub(r"\s+", "", s or "")


def _registry_ids(path):
    rows = csv_rows(path) if path else None
    return {(r.get("ID") or "").strip() for r in rows} if rows else None


def quote_scan(d, registry_path=None):
    """원고가 카드 키를 붙여 인용한 문장이 그 카드 본문에 글자 그대로 있는지,
    카드가 적은 등록부 ID가 등록부에 실재하는지 본다. 키를 붙이지 않은 인용은 대조하지 않는다.
    '…'나 '(중략)'으로 끊은 인용은 토막마다(6자 이상) 대조한다."""
    name = os.path.basename(d)
    cards = {}
    for f in sorted(glob.glob(os.path.join(d, "passages", "P-*.md"))):
        m = PKEY.search(os.path.basename(f))
        if m:
            t = read(f)
            rid = REG_ID.search(t)
            cards[m.group(0)] = {"text": _squash(t), "rid": rid.group(1) if rid else None}
    drafts = drafts_of(d)
    if not cards and not drafts:
        return
    reg = _registry_ids(registry_path)
    n_q = n_ok = 0
    for draft in drafts:
        t = read(draft)
        hits = [(m.group(1), m.group(2), m.start()) for m in QUOTE_INLINE.finditer(t)]
        hits += [(m.group(1), m.group(2), m.start()) for m in QUOTE_BLOCK.finditer(t)]
        for q, key, pos in hits:
            n_q += 1
            ln = t.count("\n", 0, pos) + 1
            c = cards.get(key)
            if c is None:
                fails.append(f"{name}/{os.path.basename(draft)} {ln}행: 인용문에 붙인 카드 {key}가 없음")
                continue
            segs = [s for s in re.split(r"…|\.{3}|\(중략\)|（中略）|\[중략\]", q) if len(_squash(s)) >= 6] or [q]
            bad = [s for s in segs if _squash(s) not in c["text"]]
            if bad:
                fails.append(f"{name}/{os.path.basename(draft)} {ln}행: 인용문이 카드 {key} 본문과 다름 ← {bad[0][:40]}")
            else:
                n_ok += 1
    no_id = sorted(k for k, c in cards.items() if not c["rid"])
    bad_id = sorted(k for k, c in cards.items() if c["rid"] and reg is not None and c["rid"] not in reg)
    print(f"\n## {name} [인용 대조]: 키 붙인 인용 {n_q}건 · 카드 본문과 일치 {n_ok}건")
    print(f"   [GC] 등록부 ID 없는 카드: {len(no_id)}장" + (f" {no_id[:5]}" if no_id else ""))
    if reg is None:
        print("   [GC] 등록부를 찾지 못해 실재 대조는 하지 않음")
    for k in bad_id:
        fails.append(f"{name}: 카드 {k}의 등록부 ID({cards[k]['rid']})가 등록부에 없음")


# ── 검사 2: 서지 화이트리스트 ────────────────────────────────────────────────
def _norm(s):
    """표제 대조용 정규화: 공백·구두점 제거, 소문자."""
    return re.sub(r"[\s·・:：,，.。'\"“”‘’()（）\[\]〈〉《》『』<>\-_/?!;；]", "", (s or "").lower())


def scan_biblio(d):
    name = os.path.basename(d)
    reg = read(first_file(d, BIBLIO_WL))
    if not reg:
        return
    registered = set()
    t3 = 0
    for ln in reg.splitlines():
        s = ln.lstrip()
        if s[:3] in ("[T1", "[T2", "[T3"):
            if s.startswith("[T3"):
                t3 += 1
            for m in TITLE.finditer(ln):
                registered.add((m.group(1) or m.group(2)).strip())
    reg_norm = {_norm(r) for r in registered if _norm(r)}

    cited = {}
    for draft in drafts_of(d):
        for ln in read(draft).splitlines():
            if not re.match(r"\[\^[^\]]+\]:", ln):      # 각주 정의 줄만 본다
                continue
            for m in TITLE.finditer(ln):
                tok = (m.group(1) or m.group(2)).strip()
                cjk = m.group(2) is not None
                if cjk or (re.match(r"[A-Z]", tok) and " " in tok):
                    cited.setdefault(tok, os.path.basename(draft))

    def registered_ok(t):
        """정규화 완전 일치, 또는 짧은 쪽이 6자 이상일 때의 포함 일치만 인정한다.
        한 글자 등록으로 긴 표제를 통과시키는 우회를 막는다."""
        nt = _norm(t)
        if not nt or nt in reg_norm:
            return True
        return any(min(len(nt), len(nr)) >= 6 and (nt in nr or nr in nt) for nr in reg_norm)

    unreg = sorted(t for t in cited if not registered_ok(t))
    print(f"\n## {name} [서지]: 등록 {len(registered)} · 각주 인용 표제 {len(cited)} · T3 미확인 {t3}")
    if unreg:
        fails.append(f"{name}: 서지 화이트리스트 밖 표제 인용 {unreg}")


# ── 검사 3: 지리 ─────────────────────────────────────────────────────────────
def _num(x, nd=2):
    try:
        return round(float(x), nd)
    except (TypeError, ValueError):
        return None


def scan_geo(d):
    name = os.path.basename(d)
    nodes = {}          # (lon, lat) -> 출처 있음 여부
    noschema, weak = [], []
    gapcoord = 0
    for f in sorted(glob.glob(os.path.join(d, "*.csv"))):
        rel = os.path.basename(f)
        rows = csv_rows(f)
        if not rows:
            continue
        cols = {c.lower(): c for c in rows[0].keys() if c}
        if "lon" not in cols or "lat" not in cols:
            continue
        has_src = "source" in cols
        nm, cc = cols.get("name"), cols.get("certainty")
        for i, r in enumerate(rows, 1):
            lon, lat = _num(r.get(cols["lon"])), _num(r.get(cols["lat"]))
            if lon is None or lat is None:
                continue
            src = (r.get(cols["source"]) if has_src else "") or ""
            label = (r.get(nm) if nm else "") or "?"
            if has_src and not src.strip():
                fails.append(f"{name}/{rel} 행{i}({label}): 좌표 출처(source) 공란")
            nodes[(lon, lat)] = nodes.get((lon, lat), False) or bool(src.strip())
            cert = (r.get(cc) if cc else "") or ""
            if WEAK.search(src) or cert.strip().lower() == "low":
                weak.append(f"{rel}:{label}")
            if any(GAPC.search(str(v or "")) for v in r.values()):
                gapcoord += 1
        if not has_src:
            noschema.append(f"{rel}(source 열 없음)")

    def features(path):
        try:
            with open(path, encoding="utf-8-sig", errors="ignore") as f:
                return json.load(f).get("features") or []
        except (OSError, ValueError):
            return []

    for f in sorted(glob.glob(os.path.join(d, "*.geojson"))):
        rel = os.path.basename(f)
        for feat in features(f):
            geom = feat.get("geometry") or {}
            props = feat.get("properties") or {}
            if geom.get("type") != "Point":
                continue
            c = geom.get("coordinates") or []
            if len(c) < 2:
                continue
            lon, lat = _num(c[0]), _num(c[1])
            if lon is None or lat is None:
                continue
            src = str(props.get("source", "") or "")
            if "source" not in props:
                noschema.append(f"{rel}:{props.get('name', '?')}(source 속성 없음)")
            nodes[(lon, lat)] = nodes.get((lon, lat), False) or bool(src.strip())
            if WEAK.search(src):
                weak.append(f"{rel}:{props.get('name', '?')}")

    unmatched = total_v = 0
    for f in sorted(glob.glob(os.path.join(d, "*.geojson"))):
        if "smooth" in os.path.basename(f).lower():    # 보간 노선은 제외
            continue
        for feat in features(f):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "LineString":
                continue
            for pt in geom.get("coordinates") or []:
                if len(pt) < 2:
                    continue
                total_v += 1
                if (_num(pt[0]), _num(pt[1])) not in nodes:
                    unmatched += 1

    stems, nomani = set(), []
    for f in sorted(glob.glob(os.path.join(d, "fig*"))):
        b = os.path.basename(f)
        m = re.match(r"(fig\d+)", b)
        if not m or b.endswith(".manifest.md"):
            continue
        st = m.group(1)
        if st in stems:
            continue
        stems.add(st)
        if not os.path.exists(os.path.join(d, st + ".manifest.md")):
            nomani.append(st)

    if not (nodes or stems):
        return
    print(f"\n## {name} [지리]: 등록 좌표 {len(nodes)} · 도표 {len(stems)}")
    print(f"   [GC] source 열·속성 없음: {noschema or '없음'}")
    print(f"   [GC] 약한 출처·저확신: {weak or '없음'}")
    print(f"   [GC] [GAP:좌표] 미해결: {gapcoord}건")
    print(f"   [GC] 노선 정점 중 등록 노드 밖: {unmatched}/{total_v}")
    print(f"   [GC] 매니페스트 없는 도표: {nomani or '없음'}")
    if stems and not os.path.exists(os.path.join(d, "_provenance.md")):
        print("   [GC] 처리 이력 없음: _provenance.md 부재")


# ── 검사 4: 관계형(관찰-장소-범주) ──────────────────────────────────────────
def scan_relational(d):
    name = os.path.basename(d)
    obs = csv_rows(os.path.join(d, "observations.csv"))
    if obs is None:
        return
    places = csv_rows(os.path.join(d, "places.csv")) or []
    occ = csv_rows(os.path.join(d, "obs_categories.csv")) or []
    cats = csv_rows(os.path.join(d, "categories.csv")) or []

    def col(r, k):
        return (r.get(k) or "").strip()

    place_ids = {col(r, "place_id") for r in places}
    rejected = {col(r, "place_id") for r in places if col(r, "status").lower() == "rejected"}
    status_count = {}
    for r in places:
        st = col(r, "status").lower() or "(미표시)"
        status_count[st] = status_count.get(st, 0) + 1
    cat_ids = {col(r, "cat_id") for r in cats}
    obs_ids = {col(r, "obs_id") for r in obs}

    card_txt = {}
    for f in glob.glob(os.path.join(d, "passages", "P-*.md")):
        m = PKEY.search(os.path.basename(f))
        if m:
            card_txt[m.group(0)] = re.sub(r"\s+", " ", read(f))

    def hard(s):
        return re.sub(r"[^0-9A-Za-z㐀-鿿가-힣]", "", s.lower())

    qmiss = 0
    for r in obs:
        oid, pid, pk = r.get("obs_id", "?"), col(r, "place_id"), col(r, "p_key")
        if not pk or pk not in card_txt:
            fails.append(f"{name}/observations {oid}: p_key '{pk}' 카드 없음")
            continue
        if pid and pid not in place_ids:
            fails.append(f"{name}/observations {oid}: place_id '{pid}' 미등록")
        if pid and pid in rejected:
            fails.append(f"{name}/observations {oid}: 배제(rejected)된 장소 '{pid}' 인용")
        q = re.sub(r"\s+", " ", col(r, "quote_ref"))
        if q and q not in card_txt[pk] and hard(q) not in hard(card_txt[pk]):
            qmiss += 1
            fails.append(f"{name}/observations {oid}: quote_ref가 {pk} 카드 본문에 없음")
    for r in occ:
        if col(r, "obs_id") not in obs_ids:
            fails.append(f"{name}/obs_categories: obs_id '{r.get('obs_id')}' 미등록")
        if col(r, "cat_id") not in cat_ids:
            fails.append(f"{name}/obs_categories: cat_id '{r.get('cat_id')}' 미등록")

    gap_pl = sum(1 for r in places if not col(r, "lon"))
    linked = {col(r, "place_id") for r in obs}
    unused = sorted(cat_ids - {col(r, "cat_id") for r in occ})
    print(f"\n## {name} [관계형]: 관찰 {len(obs)} · 장소 {len(places)} · 범주 {len(cats)} · 링크 {len(occ)} · quote 대조 {len(obs) - qmiss}/{len(obs)}")
    print(f"   [GC] 좌표 없는 장소: {gap_pl} · 관찰에 연결되지 않은 장소: {len(place_ids - linked)}")
    print(f"   [GC] 쓰이지 않은 범주: {unused or '없음'}")
    print("   [GC] 장소 상태: " + " · ".join(f"{k} {v}" for k, v in sorted(status_count.items())))
    if not os.path.exists(os.path.join(d, "_provenance.md")):
        print("   [GC] 처리 이력 없음: _provenance.md 부재")


# ── 검사 5: 파일 손상 ────────────────────────────────────────────────────────
def bytecheck(path, rel):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as exc:
        fails.append(f"{rel}: 파일 읽기 실패 — {exc}")
        return
    if b"\x00" in data:
        fails.append(f"{rel}: NUL 바이트 {data.count(b'\\x00')}개 — 파일 손상")
    ctrl = sum(1 for b in data if b < 9 or b in (11, 12) or 14 <= b <= 31)
    if ctrl:
        fails.append(f"{rel}: 제어문자 {ctrl}개 — 파일 손상 의심")
    if rel.endswith(".md"):
        if read(path).count("```") % 2:
            fails.append(f"{rel}: 코드펜스 홀수 — 잘림 의심")


# ── 실행 ─────────────────────────────────────────────────────────────────────
def find_papers(args):
    if args:
        return [os.path.abspath(a) for a in args]
    ws = os.path.join(ROOT, "_workspace")
    out = []
    for p in sorted(glob.glob(os.path.join(ws, "*"))):
        if not os.path.isdir(p) or os.path.basename(p).startswith("_"):
            continue
        if any(os.path.exists(os.path.join(p, n)) for n in SOURCES_WL) or os.path.isdir(os.path.join(p, "passages")):
            out.append(p)
    return out


def default_registry(d):
    """논문 폴더의 registry.csv가 있으면 그것, 없으면 templates/registry_sample.csv."""
    for p in (os.path.join(d, "registry.csv"), os.path.join(ROOT, "templates", "registry_sample.csv")):
        if os.path.exists(p):
            return p
    return None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    registry = None
    if "--registry" in argv:
        i = argv.index("--registry"); registry = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    papers = find_papers(argv)
    fails.clear()
    print("=== 하네스 검사 (verify.py) ===")
    if not papers:
        print("검사할 논문 폴더가 없다. _workspace/ 아래에 01_sources_whitelist.md 또는 passages/가 있는 폴더를 두거나 경로를 지정한다.")
        return 0
    for d in papers:
        if not os.path.isdir(d):
            fails.append(f"{d}: 폴더 없음")
            continue
        scan_cards(d)
        quote_scan(d, registry or default_registry(d))
        scan_biblio(d)
        scan_geo(d)
        scan_relational(d)
        for f in sorted(glob.glob(os.path.join(d, "**", "*.md"), recursive=True)):
            bytecheck(f, os.path.relpath(f, ROOT))
    print("\n=== 결과 ===")
    if fails:
        print("하드 FAIL:")
        for failure in fails:
            print("   -", failure)
        return 1
    print("하드 FAIL 없음. 경고(GC)는 투고 전에 없앨 계획을 처리 이력에 적는다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
