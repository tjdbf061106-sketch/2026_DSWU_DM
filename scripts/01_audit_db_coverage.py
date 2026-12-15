"""INCB 통제물질 대조표의 각 물질이 어느 DB에 수록돼 있는지 조사한다.

물질을 '많이' 고르는 게 아니라 '여러 DB가 아는' 것으로 고르기 위한 사전 조사다.
신종 유사체는 PubChem 에 구조는 있어도 ChEMBL 에 연구 데이터가 없는 경우가 많고,
그런 물질만 고르면 DB 한두 개에 갇혀 '데이터베이스 활용 다양성' 점수를 받을 수 없다.

하는 일
  1. 대조표 두 시트(Yellow=마약, Green=향정신)를 읽는다.
  2. InChIKey 가 없는 행(식물·혼합물·통계 코드)을 제외하고 사유를 기록한다.
  3. InChIKey 로 중복을 합친다. (대조표의 행 수는 고유 화합물 수가 아니다)
  4. ChEMBL 을 InChIKey 로 조회해 활성·작용기전·표적 레코드 수를 센다.
  5. 결과를 data/raw/incb_db_coverage_<날짜>.csv 로 저장하고 매니페스트에 기록한다.

왜 이름이 아니라 InChIKey 로 조회하는가
  이름 조회는 철자 차이로 실패한다. 예: METAMFETAMINE 은 이름으로는 ChEMBL 에서
  찾지 못하지만 InChIKey 로는 CHEMBL1201201(활성 90건)이 나온다.

실행
  python scripts/01_audit_db_coverage.py            # 전체 (약 4~6분)
  python scripts/01_audit_db_coverage.py --limit 20 # 앞 20개만 (동작 확인용)
  python scripts/01_audit_db_coverage.py --no-cache # 캐시 무시하고 다시 조회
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

import openpyxl

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "data" / "raw" / "INCB_PubChem_crossref.xlsx"
RAW = ROOT / "data" / "raw"
CACHE = ROOT / ".cache" / "chembl_by_inchikey.json"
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
TODAY = TODAY.isoformat()
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"
UA = {"User-Agent": "DSWU-data-mining-course-project/1.0"}
SLEEP = 0.35

# 대조표의 열 이름 -> 쓰기 쉬운 이름
COLS = {
    "IDS 코드": "ids_code", "스케줄": "schedule", "약물명(일반명/INN)": "name",
    "기타명(다른 일반명)": "alt_name", "CAS Number (INCB 기재)": "cas",
    "원본 PDF 페이지": "incb_page", "분자식": "formula", "InChIKey": "inchikey",
    "CID": "cid", "조회 방법 (참고 등급)": "lookup_grade", "검토 사항": "review_note",
}


def get_json(url: str, retries: int = 3):
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == retries:
                raise
        except Exception:
            if attempt == retries:
                raise
        time.sleep(SLEEP * attempt * 2)
    return None


def read_crossref() -> tuple[list[dict], list[dict]]:
    """대조표를 읽어 (분석 대상 행, 제외된 행) 으로 나눈다."""
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    kept, dropped = [], []
    for ws in wb.worksheets:
        if ws.title.startswith("출처"):
            continue
        sheet_kind = "narcotic" if "마약" in ws.title else "psychotropic"
        rows = ws.iter_rows(values_only=True)
        header = [str(c).strip() if c is not None else "" for c in next(rows)]
        idx = {COLS[h]: i for i, h in enumerate(header) if h in COLS}
        for raw in rows:
            if not any(raw):
                continue
            rec = {k: (str(raw[i]).strip() if raw[i] is not None else "") for k, i in idx.items()}
            rec["list"] = sheet_kind
            rec["sheet"] = ws.title
            if not rec.get("inchikey"):
                # 식물·혼합물·통계 코드 등 단일 구조가 없는 행. 임의로 구조를 부여하지 않는다.
                rec["drop_reason"] = "InChIKey 없음 (식물·혼합물·통계 코드이거나 매칭 실패)"
                dropped.append(rec)
            else:
                kept.append(rec)
    wb.close()
    return kept, dropped


def dedupe(rows: list[dict]) -> tuple[list[dict], int]:
    """InChIKey 로 합친다. 같은 물질이 여러 Schedule 에 중복 수록될 수 있다."""
    by_key: dict[str, dict] = {}
    merged = 0
    for r in rows:
        k = r["inchikey"]
        if k in by_key:
            prev = by_key[k]
            prev["duplicate_ids_codes"] = (prev.get("duplicate_ids_codes", "") + " " + r["ids_code"]).strip()
            prev["duplicate_schedules"] = (prev.get("duplicate_schedules", "") + " " + r["schedule"]).strip()
            merged += 1
        else:
            r["duplicate_ids_codes"] = ""
            r["duplicate_schedules"] = ""
            by_key[k] = r
    return list(by_key.values()), merged


def chembl_coverage(inchikey: str) -> dict:
    """InChIKey 로 ChEMBL 을 조회해 수록 규모를 센다."""
    q = urllib.parse.urlencode({"molecule_structures__standard_inchi_key": inchikey, "limit": 1})
    d = get_json(f"{CHEMBL}/molecule.json?{q}")
    mols = (d or {}).get("molecules") or []
    if not mols:
        return {"chembl_id": "", "chembl_activities": 0, "chembl_mechanisms": 0,
                "chembl_pref_name": "", "max_phase": ""}
    m = mols[0]
    cid = m["molecule_chembl_id"]
    act = get_json(f"{CHEMBL}/activity.json?molecule_chembl_id={cid}&limit=1") or {}
    mech = get_json(f"{CHEMBL}/mechanism.json?molecule_chembl_id={cid}&limit=1") or {}
    return {
        "chembl_id": cid,
        "chembl_activities": act.get("page_meta", {}).get("total_count", 0),
        "chembl_mechanisms": mech.get("page_meta", {}).get("total_count", 0),
        "chembl_pref_name": m.get("pref_name") or "",
        "max_phase": m.get("max_phase") if m.get("max_phase") is not None else "",
    }


def load_cache(use: bool) -> dict:
    if use and CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def append_manifest(path: Path, count: int, note: str) -> None:
    with MANIFEST.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields, existing = reader.fieldnames, list(reader)
    used = {r["entry_id"] for r in existing}
    seq = 1
    while f"SRC{seq:03d}" in used:
        seq += 1
    row = {k: "" for k in fields} | {
        "entry_id": f"SRC{seq:03d}", "db_name": "ChEMBL + INCB 대조표",
        "question": "대조표의 각 물질이 어느 DB에 수록돼 있고 연구 데이터가 얼마나 있는가?",
        "access_method": "REST API (ChEMBL) + 로컬 Excel (대조표)",
        "endpoint_or_url": f"{CHEMBL}/molecule.json?molecule_structures__standard_inchi_key=",
        "query_or_filter": "대조표 전 행의 InChIKey 로 조회",
        "accessed": TODAY, "output_file": path.relative_to(ROOT).as_posix(),
        "record_count": count, "id_type": "InChIKey -> ChEMBL ID",
        "script": "scripts/01_audit_db_coverage.py",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "license": "ChEMBL: CC BY-SA 3.0 / 대조표: 수업 제공",
        "citable": "yes", "redistributable": "yes", "notes": note,
    }
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writerow(row)


def main() -> int:
    ap = argparse.ArgumentParser(description="INCB 대조표의 DB 수록 현황 조사")
    ap.add_argument("--limit", type=int, default=0, help="앞 N개만 조회 (동작 확인용)")
    ap.add_argument("--no-cache", action="store_true", help="캐시를 쓰지 않는다")
    args = ap.parse_args()

    if not XLSX.exists():
        print(f"대조표가 없습니다: {XLSX.relative_to(ROOT).as_posix()}")
        return 1

    kept, dropped = read_crossref()
    unique, merged = dedupe(kept)
    print(f"대조표 {len(kept) + len(dropped)}행")
    print(f"  구조 없음으로 제외: {len(dropped)}행 (식물·혼합물·통계 코드 등)")
    print(f"  InChIKey 중복 통합: {merged}행")
    print(f"  조회 대상 고유 화합물: {len(unique)}개")

    targets = unique[: args.limit] if args.limit else unique
    cache = load_cache(not args.no_cache)
    print(f"\nChEMBL 조회 {len(targets)}개 (캐시 {len(cache)}개 보유)")

    for i, rec in enumerate(targets, 1):
        key = rec["inchikey"]
        if key in cache:
            rec.update(cache[key])
        else:
            try:
                info = chembl_coverage(key)
            except Exception as exc:  # 실패를 결측과 구분해 기록한다
                info = {"chembl_id": "", "chembl_activities": -1, "chembl_mechanisms": -1,
                        "chembl_pref_name": "", "max_phase": "", "fetch_error": type(exc).__name__}
            cache[key] = info
            rec.update(info)
            time.sleep(SLEEP)
        if i % 25 == 0 or i == len(targets):
            print(f"  {i}/{len(targets)}")
            save_cache(cache)
    save_cache(cache)

    fields = ["ids_code", "schedule", "list", "name", "alt_name", "cas", "incb_page",
              "formula", "inchikey", "cid", "chembl_id", "chembl_pref_name",
              "chembl_activities", "chembl_mechanisms", "max_phase",
              "duplicate_ids_codes", "duplicate_schedules", "lookup_grade", "review_note"]
    RAW.mkdir(parents=True, exist_ok=True)
    out = raw_path("incb_db_coverage")
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(targets)

    drop_out = raw_path("incb_excluded_rows")
    with drop_out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["ids_code", "schedule", "list", "name", "cas", "drop_reason"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(dropped)

    has = [r for r in targets if r.get("chembl_id")]
    rich = [r for r in has if (r.get("chembl_activities") or 0) >= 50]
    print(f"\n[결과]  {out.relative_to(ROOT).as_posix()}")
    print(f"  ChEMBL 수록:        {len(has):>4} / {len(targets)}")
    print(f"  활성 50건 이상:     {len(rich):>4}  <- 여러 DB를 태울 수 있는 후보")
    print(f"  제외 행 기록:       {drop_out.relative_to(ROOT).as_posix()} ({len(dropped)}행)")

    if not args.limit:
        append_manifest(out, len(targets),
                        f"InChIKey 로 조회. 구조 없는 {len(dropped)}행 제외, 중복 {merged}행 통합. "
                        "이름 조회는 철자 차이로 실패하므로 쓰지 않았다.")
        print("  data/sources_manifest.csv 에 기록")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
