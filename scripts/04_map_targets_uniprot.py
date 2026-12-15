"""ChEMBL 표적을 UniProt 단백질과 유전자로 잇는다.

왜 ChEMBL API 를 쓰지 않는가
  ChEMBL 의 /target 엔드포인트가 2026-12-15 현재 HTTP 500 을 반환한다(70초 지연 후).
  대신 EBI 가 FTP 로 제공하는 chembl_uniprot_mapping.txt 를 쓴다.
  같은 기관의 같은 데이터이고, 179개 표적 중 164개(92%)를 3.8초에 해결한다.
  API 가 복구돼도 이 경로가 더 빠르고 안정적이므로 계속 쓴다.

매핑되지 않는 15개의 정체
  Rattus norvegicus, Mus musculus, HEK293, Lymphoblastoid cell, Aorta,
  Unchecked, ADMET, Monoclonal antibody 2E2 ...
  전부 단백질이 아니다. 종·세포주·조직·미배정 항목이다.
  따라서 "UniProt 매핑이 없으면 단백질 노드로 쓰지 않는다" 가 원칙이 된다.
  이름으로 거르는 것보다 낫다. 목록을 손으로 관리하지 않아도 되고 근거가 데이터에 있다.

단백질 복합체는 소단위로 푼다
  GABA-A receptor; alpha-1/beta-2/gamma-2 (CHEMBL2095167)
    -> P14867 GABRA1 + P47870 GABRB2 + P18507 GABRG2
  복합체를 노드 하나로 두면 어느 소단위를 공유하는지 알 수 없다.
  소단위로 풀어야 서로 다른 복합체끼리도 공통 노드를 찾을 수 있다.

출력
  data/raw/chembl_targets_<날짜>.csv      표적 -> UniProt -> 유전자
  data/raw/uniprot_proteins_<날짜>.csv    단백질 상세 (유전자명·종·Reactome 경로)

실행
  python scripts/04_map_targets_uniprot.py
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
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
CACHE = ROOT / ".cache" / "ebi_ftp"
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

MAP_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/chembl_uniprot_mapping.txt"
MAP_FILE = CACHE / "chembl_uniprot_mapping.txt"
UNIPROT = "https://rest.uniprot.org/uniprotkb/stream"
UA = "Mozilla/5.0 (DSWU data-mining course project; contact via repository)"
FIELDS = ("accession,id,protein_name,gene_primary,gene_names,organism_name,organism_id,"
          "xref_reactome,length,cc_function")


def fetch(url: str, timeout: int = 180) -> bytes:
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"내려받기 실패: {url} ({last})")


def load_mapping(refresh: bool) -> tuple[dict[str, list[tuple[str, str, str]]], str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    if refresh or not MAP_FILE.exists():
        print(f"매핑 파일 내려받기: {MAP_URL}")
        MAP_FILE.write_bytes(fetch(MAP_URL))
    text = MAP_FILE.read_text(encoding="utf-8")
    version = ""
    mapping: dict[str, list[tuple[str, str, str]]] = {}
    for line in text.splitlines():
        if line.startswith("#"):
            version = version or line.lstrip("# ").strip()
            continue
        p = line.split("\t")
        if len(p) >= 4:
            mapping.setdefault(p[1], []).append((p[0], p[2], p[3]))
    print(f"  {MAP_FILE.name}: 표적 {len(mapping)}개  [{version}]")
    return mapping, version


def fetch_uniprot(accessions: list[str]) -> list[dict]:
    """UniProt 에서 단백질 상세를 받는다. 100개씩 묶어 TSV 로 받는다."""
    rows: list[dict] = []
    for n in range(0, len(accessions), 100):
        chunk = accessions[n:n + 100]
        q = " OR ".join(f"accession:{a}" for a in chunk)
        url = f"{UNIPROT}?" + urllib.parse.urlencode(
            {"query": q, "fields": FIELDS, "format": "tsv"})
        text = fetch(url).decode("utf-8")
        reader = csv.DictReader(text.splitlines(), delimiter="\t")
        rows.extend(reader)
        print(f"  {min(n + 100, len(accessions))}/{len(accessions)}")
        time.sleep(0.3)
    return rows


def append_manifest(entries: list[dict]) -> None:
    with MANIFEST.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        used = {r["entry_id"] for r in reader}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        for e in entries:
            while f"SRC{seq:03d}" in used:
                seq += 1
            used.add(f"SRC{seq:03d}")
            w.writerow({k: "" for k in fieldnames} | e | {"entry_id": f"SRC{seq:03d}"})
    print(f"  data/sources_manifest.csv 에 {len(entries)}행 기록")


def main() -> int:
    ap = argparse.ArgumentParser(description="ChEMBL 표적 -> UniProt -> 유전자")
    ap.add_argument("--refresh", action="store_true", help="매핑 파일을 다시 내려받는다")
    args = ap.parse_args()

    acts = RAW / f"chembl_activities_{STAMP}.csv"
    mechs = RAW / f"chembl_mechanisms_{STAMP}.csv"
    if not acts.exists():
        print(f"{acts.name} 가 없습니다. 먼저 scripts/03_fetch_chembl_targets.py 를 실행하세요.")
        return 1
    rows = []
    for p in (acts, mechs):
        if p.exists():
            with p.open(encoding="utf-8-sig", newline="") as f:
                rows += list(csv.DictReader(f))
    names = {}
    for r in rows:
        if r.get("target_pref_name"):
            names.setdefault(r["target_chembl_id"], r["target_pref_name"])
    targets = sorted({r["target_chembl_id"] for r in rows if r.get("target_chembl_id")})
    print(f"수집 자료에 등장한 표적 {len(targets)}개\n")

    mapping, version = load_mapping(args.refresh)
    mapped = [t for t in targets if t in mapping]
    unmapped = [t for t in targets if t not in mapping]
    print(f"  매핑됨 {len(mapped)}개 / 미매핑 {len(unmapped)}개\n")

    accessions = sorted({a for t in mapped for a, _, _ in mapping[t]})
    print(f"고유 UniProt accession {len(accessions)}개의 상세를 받습니다")
    prot_rows = fetch_uniprot(accessions)
    prot = {r["Entry"]: r for r in prot_rows}

    tgt_rows = []
    for t in targets:
        if t not in mapping:
            tgt_rows.append({
                "target_chembl_id": t, "target_pref_name": names.get(t, ""),
                "target_type": "", "uniprot_accession": "", "gene_symbol": "",
                "protein_name": "", "species": "", "tax_id": "",
                "reactome_ids": "", "is_protein": "no",
                "exclusion_reason": "UniProt 매핑 없음 — 종·세포주·조직·미배정 항목이며 단백질이 아님",
                "source_url": MAP_URL, "accessed": TODAY.isoformat()})
            continue
        for acc, desc, ttype in mapping[t]:
            p = prot.get(acc, {})
            tgt_rows.append({
                "target_chembl_id": t, "target_pref_name": names.get(t, desc),
                "target_type": ttype, "uniprot_accession": acc,
                "gene_symbol": p.get("Gene Names (primary)", ""),
                "protein_name": p.get("Protein names", "")[:200],
                "species": p.get("Organism", ""), "tax_id": p.get("Organism (ID)", ""),
                "reactome_ids": p.get("Reactome", "").rstrip(";"),
                "is_protein": "yes", "exclusion_reason": "",
                "source_url": MAP_URL, "accessed": TODAY.isoformat()})

    RAW.mkdir(parents=True, exist_ok=True)
    p_t = RAW / f"chembl_targets_{STAMP}.csv"
    p_u = RAW / f"uniprot_proteins_{STAMP}.csv"
    with p_t.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(tgt_rows[0].keys()))
        w.writeheader()
        w.writerows(tgt_rows)
    with p_u.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(prot_rows[0].keys()))
        w.writeheader()
        w.writerows(prot_rows)

    def entry(path: Path, db: str, question: str, url: str, query: str,
              idt: str, lic: str, notes: str) -> dict:
        data = path.read_bytes()
        return {"db_name": db, "question": question, "access_method": "HTTPS 파일/REST",
                "endpoint_or_url": url, "query_or_filter": query,
                "accessed": TODAY.isoformat(), "db_version": version or "latest",
                "output_file": path.relative_to(ROOT).as_posix(),
                "record_count": max(0, data.decode("utf-8-sig").count("\n") - 1),
                "id_type": idt, "script": "scripts/04_map_targets_uniprot.py",
                "sha256": hashlib.sha256(data).hexdigest(), "license": lic,
                "citable": "yes", "redistributable": "yes", "notes": notes}

    append_manifest([
        entry(p_t, "ChEMBL + UniProt", "각 ChEMBL 표적은 어떤 단백질·유전자인가?", MAP_URL,
              "수집 자료에 등장한 표적 전체", "ChEMBL target ID -> UniProt -> 유전자 기호",
              "ChEMBL: CC BY-SA 3.0 / UniProt: CC BY 4.0",
              "ChEMBL /target API 가 HTTP 500 이어서 EBI FTP 매핑 파일로 우회. "
              "단백질 복합체는 소단위로 풀었다. UniProt 매핑이 없는 항목은 단백질이 아니므로 제외 사유를 기록."),
        entry(p_u, "UniProt", "각 단백질의 유전자 기호·종·참여 경로는?",
              "https://rest.uniprot.org/uniprotkb/stream",
              f"accession 묶음 조회, fields={FIELDS}", "UniProt accession",
              "CC BY 4.0", "Reactome 경로 ID 를 함께 받아 경로 층 연결에 쓴다."),
    ])

    genes = {r["gene_symbol"] for r in tgt_rows if r["gene_symbol"]}
    human = {r["gene_symbol"] for r in tgt_rows
             if r["gene_symbol"] and r["species"].startswith("Homo sapiens")}
    react = {x for r in tgt_rows for x in r["reactome_ids"].split(";") if x}
    print(f"\n[결과]")
    print(f"  표적-단백질 연결 {len(tgt_rows):>5}행  ->  {p_t.relative_to(ROOT).as_posix()}")
    print(f"  단백질 상세      {len(prot_rows):>5}행  ->  {p_u.relative_to(ROOT).as_posix()}")
    print(f"  고유 유전자 {len(genes)}개 (사람 {len(human)}개) / Reactome 경로 {len(react)}개")
    if unmapped:
        print(f"\n단백질이 아니라 제외한 표적 {len(unmapped)}개:")
        for t in unmapped:
            print(f"   {t:16s} {names.get(t, '(이름 없음)')[:48]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
