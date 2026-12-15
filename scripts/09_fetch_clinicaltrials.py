"""ClinicalTrials.gov 에서 각 물질의 등록 연구와 연구 조건을 받는다.

왜 필요한가
  파이프라인 12쪽은 정신질환 분석에 "CTD 질환 문헌 + ClinicalTrials.gov
  연구 조건" 을 쓰라고 한다. 지금까지 정신질환 층은 CTD 한 곳에서만 왔다.
  CTD 는 논문에 보고된 화학물질-질환 연관이고, 등록부는 사람을 대상으로
  무엇을 연구하기로 등록했는가다. 둘은 다른 질문에 답한다.

교안(W13-1)이 경고하는 것을 그대로 지킨다
  - "Completed is not results posted". overallStatus 와 hasResults 는
    별개 항목이다. 완료를 결과 있음으로 읽으면 안 된다.
  - "Search hit != a trial exists". 개입(intervention)으로 걸린 것과
    본문에 이름만 스친 것은 다르다. 개입 필드로 질의하고, 걸린 수를
    그대로 적는다.
  - "12 PBO studies != 12 human exposure studies". 등록 건수는
    연구된 양이지 위험의 크기가 아니다.
  - 등록부는 심사가 아니다. 스폰서가 입력한다.

이 자료로 하지 않는 것
  결과(효과·부작용 크기)를 읽지 않는다. 이 층은 "사람 대상으로 어떤
  조건에서 연구되었는가" 라는 맥락일 뿐이다.

출력
  data/raw/ctgov_studies_<날짜>.csv     물질별 연구 (NCT·조건·상태·결과여부)
  data/raw/ctgov_lookup_<날짜>.csv      물질별 조회 결과 (0건 포함)

실행
  python scripts/09_fetch_clinicaltrials.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
import datetime
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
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

BASE = "https://clinicaltrials.gov/api/v2/studies"
PAGE = 200
MAX_PER_SUBSTANCE = 600     # 흔한 약은 수천 건이다. 상한을 적어 둔다.

FIELDS = ("NCTId,BriefTitle,OverallStatus,HasResults,Condition,"
          "StudyType,Phase,StartDate")


def fetch(name: str) -> tuple[int, list[dict]]:
    """개입 필드로 질의한다. 본문 전체 검색이 아니다."""
    rows, token, total = [], None, 0
    while True:
        q = {"query.intr": name, "pageSize": PAGE, "fields": FIELDS,
             "countTotal": "true"}
        if token:
            q["pageToken"] = token
        url = BASE + "?" + urllib.parse.urlencode(q)
        req = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
        with urllib.request.urlopen(req, timeout=90) as r:
            d = json.loads(r.read().decode("utf-8"))
        total = d.get("totalCount", total)
        for s in d.get("studies", []):
            ps = s.get("protocolSection", {})
            rows.append({
                "nct_id": ps.get("identificationModule", {}).get("nctId", ""),
                "brief_title": ps.get("identificationModule", {})
                                 .get("briefTitle", "")[:200],
                "overall_status": ps.get("statusModule", {})
                                    .get("overallStatus", ""),
                "has_results": "yes" if s.get("hasResults") else "no",
                "study_type": ps.get("designModule", {}).get("studyType", ""),
                "phases": ";".join(ps.get("designModule", {}).get("phases", [])),
                "start_date": ps.get("statusModule", {})
                                .get("startDateStruct", {}).get("date", ""),
                "conditions": ";".join(ps.get("conditionsModule", {})
                                         .get("conditions", [])),
            })
        token = d.get("nextPageToken")
        if not token or len(rows) >= MAX_PER_SUBSTANCE:
            break
        time.sleep(0.3)
    return total, rows


def main() -> int:
    with open(RAW / f"ctd_chemical_map_{STAMP}.csv", encoding="utf-8-sig") as f:
        subs = sorted({r["input_name"] for r in csv.DictReader(f)})
    print(f"물질 {len(subs)}개를 개입(intervention) 으로 조회한다.\n")

    all_rows, lookup = [], []
    for i, s in enumerate(subs, 1):
        try:
            total, rows = fetch(s)
            status, err = "found" if total else "no_study", ""
        except Exception as e:                      # noqa: BLE001
            total, rows, status, err = 0, [], "query_failed", str(e)[:120]
        for r in rows:
            r["input_name"] = s
        all_rows.extend(rows)
        lookup.append({
            "input_name": s, "status": status,
            "total_in_registry": total, "rows_retrieved": len(rows),
            "truncated": "yes" if total > len(rows) else "no",
            "error": err,
        })
        mark = "·" if status == "found" else ("0" if status == "no_study" else "!")
        print(f"  [{i:2d}/{len(subs)}] {mark} {s[:22]:22s} 등록 {total:>5d}건 "
              f"· 받음 {len(rows):>3d}")
        time.sleep(0.25)

    p_s = RAW / f"ctgov_studies_{STAMP}.csv"
    p_l = RAW / f"ctgov_lookup_{STAMP}.csv"
    for path, data in ((p_s, all_rows), (p_l, lookup)):
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader(); w.writerows(data)

    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or []
        used = {r["entry_id"] for r in rd}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        for path, q, qe, note in (
            (p_s, "각 물질은 사람을 대상으로 어떤 조건에서 연구되도록 등록되었는가?",
             "Under which conditions is each substance registered for study in "
             "humans?",
             "개입(intervention) 필드로 질의한다. 본문 전체 검색이 아니다. "
             "교안 W13-1: overallStatus 와 hasResults 는 별개다. 완료를 "
             "결과 있음으로 읽지 않는다. 등록 건수는 연구된 양이지 위험의 "
             f"크기가 아니다. 물질당 최대 {MAX_PER_SUBSTANCE}건까지 받고 "
             "넘으면 truncated 로 표시한다."),
            (p_l, "각 물질이 등록부에 조회되는가, 몇 건인가?",
             "Does each substance appear in the registry, and in how many studies?",
             "0건과 조회 실패를 구분해 기록한다. 받은 행 수가 등록 총수보다 "
             "적으면 truncated=yes 다."),
        ):
            data = path.read_bytes()
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            w.writerow({k: "" for k in fields} | {
                "db_key": "ClinicalTrials.gov", "status": "current",
                "entry_id": f"SRC{seq:03d}", "db_name": "ClinicalTrials.gov",
                "question": q, "question_en": qe, "access_method": "REST API v2",
                "endpoint_or_url": BASE,
                "query_or_filter": "query.intr = 물질명 (선정 42개)",
                "accessed": TODAY.isoformat(), "db_version": "API v2",
                "output_file": path.relative_to(ROOT).as_posix(),
                "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
                "id_type": "물질명 -> NCT ID",
                "script": "scripts/09_fetch_clinicaltrials.py",
                "sha256": hashlib.sha256(data).hexdigest(),
                "license": "U.S. NLM, public domain", "citable": "yes",
                "redistributable": "yes", "notes": note})

    found = [r for r in lookup if r["status"] == "found"]
    trunc = [r for r in lookup if r["truncated"] == "yes"]
    print(f"\n[결과]")
    print(f"  등록 연구가 있는 물질  {len(found)} / {len(subs)}")
    print(f"  받은 연구 행           {len(all_rows)}")
    print(f"  상한에 걸린 물질       {len(trunc)}개 (truncated=yes)")
    zero = [r["input_name"] for r in lookup if r["status"] == "no_study"]
    if zero:
        print(f"  등록 0건              {', '.join(zero)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
