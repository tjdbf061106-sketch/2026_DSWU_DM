"""ClinPGx 에서 약물유전체 주석을 받아 약동학(PK) 층을 만든다.

왜 ChEMBL 이 아니라 여기인가
  ChEMBL 활성 자료는 "X 가 Y 에 작용한다"를 기록하지 "Y 가 X 를 대사한다"를 기록하지 않는다.
  MIDAZOLAM 의 CYP3A4 "억제" pchembl 7.2 는 미다졸람이 CYP3A4 의 표준 기질이라 생긴
  측정이다. 이를 공유 표적으로 세면 방향을 뒤집은 주장이 된다.
  ClinPGx 는 유전자-약물 관계를 Metabolism/PK · Toxicity · Efficacy · Dosage 로
  분류해 직접 기록하므로 이 층에 맞는 자료원이다.

접속 주의 (이미 한 번 틀렸던 것)
  - 구 호스트 api.pharmgkb.org 는 연결되지 않는다. api.clinpgx.org 를 쓴다.
  - `chemical` 응답에는 counts 필드가 없다. 주석 수를 세려고 counts 를 읽으면
    전 약물이 0 으로 나와 "약물유전체 근거가 없다"는 완전히 틀린 결론이 된다.
    주석은 clinicalAnnotation 엔드포인트로 직접 받아서 센다.
  - relatedGenes 는 비어 있다. 유전자는 relatedAlleles[].symbol 에 있다
    (예: 'CYP2C19*2' -> 유전자 CYP2C19).

이름 문제
  INCB 표기와 ClinPGx 표기가 다르다 (AMFETAMINE vs amphetamine).
  별칭표를 두고, 그래도 못 찾으면 '자료 없음'이 아니라 '조회 실패'로 기록한다.
  이 둘을 섞으면 안 된다.

출력
  data/raw/clinpgx_annotations_<날짜>.csv   물질-유전자-근거수준
  data/raw/clinpgx_lookup_<날짜>.csv        이름 조회 결과 (실패 포함)

실행
  python scripts/06_fetch_clinpgx_pk.py
  python scripts/06_fetch_clinpgx_pk.py --limit 5
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CACHE = ROOT / ".cache"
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

BASE = "https://api.clinpgx.org/v1/data"
UA = "Mozilla/5.0 (DSWU data-mining course project; contact via repository)"
SLEEP = 0.4

# INCB 표기 -> ClinPGx 표기. 조회 실패한 것을 보고 채운다.
ALIASES = {
    "AMFETAMINE": ["amphetamine"],
    "DEXAMFETAMINE": ["dextroamphetamine", "amphetamine"],
    "METAMFETAMINE": ["methamphetamine"],
    "DEXTROPROPOXYPHENE": ["propoxyphene", "dextropropoxyphene"],
    "MDMA": ["3,4-methylenedioxymethamphetamine", "mdma"],
    "PENTOBARBITAL": ["pentobarbital", "pentobarbitone"],
    "SECOBARBITAL": ["secobarbital", "quinalbarbitone"],
    "AMOBARBITAL": ["amobarbital", "amylobarbitone"],
    "PHENOBARBITAL": ["phenobarbital", "phenobarbitone"],
}

GENE_FROM_ALLELE = re.compile(r"^([A-Za-z0-9\-]+?)(\*|\s|$)")


def api(path: str, **params) -> dict | None:
    url = f"{BASE}/{path}?" + urllib.parse.urlencode(params)
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
        except Exception as e:
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ClinPGx 호출 실패: {url} ({last})")


def find_chemical(name: str) -> tuple[str, str, str]:
    """물질 이름으로 PA accession 을 찾는다. (accession, 매칭된이름, 사용한질의) 반환."""
    tries = [name.lower()] + [a.lower() for a in ALIASES.get(name.upper(), [])]
    for q in tries:
        d = api("chemical", name=q, view="base")
        rows = (d or {}).get("data") or []
        if rows:
            return rows[0]["id"], rows[0]["name"], q
        time.sleep(SLEEP)
    return "", "", " | ".join(tries)


def main() -> int:
    ap = argparse.ArgumentParser(description="ClinPGx 약물유전체 주석 수집")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()

    src = ROOT / "data" / "chemical_list.csv"
    with src.open(encoding="utf-8-sig", newline="") as f:
        chems = list(csv.DictReader(f))
    if args.limit:
        chems = chems[:args.limit]

    CACHE.mkdir(exist_ok=True)
    cpath = CACHE / "clinpgx.json"
    cache = {}
    if cpath.exists() and not args.no_cache:
        cache = json.loads(cpath.read_text(encoding="utf-8"))

    lookup_rows, ann_rows, failures = [], [], []
    print(f"물질 {len(chems)}개의 약물유전체 주석을 받습니다 (캐시 {len(cache)}개)\n")

    for i, c in enumerate(chems, 1):
        name = c["input_name"]
        try:
            if name in cache and not args.no_cache:
                acc, matched, q, anns = (cache[name][k] for k in ("acc", "matched", "query", "anns"))
            else:
                acc, matched, q = find_chemical(name)
                anns = []
                if acc:
                    d = api("clinicalAnnotation",
                            **{"relatedChemicals.accessionId": acc, "view": "max"})
                    anns = (d or {}).get("data") or []
                cache[name] = {"acc": acc, "matched": matched, "query": q, "anns": anns}
                cpath.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
                time.sleep(SLEEP)

            lookup_rows.append({
                "ids_code": c["ids_code"], "input_name": name, "drug_class": c["drug_class"],
                "clinpgx_accession": acc, "clinpgx_name": matched, "query_used": q,
                "annotation_count": len(anns),
                "status": "found" if acc else "not_in_clinpgx",
                "accessed": TODAY.isoformat()})

            for a in anns:
                genes = sorted({m.group(1) for al in a.get("relatedAlleles", [])
                                if (m := GENE_FROM_ALLELE.match(al.get("symbol") or ""))})
                lvl = (a.get("levelOfEvidence") or {}).get("term", "")
                for g in (genes or [""]):
                    ann_rows.append({
                        "ids_code": c["ids_code"], "input_name": name,
                        "drug_class": c["drug_class"], "clinpgx_accession": acc,
                        "gene_symbol": g,
                        "annotation_types": ";".join(a.get("types") or []),
                        "level_of_evidence": lvl,
                        "is_pk": "yes" if "Metabolism/PK" in (a.get("types") or []) else "no",
                        "alleles": ";".join(al.get("symbol", "") for al in a.get("relatedAlleles", []))[:200],
                        "phenotypes": ";".join(p.get("name", "") for p in a.get("relatedDiseases", []))[:200],
                        "annotation_name": (a.get("name") or "")[:220],
                        "source_record_id": a.get("accessionId", ""),
                        "source_url": f"https://www.clinpgx.org/clinicalAnnotation/{a.get('accessionId','')}",
                        "accessed": TODAY.isoformat(), "evidence_type": "db_recorded",
                    })
            mark = f"{len(anns):>3}건" if acc else "  조회실패"
            print(f"  {i:>2}/{len(chems)}  {name[:24]:24s} {mark}  {matched or q}")
        except Exception as e:
            failures.append(f"{name}: {e}")
            print(f"  {i:>2}/{len(chems)}  {name[:24]:24s} 오류 -> {e}")

    RAW.mkdir(parents=True, exist_ok=True)
    p_l = RAW / f"clinpgx_lookup_{STAMP}.csv"
    p_a = RAW / f"clinpgx_annotations_{STAMP}.csv"
    for path, data in ((p_l, lookup_rows), (p_a, ann_rows)):
        if not data:
            continue
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or []
        used = {r["entry_id"] for r in rd}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        for path, question, note in (
            (p_a, "각 물질에 대해 어떤 유전자 변이가 대사·독성·효과에 영향을 주는가?",
             "relatedAlleles[].symbol 에서 유전자를 뽑는다. relatedGenes 는 비어 있다. "
             "chemical 응답에 counts 필드가 없으므로 주석은 직접 받아서 센다."),
            (p_l, "각 물질이 ClinPGx 에 수록돼 있는가?",
             "조회 실패와 '주석 0건'을 구분해 기록한다. 둘을 섞으면 '근거 없음'이라는 틀린 결론이 된다."),
        ):
            if not path.exists():
                continue
            data = path.read_bytes()
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            w.writerow({k: "" for k in fields} | {
                "entry_id": f"SRC{seq:03d}", "db_name": "ClinPGx (구 PharmGKB)",
                "question": question, "access_method": "REST API",
                "endpoint_or_url": BASE, "query_or_filter": "선정 42개 물질",
                "accessed": TODAY.isoformat(), "db_version": "v1",
                "output_file": path.relative_to(ROOT).as_posix(),
                "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
                "id_type": "물질명 -> PA accession -> 유전자 기호",
                "script": "scripts/06_fetch_clinpgx_pk.py",
                "sha256": hashlib.sha256(data).hexdigest(),
                "license": "CC BY-SA 4.0", "citable": "yes", "redistributable": "yes",
                "notes": note})

    found = [r for r in lookup_rows if r["status"] == "found"]
    miss = [r for r in lookup_rows if r["status"] != "found"]
    pk = [r for r in ann_rows if r["is_pk"] == "yes"]
    print(f"\n[결과]")
    print(f"  ClinPGx 수록      {len(found)} / {len(lookup_rows)}")
    print(f"  주석 합계         {len(ann_rows)}행  ->  {p_a.relative_to(ROOT).as_posix()}")
    print(f"  그중 Metabolism/PK {len(pk)}행")
    if miss:
        print(f"\n조회되지 않은 물질 {len(miss)}개 — '근거 없음'이 아니라 '못 찾음'이다:")
        for r in miss:
            print(f"   {r['input_name'][:24]:24s} 시도한 이름: {r['query_used']}")
    if failures:
        print(f"\n⚠ 오류 {len(failures)}건:")
        for x in failures[:10]:
            print("   ", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
