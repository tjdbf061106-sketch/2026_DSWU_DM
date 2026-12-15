"""CTD 에서 물질-유전자 상호작용과 물질-질환 연관을 받는다.

왜 대량 파일을 받는가 (처음엔 받지 않기로 했던 것)
  CTD 의 배치 쿼리(`tools/batchQuery.go`)는 `format=csv&action=Download` 를 붙여도
  HTTP 302 로 홈페이지 HTML 을 돌려준다. 프로그램으로 쓸 수 있는 경로가 아니다.
  대신 공개 대량 파일을 받는다. 크기가 합리적이기 때문이다.
    CTD_curated_chemicals_diseases.tsv.gz   2.3 MB
    CTD_chem_gene_ixns.tsv.gz              41.7 MB
    CTD_chemicals.tsv.gz                   10.0 MB
  압축을 풀어 디스크에 쓰지 않고 스트리밍하며 우리 물질만 걸러낸다.

ChEMBL 이 못 준 것을 여기서 받는다
  ChEMBL 은 "X 가 Y 에 작용한다"만 기록한다. CTD 의 InteractionActions 에는
  방향과 종류가 들어 있다 — 예: "CYP3A4 protein results in increased metabolism of
  Midazolam". 이것이 약동학 층에 필요한 관계다.

식별자 연결
  1순위 CAS  2순위 이름(별칭 포함)
  CTD_chemicals.tsv.gz 에 InChIKey 열이 있어 처음엔 그것을 1순위로 썼으나,
  179,669행 전부 비어 있어 매칭이 0건이었다. 열이 있다고 값이 있는 것은 아니다.
  매칭 실패는 '자료 없음'이 아니라 '매칭 실패'로 따로 기록한다.

  주의: ChemicalID 형식이 파일마다 다르다.
    CTD_chemicals.tsv.gz        MESH:D003975   <- 접두사 있음
    CTD_chem_gene_ixns.tsv.gz   D003975        <- 접두사 없음
  접두사를 떼지 않으면 조인이 전부 실패해 0행이 나온다 (실제로 겪었다).

출력
  data/raw/ctd_chemical_map_<날짜>.csv    물질 -> MeSH ID (실패 포함)
  data/raw/ctd_gene_ixns_<날짜>.csv       물질-유전자 상호작용 (사람)
  data/raw/ctd_diseases_<날짜>.csv        물질-질환 연관 (curated)

실행
  python scripts/07_fetch_ctd.py
"""
from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CACHE = ROOT / ".cache" / "ctd"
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

BASE = "https://ctdbase.org/reports"
UA = "Mozilla/5.0 (DSWU data-mining course project; contact via repository)"
# CTD 가 쓰는 이름이 INCB 표기와 다른 물질. 이름으로 찾아서 확인한 뒤 적었다.
#   MDMA       -> MeSH D018817 "N-Methyl-3,4-methylenedioxyamphetamine" (CAS 42542-10-9)
#   AMINEPTINE -> MeSH C011597 "amineptin" (CAS 없음)
# CTD 의 InChIKey 열은 179,669행 전부 비어 있어 구조 기반 매칭을 쓸 수 없다.
CTD_NAME_ALIASES = {
    "MDMA": "n-methyl-3,4-methylenedioxyamphetamine",
    "AMINEPTINE": "amineptin",
}

FILES = {
    "chemicals": "CTD_chemicals.tsv.gz",
    "gene_ixns": "CTD_chem_gene_ixns.tsv.gz",
    "diseases": "CTD_curated_chemicals_diseases.tsv.gz",
}


def download(name: str, refresh: bool) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / FILES[name]
    if dest.exists() and not refresh:
        print(f"  {dest.name}  (캐시 {dest.stat().st_size/1048576:.1f} MB)")
        return dest
    url = f"{BASE}/{FILES[name]}"
    print(f"  내려받기 {url}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=900) as r, dest.open("wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    print(f"  {dest.name}  ({dest.stat().st_size/1048576:.1f} MB)")
    return dest


def rows(path: Path):
    """CTD 대량 파일을 한 줄씩 읽는다. '#' 로 시작하는 마지막 줄이 헤더다."""
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                cand = line.lstrip("# ").rstrip("\n").split("\t")
                if len(cand) > 1:
                    header = cand
                continue
            if header is None:
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) == len(header):
                yield dict(zip(header, parts))


def main() -> int:
    ap = argparse.ArgumentParser(description="CTD 대량 파일에서 대상 물질만 추출")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    with (ROOT / "data" / "chemical_list.csv").open(encoding="utf-8-sig", newline="") as f:
        chems = list(csv.DictReader(f))
    by_ik = {c["inchikey"].strip(): c for c in chems if c["inchikey"].strip()}
    by_cas = {c["cas_rn"].strip(): c for c in chems if c["cas_rn"].strip()}
    by_name = {c["input_name"].strip().lower(): c for c in chems}
    for k, v in CTD_NAME_ALIASES.items():
        if (c := by_name.get(k.lower())) is not None:
            by_name[v] = c
    print(f"대상 물질 {len(chems)}개 "
          f"(InChIKey 보유 {len(by_ik)}개 · CAS 보유 {len(by_cas)}개)\n")

    print("[1] CTD 파일 준비")
    p_chem = download("chemicals", args.refresh)
    p_ixn = download("gene_ixns", args.refresh)
    p_dis = download("diseases", args.refresh)

    print("\n[2] 물질 -> MeSH ID 매칭")
    mesh: dict[str, dict] = {}       # MeSH ID -> 우리 물질 행
    map_rows = []
    hit_by = {}
    for r in rows(p_chem):
        # 접두사를 떼어 다른 CTD 파일과 형식을 맞춘다
        cid = (r.get("ChemicalID") or "").replace("MESH:", "").strip()
        ik = (r.get("InChIKey") or "").strip()
        cas = (r.get("CasRN") or "").strip()
        nm = (r.get("ChemicalName") or "").strip().lower()
        c, how = None, ""
        if ik and ik in by_ik:
            c, how = by_ik[ik], "InChIKey"
        elif cas and cas in by_cas:
            c, how = by_cas[cas], "CAS"
        elif nm in by_name:
            c, how = by_name[nm], "이름"
        if c is not None and c["input_name"] not in hit_by:
            mesh[cid] = c
            hit_by[c["input_name"]] = (cid, r.get("ChemicalName", ""), how)
    for c in chems:
        cid, nm, how = hit_by.get(c["input_name"], ("", "", ""))
        map_rows.append({
            "ids_code": c["ids_code"], "input_name": c["input_name"],
            "drug_class": c["drug_class"], "cas_rn": c["cas_rn"],
            "inchikey": c["inchikey"],
            "ctd_chemical_id": cid, "ctd_chemical_name": nm, "matched_by": how,
            "status": "matched" if cid else "not_found_in_ctd",
            "accessed": TODAY.isoformat()})
    import collections as _c
    print(f"  매칭 {len(hit_by)} / {len(chems)}  "
          f"{dict(_c.Counter(v[2] for v in hit_by.values()))}")

    print("\n[3] 물질-유전자 상호작용 추출 (사람만)")
    ixn_rows = []
    for r in rows(p_ixn):
        c = mesh.get(r.get("ChemicalID", ""))
        if c is None or r.get("OrganismID") != "9606":
            continue
        ixn_rows.append({
            "ids_code": c["ids_code"], "input_name": c["input_name"],
            "drug_class": c["drug_class"], "ctd_chemical_id": r["ChemicalID"],
            "gene_symbol": r.get("GeneSymbol", ""), "gene_id": r.get("GeneID", ""),
            "species": r.get("Organism", ""), "tax_id": r.get("OrganismID", ""),
            "interaction": (r.get("Interaction") or "")[:300],
            "interaction_actions": r.get("InteractionActions", ""),
            "pubmed_ids": (r.get("PubMedIDs") or "")[:200],
            "source_record_id": f"{r['ChemicalID']}|{r.get('GeneID','')}",
            "source_url": f"https://ctdbase.org/detail.go?type=chem&acc={r['ChemicalID']}&view=gene",
            "accessed": TODAY.isoformat(), "evidence_type": "db_recorded"})
    print(f"  {len(ixn_rows)}행")

    print("\n[4] 물질-질환 연관 추출 (curated)")
    dis_rows = []
    for r in rows(p_dis):
        c = mesh.get(r.get("ChemicalID", ""))
        if c is None:
            continue
        dis_rows.append({
            "ids_code": c["ids_code"], "input_name": c["input_name"],
            "drug_class": c["drug_class"], "ctd_chemical_id": r["ChemicalID"],
            "disease_name": r.get("DiseaseName", ""), "disease_id": r.get("DiseaseID", ""),
            "direct_evidence": r.get("DirectEvidence", ""),
            "inference_gene_symbol": r.get("InferenceGeneSymbol", ""),
            "inference_score": r.get("InferenceScore", ""),
            "pubmed_ids": (r.get("PubMedIDs") or "")[:200],
            "source_record_id": f"{r['ChemicalID']}|{r.get('DiseaseID','')}",
            "source_url": f"https://ctdbase.org/detail.go?type=chem&acc={r['ChemicalID']}&view=disease",
            "accessed": TODAY.isoformat(),
            # DirectEvidence 가 있으면 문헌이 직접 보고한 것, 없으면 CTD 가 유전자로 추론한 것
            "evidence_type": "db_recorded" if r.get("DirectEvidence") else "db_inferred"})
    print(f"  {len(dis_rows)}행")

    RAW.mkdir(parents=True, exist_ok=True)
    outs = []
    for path, data, q, note in (
        (RAW / f"ctd_chemical_map_{STAMP}.csv", map_rows, "CAS 번호로 매칭, 실패 시 이름",
         "매칭 실패와 '자료 없음'을 구분해 기록한다."),
        (RAW / f"ctd_gene_ixns_{STAMP}.csv", ixn_rows, "OrganismID=9606 (사람)",
         "InteractionActions 에 방향과 종류가 있다 (increases metabolism 등). "
         "ChEMBL 이 기록하지 않는 대사 방향을 여기서 얻는다."),
        (RAW / f"ctd_diseases_{STAMP}.csv", dis_rows, "curated 파일 전체에서 대상 물질만",
         "DirectEvidence 가 있으면 문헌이 직접 보고한 것(db_recorded), "
         "없으면 CTD 가 유전자를 통해 추론한 것(db_inferred). 섞어 쓰면 안 된다."),
    ):
        if not data:
            continue
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
        outs.append((path, q, note))

    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or []
        used = {r["entry_id"] for r in rd}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        for path, q, note in outs:
            data = path.read_bytes()
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            w.writerow({k: "" for k in fields} | {
                "entry_id": f"SRC{seq:03d}", "db_name": "CTD (Comparative Toxicogenomics Database)",
                "question": "대상 물질이 어떤 유전자·질환과 연관되는가?",
                "access_method": "공개 대량 파일 (배치 쿼리가 302 로 막힘)",
                "endpoint_or_url": f"{BASE}/", "query_or_filter": q,
                "accessed": TODAY.isoformat(), "db_version": "latest",
                "output_file": path.relative_to(ROOT).as_posix(),
                "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
                "id_type": "CAS -> MeSH ChemicalID -> GeneSymbol / DiseaseID",
                "script": "scripts/07_fetch_ctd.py",
                "sha256": hashlib.sha256(data).hexdigest(),
                "license": "CTD 이용 약관 (학술 이용 허용, 재배포 제한)",
                "citable": "yes", "redistributable": "no", "notes": note})

    miss = [r for r in map_rows if r["status"] != "matched"]
    print(f"\n[결과]")
    print(f"  매칭 {len(hit_by)}/{len(chems)} · 유전자 상호작용 {len(ixn_rows)}행 · 질환 연관 {len(dis_rows)}행")
    if miss:
        print(f"\n  CTD 에서 찾지 못한 물질 {len(miss)}개:")
        for r in miss:
            print(f"    {r['input_name'][:24]:24s} CAS={r['cas_rn'] or '(없음)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
