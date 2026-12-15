"""선정된 물질의 표적 단백질을 ChEMBL에서 수집한다.

물질 -> 표적 -> UniProt -> 유전자 로 이어지는 식별자 사슬의 첫 구간이다.
이 사슬이 있어야 서로 다른 DB를 같은 노드로 이을 수 있다.

수집 내용
  1) 작용기전 (mechanism)  : 큐레이터가 확정한 표적. action_type 으로 방향(작용/길항)을 안다.
  2) 활성 (activity)       : 실험값. pchembl_value 가 있는 것만 받는다.
       pchembl = -log10(IC50/Ki/EC50 in M). 값이 있다는 건 단위·관계가 표준화됐다는 뜻이다.
       diazepam 기준 전체 3784건 -> pchembl 보유 223건. 양은 줄지만 비교 가능한 값만 남는다.
  3) 표적 상세 (target)    : UniProt accession 과 유전자 기호.

종(species)을 반드시 기록한다. 같은 표적이라도 사람과 쥐는 다른 근거다.
작업지침서의 근거표 요건(source_record_id / source_url / accessed / species)을 그대로 채운다.

출력
  data/raw/chembl_mechanisms_<날짜>.csv
  data/raw/chembl_activities_<날짜>.csv
  data/raw/chembl_targets_<날짜>.csv

실행
  python scripts/03_fetch_chembl_targets.py            # 전체
  python scripts/03_fetch_chembl_targets.py --limit 3  # 먼저 3개만 시험
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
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

BASE = "https://www.ebi.ac.uk/chembl/api/data"
UA = "Mozilla/5.0 (DSWU data-mining course project; contact via repository)"
SLEEP = 0.25
PAGE = 1000

ACT_FIELDS = ("activity_id,assay_chembl_id,assay_type,assay_description,document_chembl_id,"
              "target_chembl_id,target_organism,target_pref_name,standard_type,"
              "standard_relation,standard_value,standard_units,pchembl_value")


def api(path: str, **params) -> dict | None:
    """ChEMBL REST 호출. 404 는 '없음'이고 그 밖의 실패는 예외로 올린다.

    실패를 '없음'으로 조용히 삼키면 데이터가 없는 건지 못 받은 건지 구분할 수 없다.
    """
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
        except Exception as e:  # 타임아웃·연결 끊김
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ChEMBL 호출 실패: {url} ({last})")


def fetch_activities(chembl_id: str) -> list[dict]:
    """pchembl 값이 있는 활성을 모두 받는다 (페이지 넘김 포함)."""
    out, offset = [], 0
    while True:
        d = api("activity.json", molecule_chembl_id=chembl_id,
                pchembl_value__isnull="false", only=ACT_FIELDS,
                limit=PAGE, offset=offset)
        if not d:
            break
        rows = d.get("activities", [])
        out.extend(rows)
        total = d.get("page_meta", {}).get("total_count", 0)
        offset += PAGE
        if offset >= total or not rows:
            break
        time.sleep(SLEEP)
    return out


def _store_targets(cache: dict, chunk: list[str], got: dict) -> None:
    for tid in chunk:
        x = got.get(tid)
        comps = []
        for c in (x or {}).get("target_components", []):
            genes = [s["component_synonym"] for s in c.get("target_component_synonyms", [])
                     if s.get("syn_type") == "GENE_SYMBOL"]
            comps.append({"accession": c.get("accession"),
                          "gene_symbol": genes[0] if genes else "",
                          "description": c.get("component_description", "")})
        cache[tid] = {"target_chembl_id": tid, "pref_name": (x or {}).get("pref_name", ""),
                      "target_type": (x or {}).get("target_type", ""),
                      "organism": (x or {}).get("organism", ""),
                      "tax_id": (x or {}).get("tax_id", ""), "components": comps}


def fetch_targets(target_ids: list[str], cache: dict, cpath: Path) -> list[str]:
    """표적 상세를 묶어서 받는다. 실패한 묶음은 쪼개서 다시 시도한다.

    하나씩 받으면 요청당 6초라 500개에 50분이 걸린다. 묶으면 50개를 5초에 받는다.
    다만 ChEMBL 이 묶음 질의에 간헐적으로 500 을 돌려준다. 묶음 하나가 실패했다고
    전체를 버리면 안 되므로, 실패하면 절반으로 쪼개 내려가고 1개에서도 실패하면
    그 표적만 포기한 뒤 목록에 남긴다.
    """
    todo = [t for t in target_ids if t not in cache]
    lost: list[str] = []
    queue = [todo[n:n + 50] for n in range(0, len(todo), 50)]
    done = 0
    while queue:
        chunk = queue.pop(0)
        try:
            d = api("target.json", target_chembl_id__in=",".join(chunk), limit=100)
            _store_targets(cache, chunk, {x["target_chembl_id"]: x for x in (d or {}).get("targets", [])})
            done += len(chunk)
            cpath.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            print(f"  {done}/{len(todo)}")
        except Exception as e:
            if len(chunk) == 1:
                lost.append(chunk[0])
                print(f"  포기: {chunk[0]} ({e})")
            else:
                mid = len(chunk) // 2
                queue.insert(0, chunk[mid:])
                queue.insert(0, chunk[:mid])
                print(f"  묶음 {len(chunk)}개 실패 -> {mid}개씩으로 쪼개 재시도")
        time.sleep(SLEEP)
    return lost


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def append_manifest(entries: list[dict]) -> None:
    """data/sources_manifest.csv 에 이번 추출을 기록한다.

    매니페스트는 17열 스키마다. DictWriter 에 다른 열 이름을 주면 행이 조용히
    어긋나 헤더와 값이 밀린다. 기존 헤더를 읽어서 그대로 쓴다.
    """
    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        existing = list(reader)
    used = {r["entry_id"] for r in existing}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        for entry in entries:
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            writer.writerow({k: "" for k in fieldnames} | entry | {"entry_id": f"SRC{seq:03d}"})
    print(f"  data/sources_manifest.csv 에 {len(entries)}행 기록")


def manifest_entry(path: Path, question: str, endpoint: str, query: str,
                   id_type: str, notes: str) -> dict:
    data = path.read_bytes()
    return {
        "db_name": "ChEMBL 35 (EMBL-EBI)", "question": question,
        "access_method": "REST API", "endpoint_or_url": endpoint, "query_or_filter": query,
        "accessed": TODAY.isoformat(), "db_version": "ChEMBL 35",
        "output_file": path.relative_to(ROOT).as_posix(),
        "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
        "id_type": id_type, "script": "scripts/03_fetch_chembl_targets.py",
        "sha256": hashlib.sha256(data).hexdigest(), "license": "CC BY-SA 3.0",
        "citable": "yes", "redistributable": "yes", "notes": notes,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="ChEMBL 표적 수집")
    ap.add_argument("--limit", type=int, help="앞에서 N개 물질만 (시험용)")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()

    src = ROOT / "data" / "chemical_list.csv"
    if not src.exists():
        print("data/chemical_list.csv 가 없습니다. 먼저 scripts/02_select_substances.py 를 실행하세요.")
        return 1
    with src.open(encoding="utf-8-sig", newline="") as f:
        chems = list(csv.DictReader(f))
    if args.limit:
        chems = chems[:args.limit]

    CACHE.mkdir(exist_ok=True)
    cpath = CACHE / "chembl_targets.json"
    mpath = CACHE / "chembl_molecules.json"
    tcache: dict = {}
    mcache: dict = {}
    if not args.no_cache:
        if cpath.exists():
            tcache = json.loads(cpath.read_text(encoding="utf-8"))
        if mpath.exists():
            mcache = json.loads(mpath.read_text(encoding="utf-8"))

    mech_rows: list[dict] = []
    act_rows: list[dict] = []
    failures: list[str] = []
    per_chem: list[dict] = []   # 물질별 수확량. 0인 물질을 찾아내려고 남긴다

    print(f"물질 {len(chems)}개의 표적을 ChEMBL에서 받습니다 "
          f"(캐시: 물질 {len(mcache)}개 / 표적 {len(tcache)}개)\n")
    for i, c in enumerate(chems, 1):
        cid, name = c["chembl_id"], c["input_name"]
        try:
            if cid in mcache:
                mechs, acts = mcache[cid]["mechanisms"], mcache[cid]["activities"]
            else:
                d = api("mechanism.json", molecule_chembl_id=cid, limit=100)
                mechs = (d or {}).get("mechanisms", [])
                acts = fetch_activities(cid)
                mcache[cid] = {"mechanisms": mechs, "activities": acts}
                mpath.write_text(json.dumps(mcache, ensure_ascii=False), encoding="utf-8")
            for m in mechs:
                mech_rows.append({
                    "ids_code": c["ids_code"], "input_name": name, "drug_class": c["drug_class"],
                    "molecule_chembl_id": cid, "target_chembl_id": m.get("target_chembl_id", ""),
                    "mechanism_of_action": m.get("mechanism_of_action", ""),
                    "action_type": m.get("action_type", ""), "max_phase": m.get("max_phase", ""),
                    "mechanism_refs": "; ".join(
                        f"{r.get('ref_type')}:{r.get('ref_id')}" for r in m.get("mechanism_refs", [])),
                    "source_record_id": m.get("mec_id", ""),
                    "source_url": f"https://www.ebi.ac.uk/chembl/compound_report_card/{cid}/",
                    "accessed": TODAY.isoformat(), "evidence_type": "db_recorded",
                })
            for a in acts:
                act_rows.append({
                    "ids_code": c["ids_code"], "input_name": name, "drug_class": c["drug_class"],
                    "molecule_chembl_id": cid, "target_chembl_id": a.get("target_chembl_id", ""),
                    "target_pref_name": a.get("target_pref_name", ""),
                    "species": a.get("target_organism", ""),
                    "standard_type": a.get("standard_type", ""),
                    "standard_relation": a.get("standard_relation", ""),
                    "standard_value": a.get("standard_value", ""),
                    "standard_units": a.get("standard_units", ""),
                    "pchembl_value": a.get("pchembl_value", ""),
                    "assay_type": a.get("assay_type", ""),
                    "assay_chembl_id": a.get("assay_chembl_id", ""),
                    "assay_description": (a.get("assay_description") or "")[:300],
                    "document_chembl_id": a.get("document_chembl_id", ""),
                    "source_record_id": a.get("activity_id", ""),
                    "source_url": f"https://www.ebi.ac.uk/chembl/assay_report_card/{a.get('assay_chembl_id','')}/",
                    "accessed": TODAY.isoformat(), "evidence_type": "db_recorded",
                })
            nm = len(mechs)
            per_chem.append({"ids_code": c["ids_code"], "input_name": name,
                             "drug_class": c["drug_class"], "molecule_chembl_id": cid,
                             "chembl_activities_total": c["chembl_activities"],
                             "activities_with_pchembl": len(acts), "mechanisms": nm,
                             "distinct_targets": len({a.get("target_chembl_id") for a in acts if a.get("target_chembl_id")}) + nm})
            print(f"  {i:>2}/{len(chems)}  {name[:26]:26s} 전체 {c['chembl_activities']:>5} -> 비교가능 {len(acts):>4}  기전 {nm}")
        except Exception as e:
            failures.append(f"{name} ({cid}): {e}")
            print(f"  {i:>2}/{len(chems)}  {name[:26]:26s} 실패 -> {e}")
        time.sleep(SLEEP)

    # 등장한 표적의 상세를 받는다
    tids = sorted({r["target_chembl_id"] for r in mech_rows + act_rows if r["target_chembl_id"]})
    print(f"\n고유 표적 {len(tids)}개의 상세 정보를 받습니다")
    tgt_rows: list[dict] = []
    lost = fetch_targets(tids, tcache, cpath)
    if lost:
        failures.append(f"표적 상세를 받지 못함 {len(lost)}개: {', '.join(lost[:10])}")
    for tid in tids:
        t = tcache.get(tid)
        if not t:
            continue
        comps = t["components"] or [{"accession": "", "gene_symbol": "", "description": ""}]
        for comp in comps:
            tgt_rows.append({"target_chembl_id": tid, "target_pref_name": t["pref_name"],
                             "target_type": t["target_type"], "species": t["organism"],
                             "tax_id": t["tax_id"], "uniprot_accession": comp["accession"] or "",
                             "gene_symbol": comp["gene_symbol"],
                             "component_description": comp["description"],
                             "source_url": f"https://www.ebi.ac.uk/chembl/target_report_card/{tid}/",
                             "accessed": TODAY.isoformat()})
    RAW.mkdir(parents=True, exist_ok=True)
    p_m = RAW / f"chembl_mechanisms_{STAMP}.csv"
    p_a = RAW / f"chembl_activities_{STAMP}.csv"
    p_t = RAW / f"chembl_targets_{STAMP}.csv"
    write_csv(p_m, ["ids_code", "input_name", "drug_class", "molecule_chembl_id", "target_chembl_id",
                    "mechanism_of_action", "action_type", "max_phase", "mechanism_refs",
                    "source_record_id", "source_url", "accessed", "evidence_type"], mech_rows)
    write_csv(p_a, ["ids_code", "input_name", "drug_class", "molecule_chembl_id", "target_chembl_id",
                    "target_pref_name", "species", "standard_type", "standard_relation",
                    "standard_value", "standard_units", "pchembl_value", "assay_type",
                    "assay_chembl_id", "assay_description", "document_chembl_id",
                    "source_record_id", "source_url", "accessed", "evidence_type"], act_rows)
    write_csv(p_t, ["target_chembl_id", "target_pref_name", "target_type", "species", "tax_id",
                    "uniprot_accession", "gene_symbol", "component_description",
                    "source_url", "accessed"], tgt_rows)
    p_y = RAW / f"chembl_yield_per_substance_{STAMP}.csv"
    write_csv(p_y, ["ids_code", "input_name", "drug_class", "molecule_chembl_id",
                    "chembl_activities_total", "activities_with_pchembl", "mechanisms",
                    "distinct_targets"], per_chem)
    append_manifest([
        manifest_entry(p_m, "각 물질의 확정된 표적과 작용 방향은 무엇인가?",
                       f"{BASE}/mechanism.json", "molecule_chembl_id=<선정 42개 물질>",
                       "ChEMBL ID -> target ChEMBL ID",
                       "큐레이터가 확정한 표적. action_type 으로 작용/길항 방향을 안다."),
        manifest_entry(p_a, "각 물질이 어떤 표적에 얼마나 강하게 결합하는가?",
                       f"{BASE}/activity.json",
                       "molecule_chembl_id=<선정 42개 물질> & pchembl_value__isnull=false",
                       "ChEMBL ID -> target ChEMBL ID",
                       "pchembl 값이 있는 활성만 받았다. 단위·관계가 표준화돼 물질 간 비교가 가능하다. "
                       "종(species)을 열로 보존했다."),
        manifest_entry(p_t, "각 표적은 어떤 단백질·유전자에 해당하는가?",
                       f"{BASE}/target.json", "target_chembl_id__in=<위에서 나온 표적 전체>",
                       "target ChEMBL ID -> UniProt accession -> 유전자 기호",
                       "식별자 사슬의 연결 고리. 다른 DB와 잇는 기준이 된다."),
        manifest_entry(p_y, "물질별로 실제 쓸 수 있는 자료는 얼마나 되는가?",
                       "(위 결과의 집계)", "-", "-",
                       "전체 활성 건수와 pchembl 보유 건수의 차이를 기록. "
                       "활성 건수가 많아도 비교 가능한 자료는 적을 수 있다."),
    ])

    genes = {r["gene_symbol"] for r in tgt_rows if r["gene_symbol"]}
    human = {r["gene_symbol"] for r in tgt_rows if r["gene_symbol"] and r["species"] == "Homo sapiens"}
    print(f"\n[결과]")
    print(f"  작용기전   {len(mech_rows):>6}건  ->  {p_m.relative_to(ROOT).as_posix()}")
    print(f"  활성       {len(act_rows):>6}건  ->  {p_a.relative_to(ROOT).as_posix()}")
    print(f"  표적 성분  {len(tgt_rows):>6}건  ->  {p_t.relative_to(ROOT).as_posix()}")
    print(f"  고유 표적  {len(tids):>6}개 / 고유 유전자 {len(genes)}개 (사람 {len(human)}개)")
    print(f"  data/sources_manifest.csv 에 기록")
    empty = [r for r in per_chem if r["distinct_targets"] == 0]
    if empty:
        print(f"\n⚠ 표적을 하나도 얻지 못한 물질 {len(empty)}개")
        for r in empty:
            print(f"   {r['ids_code']} {r['input_name'][:24]:24s} 전체 활성 {r['chembl_activities_total']}건이지만 pchembl 값이 없음")
        print("   -> 다른 DB(CTD 등)로 보완하거나 대상에서 제외할지 판단해야 합니다")
    if failures:
        print(f"\n⚠ 실패 {len(failures)}건 — 자료 없음이 아니라 받지 못한 것이므로 다시 실행해야 합니다")
        for x in failures[:10]:
            print("   ", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
