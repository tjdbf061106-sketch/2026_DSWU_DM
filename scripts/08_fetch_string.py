"""STRING 에서 단백질 연관 네트워크를 받는다.

왜 필요한가
  이 분석의 핵심 발견은 "호흡 유해 결과를 공유하는 63쌍 중 48쌍이 표적
  단백질을 하나도 공유하지 않는다" 이다. 여기서 당연히 따라오는 질문이
  있다 - 공유하지 않는다는 것과 무관하다는 것은 다르다. 벤조디아제핀의
  GABA-A 소단위와 오피오이드의 OPRM1 이 서로 기능적으로 이어져 있다면,
  공유 표적이 없어도 한 경로로 모인다고 말할 수 있다.
  STRING 은 바로 그 질문에 답하는 DB 다.

교안(W9-2)이 정한 조건을 그대로 쓴다
  - 종을 고정한다. Homo sapiens (NCBI taxon 9606). auto-detect 로 두면
    STRING 이 다른 종을 고를 수 있다.
  - Full STRING network, 최소 점수 0.700 (high confidence).
  - 1st shell 추가 노드 없음. 질의한 단백질만 남긴다.
  - 채널 점수를 전부 저장한다. 합산 점수만 남기면 무엇이 그 간선을
    받치는지 알 수 없다. text mining 만으로 0.9 가 되는 간선과
    실험으로 0.9 가 되는 간선은 같은 근거가 아니다.
  - physical subnetwork 를 따로 받는다. 교안: "Functional edge 를
    'A binds B' 로 쓰지 말 것". 같은 쌍이 full 0.979 / physical 0.597
    일 수 있다.

쓰지 말아야 할 말 (교안 p12 의 DO NOT CLAIM)
  - 점수 0.979 를 "97.9% 확률로 결합한다" 로 읽지 않는다.
  - 기능적 간선을 "결합한다" 로 쓰지 않는다.
  - 간선이 없는 것을 "관계가 없다" 로 쓰지 않는다. 0.700 에서 없다는 뜻이다.

출력
  data/raw/string_network_<날짜>.csv    full network 간선 + 채널 점수
  data/raw/string_physical_<날짜>.csv   physical subnetwork 간선
  data/raw/string_lookup_<날짜>.csv     이름 -> STRING ID 해석 결과

실행
  python scripts/08_fetch_string.py
"""
from __future__ import annotations

import csv
import hashlib
import sys
import time
import urllib.parse
import urllib.request
import datetime
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RES = ROOT / "experiment" / "results"
MANIFEST = ROOT / "data" / "sources_manifest.csv"
# 수집 날짜는 configs/data_snapshot.json 이 정한다.
# --new-snapshot 을 주면 오늘 날짜로 새 스냅샷을 열고 설정을 갱신한다.
# 그 플래그가 없으면 기존 스냅샷을 채운다. 3단계를 어제 돌리고 4단계를
# 오늘 돌려도 같은 스냅샷을 읽고 쓴다는 뜻이다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import resolve_stamp, raw_path, read_required  # noqa: E402

STAMP = resolve_stamp()
# 접근일은 스냅샷에서 파생한다. 파일 이름이 20261215 인데 매니페스트의
# accessed 가 오늘로 적히면 두 기록이 어긋난다.
TODAY = datetime.date(int(STAMP[:4]), int(STAMP[4:6]), int(STAMP[6:]))

BASE = "https://string-db.org/api"
SPECIES = 9606              # Homo sapiens. 교안: 종을 고정한다.
REQUIRED_SCORE = 700        # 0.700 high confidence
CALLER = "dswu_dm_course_project"   # STRING 이 요구하는 식별자. 개인정보 아님.

CHANNELS = ["nscore", "fscore", "pscore", "ascore", "escore", "dscore", "tscore"]
CHANNEL_NAME = {
    "nscore": "neighborhood", "fscore": "gene_fusion", "pscore": "co_occurrence",
    "ascore": "co_expression", "escore": "experiments",
    "dscore": "curated_databases", "tscore": "text_mining",
}


def get(path: str, params: dict) -> str:
    params = dict(params, caller_identity=CALLER)
    url = f"{BASE}/{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def tsv(text: str) -> list[dict]:
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        return []
    head = lines[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in lines[1:]]


def seeds() -> tuple[list[str], dict[str, str]]:
    """질의할 유전자. 호흡 결과로 수렴하는 물질들이 닿는 사람 특이 단백질."""
    with open(RES / "s12_endpoint_first_genes.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    cls = {r["gene_symbol"]: r["drug_classes"] for r in rows}
    return [r["gene_symbol"] for r in rows], cls


def write(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    genes, cls = seeds()
    print(f"질의 유전자 {len(genes)}개 (호흡 결과로 수렴하는 물질의 사람 특이 표적)")
    print("  " + ", ".join(genes))

    ids = "%0d".join(genes)

    # 1) 이름 해석. 교안: "Before CONTINUE, read every proposed match"
    print("\n[1/3] 이름 해석")
    lookup = tsv(get("tsv/get_string_ids",
                     {"identifiers": ids, "species": SPECIES, "limit": 1,
                      "echo_query": 1}))
    look_rows = [{
        "query": r.get("queryItem", ""), "string_id": r.get("stringId", ""),
        "preferred_name": r.get("preferredName", ""),
        "taxon": r.get("ncbiTaxonId", ""),
        "annotation": (r.get("annotation", "") or "")[:160],
        "exact_match": "yes" if r.get("preferredName", "").upper()
                       == (r.get("queryItem", "") or "").upper() else "no",
    } for r in lookup]
    resolved = [r for r in look_rows if r["exact_match"] == "yes"]
    print(f"      해석 {len(look_rows)}개 · 정확히 일치 {len(resolved)}개")
    for r in look_rows:
        if r["exact_match"] != "yes":
            print(f"      ! {r['query']} -> {r['preferred_name']} (정확 일치 아님)")

    time.sleep(1)

    # 2) full network
    print("[2/3] full network  (required_score=0.700, 추가 노드 없음)")
    full = tsv(get("tsv/network",
                   {"identifiers": ids, "species": SPECIES,
                    "required_score": REQUIRED_SCORE,
                    "network_type": "functional", "add_nodes": 0}))
    time.sleep(1)

    # 3) physical subnetwork
    print("[3/3] physical subnetwork")
    phys = tsv(get("tsv/network",
                   {"identifiers": ids, "species": SPECIES,
                    "required_score": REQUIRED_SCORE,
                    "network_type": "physical", "add_nodes": 0}))

    def edge_rows(rs: list[dict], kind: str) -> list[dict]:
        out = []
        for r in rs:
            a, b = r.get("preferredName_A", ""), r.get("preferredName_B", "")
            ca, cb = cls.get(a, ""), cls.get(b, "")
            row = {
                "protein_a": a, "protein_b": b,
                "string_id_a": r.get("stringId_A", ""),
                "string_id_b": r.get("stringId_B", ""),
                "network_type": kind,
                "combined_score": r.get("score", ""),
                "drug_class_a": ca, "drug_class_b": cb,
                "crosses_drug_class": "yes" if ca and cb and ca != cb else "no",
            }
            for c in CHANNELS:
                row[CHANNEL_NAME[c]] = r.get(c, "")
            out.append(row)
        return sorted(out, key=lambda x: (-float(x["combined_score"] or 0),
                                          x["protein_a"], x["protein_b"]))

    f_rows, p_rows = edge_rows(full, "functional"), edge_rows(phys, "physical")
    p_f = RAW / f"string_network_{STAMP}.csv"
    p_p = RAW / f"string_physical_{STAMP}.csv"
    p_l = RAW / f"string_lookup_{STAMP}.csv"
    write(p_f, f_rows); write(p_p, p_rows); write(p_l, look_rows)

    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or []
        used = {r["entry_id"] for r in rd}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        for path, q, qe, note in (
            (p_f, "호흡 결과로 수렴하는 물질들의 표적 단백질은 서로 기능적으로 이어져 있는가?",
             "Are the target proteins of substances converging on respiratory "
             "depression functionally associated with each other?",
             "full network · required_score 0.700 · 추가 노드 없음 · 채널 점수 전부 저장. "
             "간선은 연관이지 결합이 아니다. 0.700 에서 간선이 없다는 것은 "
             "'관계 없음'이 아니라 '고신뢰 연관이 기록되지 않음'이다."),
            (p_p, "그 연관 중 같은 복합체에 있다는 근거를 가진 것은 어느 것인가?",
             "Which of those associations are supported by physical-complex evidence?",
             "physical subnetwork · 같은 조건. 교안 W9-2: 기능적 간선을 "
             "'A binds B' 로 쓰지 않는다."),
            (p_l, "질의한 유전자 이름이 어느 STRING 단백질로 해석되는가?",
             "Which STRING protein does each queried gene name resolve to?",
             "교안 W9-2: 이름 하나가 여러 단백질에 걸린다. 정확히 일치하는 것만 쓴다."),
        ):
            data = path.read_bytes()
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            w.writerow({k: "" for k in fields} | {
                "db_key": "STRING", "status": "current",
                "entry_id": f"SRC{seq:03d}", "db_name": "STRING",
                "question": q, "question_en": qe, "access_method": "REST API",
                "endpoint_or_url": BASE,
                "query_or_filter": f"유전자 {len(genes)}개 · species 9606 · "
                                   f"required_score {REQUIRED_SCORE/1000:.3f}",
                "accessed": TODAY.isoformat(), "db_version": "12.5",
                "output_file": path.relative_to(ROOT).as_posix(),
                "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
                "id_type": "gene symbol -> STRING protein ID (taxon.ENSP)",
                "script": "scripts/08_fetch_string.py",
                "sha256": hashlib.sha256(data).hexdigest(),
                "license": "CC BY 4.0", "citable": "yes", "redistributable": "yes",
                "notes": note})

    cross_f = [r for r in f_rows if r["crosses_drug_class"] == "yes"]
    print(f"\n[결과]")
    print(f"  full network     간선 {len(f_rows)}개")
    print(f"  physical         간선 {len(p_rows)}개")
    print(f"  계열을 가로지르는 간선 {len(cross_f)}개")
    for r in cross_f[:12]:
        ch = max(CHANNEL_NAME.values(), key=lambda c: float(r.get(c) or 0))
        print(f"    {r['protein_a']:8s} - {r['protein_b']:8s} "
              f"{r['combined_score']:>6s}  최강채널 {ch} {r.get(ch)}")
    if not cross_f:
        print("    없음. 0.700 에서 계열을 잇는 고신뢰 연관이 기록되지 않았다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
