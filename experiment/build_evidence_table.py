"""수집한 모든 근거를 하나의 근거표로 모은다.

한 행 = 하나의 주장. 규격은 docs/evidence_table_spec.md 를 따른다.

출처별로 어떤 relation 이 되는가
  ChEMBL 활성       binds / inhibits / activates   측정값과 종이 있다
  ChEMBL 기전       inhibits / activates / binds   방향은 action_type 에서
  UniProt           gene_encodes_protein          표적 -> 유전자
  Reactome          participates_in               단백질 -> 경로
  CTD 유전자 상호작용 increases_/decreases_expression, metabolized_by
  CTD 질환          associated_with_disease       marker/mechanism 만
  ClinPGx           annotated_variant / metabolized_by
  물질쌍 공유        proposed_link                 분석자 추론. 점선.

지켜야 하는 것
  - `source_record_id` 가 없으면 행을 쓰지 않는다.
  - 결합만 측정됐으면 `binds` 로 적는다. 억제/활성으로 올려 적지 않는다.
  - 종이 다르면 같은 노드로 합치지 않는다. `species` 에 남긴다.
  - 관측(`db_recorded`)과 추론(`analyst_inferred`)을 섞지 않는다.

실행
  python experiment/build_evidence_table.py
"""
from __future__ import annotations

import csv
import datetime
import re
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RES = ROOT / "experiment" / "results"
# 스냅샷 날짜는 configs/data_snapshot.json 한 곳에서 온다.
# 예전에는 datetime.date.today() 로 입력 파일 이름을 만들었다. 수집일과
# 실행일이 같을 때만 돌아갔고, 하루 지나면 파일을 못 찾았는데 read() 가
# 조용히 [] 를 돌려줘서 0 이 적힌 보고서가 생성됐다. 두 날짜를 분리한다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import snapshot_date, raw_path, read_required, read_optional  # noqa: E402

STAMP = snapshot_date()

# 실행 날짜. 생성 시각 표기에만 쓴다. **입력 파일 이름에 쓰지 않는다.**
RUN_DATE = datetime.date.today()
# 스냅샷 날짜의 ISO 표기. 자료 접근일·파생 행의 accessed 에 쓴다.
# 실행일을 쓰면 다시 돌릴 때마다 산출물이 달라져 재현 대조가 깨진다.
SNAPSHOT_ISO = f"{STAMP[:4]}-{STAMP[4:6]}-{STAMP[6:]}"

FIELDS = ["claim_id", "source_db", "source_record_id", "source_url", "accessed",
          "start_node_type", "start_node_id", "start_node_label",
          "relation", "direction",
          "end_node_type", "end_node_id", "end_node_label",
          "species", "measure", "value", "unit", "assay_id",
          "evidence_type", "evidence_level", "pmid_or_doi", "note"]

# ChEMBL action_type -> (relation, direction)
# 기능 방향이 측정된 것만 inhibits/activates 로 적는다. 나머지는 binds.
ACTION_MAP = {
    "INHIBITOR": ("inhibits", "down"),
    "ANTAGONIST": ("inhibits", "down"),
    "BLOCKER": ("inhibits", "down"),
    "NEGATIVE ALLOSTERIC MODULATOR": ("inhibits", "down"),
    "AGONIST": ("activates", "up"),
    "PARTIAL AGONIST": ("activates", "up"),
    "POSITIVE ALLOSTERIC MODULATOR": ("activates", "up"),
    "POSITIVE MODULATOR": ("activates", "up"),
    "RELEASING AGENT": ("activates", "up"),
    "OPENER": ("activates", "up"),
}

# 종 이름 표기가 DB 마다 다르다.
#   ChEMBL  "Homo sapiens"
#   CTD     "Homo sapiens (Human)"      <- 괄호 주석이 붙는다
# 정규화하지 않으면 같은 종이 두 노드로 갈린다. 실제로 human 6798행과
# "Homo sapiens (Human)" 640행으로 나뉘어 있었다. 규격 3절이 경고하는 동의어 충돌이다.
SPECIES_SHORT = {
    "homo sapiens": "human", "rattus norvegicus": "rat", "mus musculus": "mouse",
    "cavia porcellus": "guinea pig", "bos taurus": "cattle",
    "oryctolagus cuniculus": "rabbit", "danio rerio": "zebrafish",
    "sus scrofa": "pig", "macaca mulatta": "rhesus monkey",
    "canis lupus familiaris": "dog", "gallus gallus": "chicken",
    "xenopus laevis": "frog", "saccharomyces cerevisiae": "yeast",
    "": "unknown",
}


def read(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sp(x: str) -> str:
    """종 이름을 하나의 표기로 맞춘다. 'Homo sapiens (Human)' 같은 괄호 주석을 떼낸다."""
    s = (x or "").strip()
    s = re.sub(r"\s*\(.*?\)\s*$", "", s)      # 뒤에 붙은 괄호 제거
    return SPECIES_SHORT.get(s.lower(), s or "unknown")


def main() -> int:
    chems = read(ROOT / "data" / "chemical_list.csv")
    cid = {c["input_name"]: c["pubchem_cid"] for c in chems}
    ik = {c["input_name"]: c["inchikey"] for c in chems}
    rows: list[dict] = []
    n = 0

    t0 = [time.time()]

    def tick(label: str) -> None:
        now = time.time()
        print(f"   {label:34s} {now - t0[0]:6.1f}s  (누적 {len(rows)}행)", flush=True)
        t0[0] = now

    def add(**kw) -> None:
        nonlocal n
        if not kw.get("source_record_id"):
            return      # 원본 ID 가 없으면 행을 쓰지 않는다 (규격 1절)
        n += 1
        rows.append({k: "" for k in FIELDS} | kw | {"claim_id": f"EV{n:05d}"})

    # --- ChEMBL 활성: 결합만 측정됐으므로 binds ---
    for r in read_required(raw_path("chembl_activities")):
        add(source_db="ChEMBL", source_record_id=f"CHEMBL_ACT:{r['source_record_id']}",
            source_url=r["source_url"], accessed=r["accessed"],
            start_node_type="chemical", start_node_id=f"CID:{cid.get(r['input_name'],'')}",
            start_node_label=r["input_name"],
            relation="binds", direction="unknown",
            end_node_type="protein", end_node_id=f"ChEMBL:{r['target_chembl_id']}",
            end_node_label=r["target_pref_name"],
            species=sp(r["species"]), measure=r["standard_type"],
            value=r["standard_value"], unit=r["standard_units"],
            assay_id=f"CHEMBL_ASSAY:{r['assay_chembl_id']}",
            evidence_type="db_recorded",
            evidence_level="not_reported",
            note=f"pchembl={r['pchembl_value']}; assay_type={r['assay_type']}; "
                 f"결합 측정이므로 기능 방향은 적지 않는다")

    tick("ChEMBL 활성")

    # --- ChEMBL 기전: 방향이 있다 ---
    for r in read_required(raw_path("chembl_mechanisms")):
        rel, dirn = ACTION_MAP.get(r["action_type"], ("binds", "unknown"))
        add(source_db="ChEMBL", source_record_id=f"CHEMBL_MEC:{r['source_record_id']}",
            source_url=r["source_url"], accessed=r["accessed"],
            start_node_type="chemical", start_node_id=f"CID:{cid.get(r['input_name'],'')}",
            start_node_label=r["input_name"],
            relation=rel, direction=dirn,
            end_node_type="protein", end_node_id=f"ChEMBL:{r['target_chembl_id']}",
            end_node_label=r["mechanism_of_action"][:80],
            species="human", evidence_type="db_recorded",
            evidence_level="not_reported", pmid_or_doi=r["mechanism_refs"][:80],
            note=f"action_type={r['action_type'] or '(미기재)'}; 큐레이터 확정 표적, 세기 값 없음")

    tick("ChEMBL 기전")

    # --- UniProt: 표적 -> 유전자 / 단백질 -> 경로 ---
    for r in read_required(raw_path("chembl_targets")):
        if r["is_protein"] != "yes" or not r["uniprot_accession"]:
            continue
        add(source_db="UniProt", source_record_id=f"UNIPROT:{r['uniprot_accession']}",
            source_url=f"https://www.uniprot.org/uniprotkb/{r['uniprot_accession']}",
            accessed=r["accessed"],
            start_node_type="protein", start_node_id=f"ChEMBL:{r['target_chembl_id']}",
            start_node_label=r["target_pref_name"],
            relation="gene_encodes_protein", direction="none",
            end_node_type="gene", end_node_id=f"UniProt:{r['uniprot_accession']}",
            end_node_label=r["gene_symbol"] or r["uniprot_accession"],
            species=sp(r["species"]), evidence_type="db_recorded",
            evidence_level="not_reported",
            note=f"target_type={r['target_type']}; "
                 + ("묶음 표적이라 어느 소단위인지 특정되지 않는다"
                    if r["target_type"] not in ("SINGLE PROTEIN", "PROTEIN COMPLEX")
                    else "표적이 특정됨"))
        for rid in (r["reactome_ids"] or "").split(";"):
            if rid.strip():
                add(source_db="Reactome", source_record_id=f"REACTOME:{rid.strip()}",
                    source_url=f"https://reactome.org/content/detail/{rid.strip()}",
                    accessed=r["accessed"],
                    start_node_type="protein", start_node_id=f"UniProt:{r['uniprot_accession']}",
                    start_node_label=r["gene_symbol"] or r["uniprot_accession"],
                    relation="participates_in", direction="none",
                    end_node_type="pathway", end_node_id=f"Reactome:{rid.strip()}",
                    end_node_label=rid.strip(),
                    species=sp(r["species"]), evidence_type="db_recorded",
                    evidence_level="not_reported", note="UniProt 상호참조 경유")

    tick("UniProt + Reactome")

    # --- CTD 유전자 상호작용 ---
    for r in read_required(raw_path("ctd_gene_ixns")):
        acts = r["interaction_actions"]
        if "metabolic processing" in acts:
            rel, dirn = "metabolized_by", "none"
        elif "increases^expression" in acts:
            rel, dirn = "increases_expression", "up"
        elif "decreases^expression" in acts:
            rel, dirn = "decreases_expression", "down"
        else:
            rel, dirn = "binds", "unknown"
        add(source_db="CTD", source_record_id=f"CTD_IXN:{r['source_record_id']}",
            source_url=r["source_url"], accessed=r["accessed"],
            start_node_type="chemical", start_node_id=f"CID:{cid.get(r['input_name'],'')}",
            start_node_label=r["input_name"],
            relation=rel, direction=dirn,
            end_node_type="gene", end_node_id=f"NCBIGene:{r['gene_id']}",
            end_node_label=r["gene_symbol"],
            species=sp(r["species"]), evidence_type="db_recorded",
            evidence_level="not_reported",
            pmid_or_doi=";".join(f"PMID:{x}" for x in r["pubmed_ids"].split("|")[:3] if x),
            note=f"InteractionActions={acts}; {r['interaction'][:90]}")

    tick("CTD 유전자 상호작용")

    # --- CTD 질환: marker/mechanism 만. therapeutic 은 유해 결과가 아니다 ---
    skipped_th = 0
    for r in read_required(raw_path("ctd_diseases")):
        if r["direct_evidence"] == "therapeutic":
            skipped_th += 1
            continue
        if r["direct_evidence"] != "marker/mechanism":
            continue
        add(source_db="CTD", source_record_id=f"CTD_DIS:{r['source_record_id']}",
            source_url=r["source_url"], accessed=r["accessed"],
            start_node_type="chemical", start_node_id=f"CID:{cid.get(r['input_name'],'')}",
            start_node_label=r["input_name"],
            relation="associated_with_disease", direction="unknown",
            end_node_type="disease", end_node_id=r["disease_id"],
            end_node_label=r["disease_name"],
            species="human", evidence_type="db_recorded", evidence_level="not_reported",
            pmid_or_doi=";".join(f"PMID:{x}" for x in r["pubmed_ids"].split("|")[:3] if x),
            note="DirectEvidence=marker/mechanism. therapeutic 행은 치료 관계이므로 제외했다")

    tick("CTD 질환")

    # --- ClinPGx ---
    for r in read_required(raw_path("clinpgx_annotations")):
        if not r["gene_symbol"]:
            continue
        lvl = r["level_of_evidence"]
        add(source_db="ClinPGx", source_record_id=f"CLINPGX:{r['source_record_id']}",
            source_url=r["source_url"], accessed=r["accessed"],
            start_node_type="chemical", start_node_id=f"CID:{cid.get(r['input_name'],'')}",
            start_node_label=r["input_name"],
            relation="metabolized_by" if r["is_pk"] == "yes" else "annotated_variant",
            direction="none",
            end_node_type="gene", end_node_id=f"Gene:{r['gene_symbol']}",
            end_node_label=r["gene_symbol"],
            species="human", evidence_type="db_recorded",
            # ClinPGx 는 근거 수준을 직접 제공한다. 1A 가 가장 강하다.
            evidence_level={"1A": "high", "1B": "high", "2A": "moderate", "2B": "moderate",
                            "3": "low", "4": "low"}.get(lvl, "not_reported"),
            note=f"ClinPGx level {lvl}; types={r['annotation_types']}; alleles={r['alleles'][:70]}")

    tick("ClinPGx")

    # --- 분석자 추론: 물질쌍 공유. 반드시 analyst_inferred ---
    for r in read(RES / "pair_scores.csv"):
        if r["scope"] != "human_only":
            continue
        for kind, cnt, lst in (("target_gene", r["shared_genes_specific"], r["shared_specific_list"]),
                               ("pk_gene", r["shared_pk"], r["shared_pk_list"]),
                               ("adverse_outcome", r["shared_adverse_outcomes"], r["shared_ao_list"])):
            if not int(cnt or 0):
                continue
            add(source_db="(this analysis)",
                source_record_id=f"PAIR:{r['substance_a']}|{r['substance_b']}|{kind}",
                source_url="experiment/results/pair_scores.csv", accessed=SNAPSHOT_ISO,
                start_node_type="chemical", start_node_id=f"CID:{cid.get(r['substance_a'],'')}",
                start_node_label=r["substance_a"],
                relation="proposed_link", direction="none",
                end_node_type="chemical", end_node_id=f"CID:{cid.get(r['substance_b'],'')}",
                end_node_label=r["substance_b"],
                species="human", measure=f"shared_{kind}", value=cnt,
                evidence_type="analyst_inferred", evidence_level="not_reported",
                note=f"공유 노드: {lst[:110]} — 상호작용 가능성의 지표이며 상승독성의 증거가 아니다")

    tick("분석자 추론(물질쌍)")

    RES.mkdir(parents=True, exist_ok=True)
    out = RES / "evidence_table.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    import collections
    print(f"근거표 {len(rows)}행  ->  {out.relative_to(ROOT).as_posix()}\n")
    print("[출처별]")
    for k, v in collections.Counter(r["source_db"] for r in rows).most_common():
        print(f"   {k:18s} {v:>6}행")
    print("\n[관계 유형별]")
    for k, v in collections.Counter(r["relation"] for r in rows).most_common():
        print(f"   {k:24s} {v:>6}행")
    print("\n[관측 vs 추론]")
    for k, v in collections.Counter(r["evidence_type"] for r in rows).most_common():
        print(f"   {k:20s} {v:>6}행")
    print("\n[근거 수준이 기록된 행]")
    for k, v in collections.Counter(r["evidence_level"] for r in rows).most_common():
        print(f"   {k:16s} {v:>6}행")
    print("\n[종]")
    for k, v in collections.Counter(r["species"] for r in rows).most_common(6):
        print(f"   {k:14s} {v:>6}행")
    print(f"\n치료 목적(therapeutic)이라 제외한 CTD 질환 행: {skipped_th}")
    missing = [r for r in rows if not r["source_url"] or not r["accessed"]]
    print(f"필수 열이 빈 행: {len(missing)}  (0이어야 한다)")
    # 정규화가 안 된 종 표기가 남아 있으면 알린다
    raw_like = sorted({r["species"] for r in rows
                       if " " in r["species"] and r["species"] not in
                       ("guinea pig", "rhesus monkey", "unknown")})
    print(f"정규화되지 않은 종 표기: {raw_like if raw_like else '없음'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
