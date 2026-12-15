"""DB 수록 현황을 근거로 분석 대상 물질을 선정한다.

손으로 고르지 않고 규칙으로 고른다. 채점자가 같은 규칙으로 같은 목록을 얻을 수 있어야 한다.

선정 규칙 (한 줄)
    ChEMBL 활성 >= 50  AND  (작용기전 기록 >= 1  OR  활성 >= 200)

왜 이 규칙인가
  - 활성 50건 미만: 표적 비교를 할 만큼 자료가 없다. 신종 유사체 대부분이 여기 해당한다.
  - 작용기전 기록이 있으면 표적 단백질이 명시돼 있어 유전자 노드로 바로 잇는다.
  - 기전 기록이 없어도 활성 200건 이상이면 표적을 활성 자료에서 추릴 수 있다.
    (morphine, cocaine, codeine 처럼 오래 연구된 물질이 여기 해당한다)

입력: data/raw/incb_db_coverage_<날짜>.csv  (scripts/01_audit_db_coverage.py 산출)
출력: data/chemical_list.csv                (이후 모든 수집의 입력)

실행
  python scripts/02_select_substances.py
  python scripts/02_select_substances.py --min-activities 100   # 기준을 조이고 싶을 때
"""
from __future__ import annotations

import argparse
import csv
import datetime
import glob
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent

# 입력 스냅샷은 configs/data_snapshot.json 한 곳에서 온다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import raw_path, read_required  # noqa: E402
OUT = ROOT / "data" / "chemical_list.csv"
# 접근일도 스냅샷에서 파생한다. 입력이 20261215 인데 기록이
# 오늘로 적히면 두 기록이 어긋난다.
from snapshot import snapshot_date  # noqa: E402
_S = snapshot_date()
TODAY = f"{_S[:4]}-{_S[4:6]}-{_S[6:]}"

# 계열 분류. 보고서에서 '계열을 넘나드는 조합'을 보여주려면 분류가 필요하다.
# ChEMBL 이 계열을 주지 않으므로 이름 규칙으로 나누고, 분류 근거를 열에 남긴다.
CLASS_RULES = [
    # 접미사 세 가지를 모두 본다: ZEPAM(diazepam) · ZOLAM(alprazolam) · ZAM(clobazam).
    # ZOLAM 은 ZAM 으로 끝나지 않으므로(…O-L-A-M) 따로 검사해야 한다.
    ("benzodiazepine", lambda n: n.endswith(("ZEPAM", "ZOLAM", "ZAM")) or "AZEPATE" in n),
    # BARBITAL 뿐 아니라 BUTALBITAL 도 바르비투르산염이다
    ("barbiturate",    lambda n: n.endswith("BITAL")),
    ("opioid",         lambda n: any(k in n for k in (
        "FENTANYL", "MORPHINE", "CODEINE", "OXYCODONE", "METHADONE", "PROPOXYPHENE",
        "PETHIDINE", "BUPRENORPHINE", "HYDROMORPHONE", "OXYMORPHONE", "TRAMADOL", "OPIUM"))),
    ("stimulant",      lambda n: any(k in n for k in (
        "AMFETAMINE", "AMPHETAMINE", "METHYLPHENIDATE", "COCAINE", "PHENTERMINE",
        "MAZINDOL", "PEMOLINE", "MDMA", "CATHINONE", "METHCATHINONE"))),
    ("dissociative",   lambda n: any(k in n for k in ("PHENCYCLIDINE", "KETAMINE", "ROLICYCLIDINE"))),
    ("cannabinoid",    lambda n: "CANNAB" in n or "TETRAHYDRO" in n),
    ("sedative_other", lambda n: any(k in n for k in (
        "ZOLPIDEM", "MEPROBAMATE", "CARISOPRODOL", "METHAQUALONE", "GLUTETHIMIDE",
        "METHYPRYLON", "ETHINAMATE", "ETHCHLORVYNOL", "CHLORAL"))),
]


# 단일 구조가 아닌 항목. 대조표가 단일 CID 를 붙였더라도 1:1 매핑으로 쓰지 않는다.
# 수업안내도 "식물·혼합물·통계 코드에 단일 구조를 임의로 부여하지 않았다"고 명시한다.
MIXTURE_WORDS = ("RESIN", "EXTRACT", "TINCTURE", "CONCENTRATE", "PREPARATION", "STRAW", "POPPY")


def is_mixture(name: str) -> bool:
    return any(w in (name or "").upper() for w in MIXTURE_WORDS)


def classify(name: str) -> str:
    n = (name or "").upper()
    for label, rule in CLASS_RULES:
        if rule(n):
            return label
    return "other"


def main() -> int:
    ap = argparse.ArgumentParser(description="DB 수록 현황으로 분석 대상 선정")
    ap.add_argument("--min-activities", type=int, default=50)
    ap.add_argument("--rich-activities", type=int, default=200)
    args = ap.parse_args()

    # 예전에는 glob 으로 '가장 최근 파일'을 집었다. 날짜가 다른 파일이
    # 하나 섞이면 조용히 그쪽을 읽는다. 스냅샷을 명시해 읽는다.
    src = raw_path("incb_db_coverage")
    rows = read_required(src)

    for r in rows:
        r["act"] = int(r.get("chembl_activities") or 0)
        r["mech"] = int(r.get("chembl_mechanisms") or 0)

    passed = [r for r in rows
              if r.get("chembl_id")
              and r["act"] >= args.min_activities
              and (r["mech"] >= 1 or r["act"] >= args.rich_activities)]
    # 혼합물·식물 유래 항목은 규칙을 통과해도 제외한다
    excluded = [r for r in passed if is_mixture(r["name"])]
    selected = [r for r in passed if not is_mixture(r["name"])]
    selected.sort(key=lambda r: (-r["act"], r["name"]))

    fields = ["no", "ids_code", "schedule", "list", "drug_class", "input_name",
              "pubchem_cid", "inchikey", "chembl_id", "cas_rn",
              "chembl_activities", "chembl_mechanisms", "incb_page",
              "duplicate_schedules", "review_note", "why_included"]
    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(selected, 1):
            reason = ("작용기전 기록 있음" if r["mech"] >= 1 else "") \
                     + (" / " if r["mech"] >= 1 and r["act"] >= args.rich_activities else "") \
                     + (f"활성 {args.rich_activities}건 이상" if r["act"] >= args.rich_activities else "")
            w.writerow({
                "no": i, "ids_code": r["ids_code"], "schedule": r["schedule"], "list": r["list"],
                "drug_class": classify(r["name"]), "input_name": r["name"],
                "pubchem_cid": r["cid"], "inchikey": r["inchikey"], "chembl_id": r["chembl_id"],
                "cas_rn": r["cas"], "chembl_activities": r["act"], "chembl_mechanisms": r["mech"],
                "incb_page": r["incb_page"], "duplicate_schedules": r["duplicate_schedules"],
                "review_note": r["review_note"], "why_included": reason,
            })

    import collections
    cls = collections.Counter(classify(r["name"]) for r in selected)
    print(f"입력: {src.relative_to(ROOT).as_posix()}  ({len(rows)}개 조사됨)")
    print(f"규칙: 활성 >= {args.min_activities} AND (기전 >= 1 OR 활성 >= {args.rich_activities})")
    print(f"선정: {len(selected)}개  ->  {OUT.relative_to(ROOT).as_posix()}\n")
    print("[계열 분포]")
    for k, v in cls.most_common():
        print(f"   {k:16s} {v:>3}개  {'█'*v}")
    if excluded:
        print(f"\n제외 {len(excluded)}개 — 단일 구조가 아님 (혼합물·식물 유래)")
        for r in excluded:
            print(f"   {r['ids_code']} {r['name'][:46]}  (CID {r['cid']} 는 단일 성분이며 전체를 대표하지 않음)")
    flagged = [r for r in selected if r.get("review_note")]
    if flagged:
        print(f"\n⚠ 대조표에 검토 사항이 달린 물질 {len(flagged)}개 — 1:1 매핑으로 쓰기 전 확인 필요")
        for r in flagged:
            print(f"   {r['ids_code']} {r['name'][:28]}: {r['review_note'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
