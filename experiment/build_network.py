"""수집한 자료를 네트워크로 바꾸고 물질쌍의 공통 노드를 센다.

노드와 간선
  물질(substance) --[표적한다]--> 단백질(protein) --[속한다]--> 유전자(gene)
  단백질 --[참여]--> 경로(pathway, Reactome)

간선의 종류를 반드시 구분한다 (지침서의 '관측 vs 추론')
  db_recorded_quantitative : 측정값이 있는 활성 (pchembl >= 6)        -> 실선
  db_recorded_qualitative  : 작용기전 기록. 표적은 확정이나 세기 없음   -> 실선
  analyst_inferred         : 두 물질이 노드를 공유한다는 '연결'         -> 점선
                             이것은 DB 에 기록된 사실이 아니라 분석자가 센 것이다

물질쌍 점수
  공통 노드 수를 세되, 무엇을 공유하는지에 따라 나눠서 센다.
    shared_targets   같은 표적 단백질
    shared_genes     같은 유전자
    shared_pathways  같은 Reactome 경로
    shared_pk        약물대사·수송 단백질 (CYP/ABC) — 표적 공유가 아니라 '제거 간섭'
                     ※ ChEMBL 자료만으로는 0쌍이다. 사유는 아래와 network_summary.md 참조.
  합산 점수를 만들지 않는다. 가중치를 정당화할 근거가 없기 때문이다.

출력
  experiment/results/nodes.csv
  experiment/results/edges.csv
  experiment/results/pair_scores.csv
  experiment/results/network_summary.md

실행
  python experiment/build_network.py
"""
from __future__ import annotations

import csv
import datetime
import itertools
import re
import sys
from collections import defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "experiment" / "results"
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

PCHEMBL_MIN = 6.0          # 1 uM 이하. docs/analysis_decisions.md 참조
ASSAY_KEEP = {"B", "F"}    # 결합·기능. A(약동학)·T(독성)은 표적 결합이 아니다
PRIMARY_SPECIES = "Homo sapiens"

# 대상 AO. docs/analysis_decisions.md 참조.
AO_PATTERN = re.compile(r"respirat|apnea|apnoea|hypoventil|asphyx", re.I)
# 정신질환·인지 결과. build_s10_analysis.py 가 이것을 가져다 쓴다.
# 두 곳에 각자 적어 두면 한쪽만 고쳐져 두 분석의 모집단이 달라진다.
PSY_PATTERN = re.compile(r"depress|anxiet|psychos|psychot|schizo|bipolar|mood|suicid|"
                         r"substance.related|substance.withdraw|drug.*depend|addict|"
                         r"cogniti|memory|amnesia|delirium|hallucin|sleep|insomnia", re.I)

# CTD 의 DirectEvidence 는 두 가지다. 반드시 분리한다.
#   marker/mechanism : 물질이 그 질환의 표지자이거나 기전에 관여한다 -> 유해 결과
#   therapeutic      : 물질이 그 질환의 치료에 쓰인다                -> 유해 결과가 아니다
# 섞으면 "펜타닐이 무호흡을 유발한다"와 "치료한다"가 같은 근거가 된다.
# 실제로 FENTANYL+Apnea, DIAZEPAM+Respiratory Insufficiency 등 5행이 therapeutic 이다.
AO_EVIDENCE = "marker/mechanism"

# 약물대사·수송 단백질. 표적 공유와 다른 종류의 상호작용이라 따로 센다.
#
# 주의: SLC 계열을 통째로 넣으면 안 된다. SLC6A2/3/4 는 노르에피네프린·도파민·세로토닌
# 수송체로 자극제의 **약리 표적**이지 약물 제거 경로가 아니다. 통째로 넣었다가
# "COCAINE + MDMA 는 약동학 간섭" 이라는 틀린 결과가 나왔다.
# 약물 배출·흡수에 관여하는 것은 SLCO(OATP) 와 SLC22A(OAT/OCT) 뿐이므로 그것만 지정한다.
# 주의 2: `CYP[0-9]` 뒤에 `$` 를 붙이면 "CYP3A4" 가 걸리지 않는다. CYP3 까지만 맞고
# 문자열이 안 끝나기 때문이다. 이 실수로 PK 쌍이 0개로 나왔다. 뒤를 열어 둬야 한다.
PK_PATTERN = re.compile(
    r"^(CYP\d+[A-Z]*\d*|ABC[B-G]\d+|UGT\d+[A-Z]*\d*|SLCO\d+[A-Z]*\d*|SLC22A\d+|NR1I\d+)$", re.I)

# PubChem 대량 스크리닝(qHTS) 유래 측정.
# 수천 개 화합물을 한 번에 거는 방식이라 pchembl 이 6을 넘어도 약리학적 표적 관계가 아니다.
# 예) LMNA(Prelamin-A/C) "qHTS Assay for Modulators of Lamin A Splicing" 에서 벤조디아제핀과
#     기타 진정제가 함께 걸려, 이들이 LMNA 를 '공유 표적'으로 갖는 것처럼 보였다.
#     라민 A 는 핵막 단백질이고 이 물질들의 약리 표적이 아니다.
# 버리지 않고 간선에 표시만 해서 주 분석에서 제외한다.
HTS_PREFIX = "PUBCHEM_BIOASSAY"

# ---------------------------------------------------------------------------
# ChEMBL 로 약동학(PK) 층을 만들 수 없음 — 확인된 사실
#
# PK 단백질(CYP/ABC/SLC22/NR1I) 대상 활성은 전체 1,811건 중 31건뿐이고,
#   assay_type  A(약동학) 24건 / B 4건 / F 3건   <- 24건이 B,F 필터에 걸린다
#   세기        대부분 pchembl < 6 (약함)
# 두 물질이 같은 PK 단백질을 의미 있는 세기로 공유하는 경우가 하나도 없다.
#
# 더 근본적인 문제: ChEMBL 활성 자료는 "X 가 Y 에 작용한다"를 기록하지
# "Y 가 X 를 대사한다"를 기록하지 않는다.
# 예) MIDAZOLAM 의 "CYP3A4 억제" pchembl 7.1~7.3 은 미다졸람이 CYP3A4 의
#     표준 기질(probe substrate)이라서 생긴 측정이다. 약리학적으로 중요한 사실은
#     "미다졸람이 CYP3A4 에 의해 대사된다" 인데 그 방향이 자료에 없다.
#     이것을 '공유 PK 표적'으로 세면 방향을 뒤집은 주장이 된다.
#
# 따라서 PK 층은 기질/억제제/유도제 관계를 직접 기록하는 DB 에서 가져온다.
# -> scripts/06_fetch_clinpgx_pk.py (ClinPGx 의 Metabolism/PK 주석)
# 계산 코드는 남겨 둔다. 다른 DB 를 붙이면 그대로 동작한다.
# ---------------------------------------------------------------------------

# 표적의 구체성. 공통 노드를 셀 때 이 구분이 없으면 순위가 무의미해진다.
#   SINGLE PROTEIN / PROTEIN COMPLEX : 어느 단백질인지 특정됨
#   PROTEIN COMPLEX GROUP / PROTEIN FAMILY / SELECTIVITY GROUP : 묶음. 어느 것인지 모름
# 예) 기전 기록의 "GABA-A receptor; anion channel" 은 COMPLEX GROUP 이라 소단위 16개로
#     한꺼번에 풀린다. 이대로 세면 GABA-A 에 작용하는 물질은 전부 16~17개 유전자를
#     공유하는 것으로 나와 동점이 되고, 어느 소단위를 실제로 공유하는지 알 수 없다.
#     "GABA-A 에 작용한다"는 기록에서 "GABRA1 을 공유한다"를 끌어내는 것은 DB 기록이 아니라
#     분석자의 추론이다. 따라서 따로 센다.
SPECIFIC_TYPES = {"SINGLE PROTEIN", "PROTEIN COMPLEX"}


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    chems = read(ROOT / "data" / "chemical_list.csv")
    acts = read_required(raw_path("chembl_activities"))
    mechs = read_required(raw_path("chembl_mechanisms"))
    tmap = read_required(raw_path("chembl_targets"))
    if not (chems and acts and tmap):
        print("입력 파일이 없습니다. scripts/03, 04 를 먼저 실행하세요.")
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    cls = {c["input_name"]: c["drug_class"] for c in chems}
    sched = {c["input_name"]: c["schedule"] for c in chems}

    # 표적 -> 단백질 (단백질이 아닌 표적은 여기서 자동으로 빠진다)
    t2p: dict[str, list[dict]] = defaultdict(list)
    prot: dict[str, dict] = {}
    for r in tmap:
        if r["is_protein"] != "yes" or not r["uniprot_accession"]:
            continue
        r["is_specific"] = "yes" if r["target_type"] in SPECIFIC_TYPES else "no"
        t2p[r["target_chembl_id"]].append(r)
        prot[r["uniprot_accession"]] = r

    edges: list[dict] = []
    dropped = defaultdict(int)

    # --- 간선 1: 측정값이 있는 활성 ---
    for a in acts:
        if a["assay_type"] not in ASSAY_KEEP:
            dropped["assay_type 가 결합·기능이 아님"] += 1
            continue
        try:
            pc = float(a["pchembl_value"])
        except (TypeError, ValueError):
            dropped["pchembl 값 없음"] += 1
            continue
        if pc < PCHEMBL_MIN:
            dropped[f"pchembl < {PCHEMBL_MIN} (약한 비특이 결합)"] += 1
            continue
        if (a.get("assay_description") or "").startswith(HTS_PREFIX):
            dropped["대량 스크리닝(qHTS) 유래 — 약리 표적 관계가 아님"] += 1
            continue
        comps = t2p.get(a["target_chembl_id"])
        if not comps:
            dropped["표적이 단백질이 아님 (UniProt 매핑 없음)"] += 1
            continue
        for p in comps:
            edges.append({
                "source": a["input_name"], "source_type": "substance",
                "target": p["uniprot_accession"], "target_type": "protein",
                "relation": "binds", "evidence_type": "db_recorded_quantitative",
                "line_style": "solid", "value": a["pchembl_value"],
                "value_meaning": f"pchembl ({a['standard_type']} {a['standard_value']} {a['standard_units']})",
                "assay_species": a["species"], "protein_species": p["species"],
                "target_specificity": p["is_specific"], "target_type_raw": p["target_type"], "gene_symbol": p["gene_symbol"], "target_chembl_id": a["target_chembl_id"],
                "source_record_id": a["source_record_id"], "source_db": "ChEMBL",
                "source_url": a["source_url"], "accessed": a["accessed"],
            })

    # --- 간선 2: 작용기전 (세기는 없고 방향은 있다) ---
    for m in mechs:
        comps = t2p.get(m["target_chembl_id"])
        if not comps:
            dropped["기전 표적이 단백질이 아님"] += 1
            continue
        for p in comps:
            edges.append({
                "source": m["input_name"], "source_type": "substance",
                "target": p["uniprot_accession"], "target_type": "protein",
                "relation": (m["action_type"] or "UNKNOWN").lower(),
                "evidence_type": "db_recorded_qualitative", "line_style": "solid",
                "value": "", "value_meaning": m["mechanism_of_action"],
                "assay_species": "", "protein_species": p["species"],
                "target_specificity": p["is_specific"], "target_type_raw": p["target_type"], "gene_symbol": p["gene_symbol"], "target_chembl_id": m["target_chembl_id"],
                "source_record_id": m["source_record_id"], "source_db": "ChEMBL",
                "source_url": m["source_url"], "accessed": m["accessed"],
            })

    # --- 간선 3: 단백질 -> 경로 ---
    for acc, p in prot.items():
        for rid in (p["reactome_ids"] or "").split(";"):
            if rid.strip():
                edges.append({
                    "source": acc, "source_type": "protein",
                    "target": rid.strip(), "target_type": "pathway",
                    "relation": "participates_in", "evidence_type": "db_recorded_qualitative",
                    "line_style": "solid", "value": "", "value_meaning": "",
                    "assay_species": "", "protein_species": p["species"],
                    "gene_symbol": p["gene_symbol"], "target_chembl_id": "",
                    "source_record_id": rid.strip(), "source_db": "Reactome (UniProt 경유)",
                    "source_url": f"https://reactome.org/content/detail/{rid.strip()}",
                    "accessed": p["accessed"],
                })

    # --- 간선 4: 약동학(PK). ChEMBL 이 못 주는 층이라 CTD·ClinPGx 에서 가져온다 ---
    ctd_ixn = read_required(raw_path("ctd_gene_ixns"))
    pgx = read_required(raw_path("clinpgx_annotations"))
    pk_edges = 0
    for r in ctd_ixn:
        acts = r["interaction_actions"]
        g = r["gene_symbol"]
        # 대사·수송에 관한 상호작용만. 발현량 변화 등은 다른 종류의 관계다.
        if not PK_PATTERN.match(g):
            continue
        if "metabolic processing" not in acts and "transport" not in acts:
            continue
        edges.append({
            "source": r["input_name"], "source_type": "substance",
            "target": g, "target_type": "pk_gene", "relation": acts,
            "evidence_type": "db_recorded_qualitative", "line_style": "solid",
            "value": "", "value_meaning": r["interaction"][:200],
            "assay_species": r["species"], "protein_species": r["species"],
            "target_specificity": "yes", "target_type_raw": "CTD gene",
            "gene_symbol": g, "target_chembl_id": "",
            "source_record_id": r["source_record_id"], "source_db": "CTD",
            "source_url": r["source_url"], "accessed": r["accessed"]})
        pk_edges += 1
    for r in pgx:
        if r["is_pk"] != "yes" or not r["gene_symbol"]:
            continue
        edges.append({
            "source": r["input_name"], "source_type": "substance",
            "target": r["gene_symbol"], "target_type": "pk_gene",
            "relation": r["annotation_types"],
            "evidence_type": "db_recorded_qualitative", "line_style": "solid",
            "value": r["level_of_evidence"],
            "value_meaning": f"ClinPGx level {r['level_of_evidence']}: {r['annotation_name'][:120]}",
            "assay_species": "Homo sapiens", "protein_species": "Homo sapiens",
            "target_specificity": "yes", "target_type_raw": "ClinPGx gene",
            "gene_symbol": r["gene_symbol"], "target_chembl_id": "",
            "source_record_id": r["source_record_id"], "source_db": "ClinPGx",
            "source_url": r["source_url"], "accessed": r["accessed"]})
        pk_edges += 1

    # --- 간선 5: 물질 -> 유해 결과(AO). CTD 의 marker/mechanism 만 ---
    ctd_dis = read_required(raw_path("ctd_diseases"))
    ao_edges = 0
    ao_dropped = 0
    for r in ctd_dis:
        if not AO_PATTERN.search(r["disease_name"]):
            continue
        if r["direct_evidence"] != AO_EVIDENCE:
            ao_dropped += 1
            continue
        edges.append({
            "source": r["input_name"], "source_type": "substance",
            "target": r["disease_id"], "target_type": "adverse_outcome",
            "relation": "marker_or_mechanism",
            "evidence_type": "db_recorded_qualitative", "line_style": "solid",
            "value": "", "value_meaning": r["disease_name"],
            "assay_species": "Homo sapiens", "protein_species": "",
            "target_specificity": "yes", "target_type_raw": "MeSH disease",
            "gene_symbol": "", "target_chembl_id": "",
            "source_record_id": r["source_record_id"], "source_db": "CTD",
            "source_url": r["source_url"], "accessed": r["accessed"]})
        ao_edges += 1
    dropped[f"CTD 호흡 질환 중 therapeutic(치료 목적) — 유해 결과가 아님"] = ao_dropped

    # --- 간선 6: 물질 -> 정신질환. 교수자 파이프라인 12쪽이 정신질환을
    # '노드로 추가해 공통 노드 수에 반영' 하라고 한다. 별도 분석으로 두면
    # 부록이 되고 공통 노드 수에 들어가지 않는다. 호흡기 AO 와는 구분해
    # 다른 node_type 으로 둔다. 둘을 한 숫자로 합치지 않는다.
    psy_edges = 0
    psy_dropped = 0
    for r in ctd_dis:
        if not PSY_PATTERN.search(r["disease_name"]):
            continue
        if r["direct_evidence"] != AO_EVIDENCE:
            psy_dropped += 1
            continue
        edges.append({
            "source": r["input_name"], "source_type": "substance",
            "target": r["disease_id"], "target_type": "psychiatric_outcome",
            "relation": "marker_or_mechanism",
            "evidence_type": "db_recorded_qualitative", "line_style": "solid",
            "value": "", "value_meaning": r["disease_name"],
            "assay_species": "Homo sapiens", "protein_species": "",
            "target_specificity": "yes", "target_type_raw": "MeSH disease",
            "gene_symbol": "", "target_chembl_id": "",
            "source_record_id": r["source_record_id"], "source_db": "CTD",
            "source_url": r["source_url"], "accessed": r["accessed"]})
        psy_edges += 1
    dropped["CTD 정신질환 중 therapeutic(치료 목적) — 유해 결과가 아님"] = psy_dropped

    # --- 간선 7: 물질 -> 변이(대립유전자). 파이프라인 12쪽의
    # '변이 노드로 추가해 사람마다 달라지는 연결을 확인' 에 해당한다.
    # 변이는 유전자가 아니다. CYP2D6 를 공유하는 것과 CYP2D6*4 를 공유하는
    # 것은 다른 주장이므로 pk_gene 과 따로 센다.
    var_edges = 0
    for r in read_required(raw_path("clinpgx_annotations")):
        gene = (r.get("gene_symbol") or "").strip()
        alleles = (r.get("alleles") or "").strip()
        if not gene or not alleles:
            continue
        for al in sorted({a.strip() for a in alleles.split(";") if a.strip()}):
            edges.append({
                "source": r["input_name"], "source_type": "substance",
                "target": al, "target_type": "variant",
                "relation": "pharmacogenomic_annotation",
                "evidence_type": "db_recorded_qualitative", "line_style": "solid",
                "value": r.get("level_of_evidence", ""),
                "value_meaning": r.get("annotation_types", ""),
                "assay_species": "Homo sapiens", "protein_species": "",
                "target_specificity": "yes", "target_type_raw": "allele",
                "gene_symbol": gene, "target_chembl_id": "",
                "source_record_id": r.get("source_record_id", ""),
                "source_db": "ClinPGx", "source_url": r.get("source_url", ""),
                "accessed": r.get("accessed", "")})
            var_edges += 1

    # --- 노드 ---
    nodes: list[dict] = []
    subs = {e["source"] for e in edges if e["source_type"] == "substance"}
    for s in sorted(subs):
        nodes.append({"node_id": s, "node_type": "substance", "label": s,
                      "drug_class": cls.get(s, ""), "schedule": sched.get(s, ""),
                      "species": "", "is_pk": ""})
    for acc, p in sorted(prot.items()):
        nodes.append({"node_id": acc, "node_type": "protein",
                      "label": p["gene_symbol"] or acc, "drug_class": "",
                      "schedule": "", "species": p["species"],
                      "is_pk": "yes" if PK_PATTERN.match(p["gene_symbol"] or "") else "no"})
    paths = {e["target"] for e in edges if e["target_type"] == "pathway"}
    for r in sorted(paths):
        nodes.append({"node_id": r, "node_type": "pathway", "label": r,
                      "drug_class": "", "schedule": "", "species": "", "is_pk": ""})
    pkg = {e["target"] for e in edges if e["target_type"] == "pk_gene"}
    for g in sorted(pkg):
        nodes.append({"node_id": g, "node_type": "pk_gene", "label": g,
                      "drug_class": "", "schedule": "", "species": "Homo sapiens", "is_pk": "yes"})
    psys = {e["target"]: e["value_meaning"] for e in edges
            if e["target_type"] == "psychiatric_outcome"}
    for a, lab in sorted(psys.items()):
        nodes.append({"node_id": a, "node_type": "psychiatric_outcome",
                      "label": lab, "drug_class": "", "schedule": "",
                      "species": "Homo sapiens", "is_pk": ""})
    varis = {e["target"]: e["gene_symbol"] for e in edges
             if e["target_type"] == "variant"}
    for v, g in sorted(varis.items()):
        nodes.append({"node_id": v, "node_type": "variant", "label": v,
                      "drug_class": "", "schedule": "",
                      "species": "Homo sapiens", "is_pk": g})
    aos = {e["target"]: e["value_meaning"] for e in edges if e["target_type"] == "adverse_outcome"}
    for a, lab in sorted(aos.items()):
        nodes.append({"node_id": a, "node_type": "adverse_outcome", "label": lab,
                      "drug_class": "", "schedule": "", "species": "Homo sapiens", "is_pk": ""})

    # --- 물질쌍 점수 ---
    p2w = defaultdict(set)
    for e in edges:
        if e["source_type"] == "protein":
            p2w[e["source"]].add(e["target"])

    def collect(human_only: bool):
        """물질별로 닿는 노드를 층별로 모은다. 층을 섞지 않는다."""
        spec, grp, pw, pk, ao, psy, var = (defaultdict(set) for _ in range(7))
        for e in edges:
            if e["source_type"] != "substance":
                continue
            s = e["source"]
            if e["target_type"] == "adverse_outcome":
                ao[s].add(e["target"])
                continue
            if e["target_type"] == "psychiatric_outcome":
                psy[s].add(e["target"])
                continue
            if e["target_type"] == "variant":
                var[s].add(e["target"])
                continue
            if e["target_type"] == "pk_gene":
                pk[s].add(e["target"])
                continue
            if human_only and not e["protein_species"].startswith(PRIMARY_SPECIES):
                continue
            g = e["gene_symbol"]
            if not g:
                continue
            if PK_PATTERN.match(g):
                pk[s].add(g)
            elif e["target_specificity"] == "yes":
                spec[s].add(g)
            else:
                grp[s].add(g)
            pw[s] |= p2w.get(e["target"], set())
        return spec, grp, pw, pk, ao, psy, var

    rows: list[dict] = []
    for scope, human_only in (("human_only", True), ("all_species", False)):
        spec, grp, pw, pk, ao, psy, var = collect(human_only)
        subs_all = sorted(set(spec) | set(grp) | set(pk) | set(ao)
                          | set(psy) | set(var))
        for a, b in itertools.combinations(subs_all, 2):
            ss, sg = spec[a] & spec[b], grp[a] & grp[b]
            sp, sk, sa = pw[a] & pw[b], pk[a] & pk[b], ao[a] & ao[b]
            sy, sv = psy[a] & psy[b], var[a] & var[b]
            if not (ss or sg or sp or sk or sa or sy or sv):
                continue
            rows.append({
                "scope": scope, "substance_a": a, "substance_b": b,
                "class_a": cls.get(a, ""), "class_b": cls.get(b, ""),
                "cross_class": "yes" if cls.get(a) != cls.get(b) else "no",
                # 특정된 표적을 공유 — 가장 강한 근거
                "shared_genes_specific": len(ss),
                # 묶음 표적을 통한 공유 — 어느 소단위인지 모르므로 약한 근거
                "shared_genes_group": len(sg),
                "shared_pathways": len(sp), "shared_pk": len(sk),
                # 같은 유해 결과로 수렴하는가. 표적을 공유하지 않아도 여기서 만날 수 있다.
                "shared_adverse_outcomes": len(sa),
                "shared_ao_list": ";".join(sorted(sa)),
                # 정신질환은 호흡기 유해결과와 다른 질문이므로 따로 센다
                "shared_psychiatric": len(sy),
                "shared_psychiatric_list": ";".join(sorted(sy)),
                # 변이 공유는 유전자 공유보다 강한 주장이다 (같은 대립유전자)
                "shared_variants": len(sv),
                "shared_variant_list": ";".join(sorted(sv)),
                "shared_specific_list": ";".join(sorted(ss)),
                "shared_group_list": ";".join(sorted(sg)),
                "shared_pk_list": ";".join(sorted(sk)),
                "evidence_type": "analyst_inferred", "line_style": "dashed",
                "note": "공통 노드 수는 상호작용 '가능성'의 지표이며 상승독성의 증거가 아니다",
            })
    # 합산 점수를 만들지 않는다. 가중치를 정당화할 근거가 없고, 합치면 서로 다른
    # 종류의 위험이 상쇄돼 사라진다 (벤조+오피오이드가 그 예다).
    rows.sort(key=lambda r: (r["scope"], -r["shared_adverse_outcomes"],
                             -r["shared_pk"], -r["shared_genes_specific"]))

    for path, data in ((OUT / "nodes.csv", nodes), (OUT / "edges.csv", edges),
                       (OUT / "pair_scores.csv", rows)):
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    # --- 요약 문서 ---
    hs_all = [r for r in rows if r["scope"] == "human_only"]
    cross_s = [r for r in hs_all if r["cross_class"] == "yes" and r["shared_genes_specific"] > 0]
    pk_n = sum(1 for r in hs_all if r["shared_pk"])
    lines = [
        "# 네트워크 요약", "",
        f"생성: {RUN_DATE.isoformat()} · `experiment/build_network.py`", "",
        "## 규모", "",
        "| 항목 | 수 |", "|---|---:|",
        f"| 물질 노드 | {len(subs)} |",
        f"| 단백질 노드 | {len(prot)} |",
        f"| 경로 노드 (Reactome) | {len(paths)} |",
        f"| 간선 합계 | {len(edges)} |",
        f"| └ 측정값 있는 활성 (`db_recorded_quantitative`) | {sum(1 for e in edges if e['evidence_type']=='db_recorded_quantitative')} |",
        f"| └ 작용기전·경로 (`db_recorded_qualitative`) | {sum(1 for e in edges if e['evidence_type']=='db_recorded_qualitative')} |",
        f"| 노드를 공유하는 물질쌍 (사람 기준) | {len(hs_all)} |",
        f"| └ 계열 교차 + 특정 표적 공유 | {len(cross_s)} |", "",
        "## 걸러낸 자료와 사유", "",
        "| 건수 | 사유 |", "|---:|---|",
    ]
    for k, v in sorted(dropped.items(), key=lambda x: -x[1]):
        lines.append(f"| {v} | {k} |")
    lines += ["", "## 공통 노드를 두 가지로 나눠 센 이유", "",
        "`shared_genes_specific` 과 `shared_genes_group` 을 따로 센다.", "",
        "기전 기록의 `GABA-A receptor; anion channel` 은 ChEMBL 에서 `PROTEIN COMPLEX GROUP` 이라",
        "소단위 16개로 한꺼번에 풀린다. 이것을 그대로 세면 GABA-A 에 작용하는 물질은 전부",
        "16~17개 유전자를 공유하는 것으로 나와 **순위가 전부 동점이 되고**, 실제로 어느 소단위를",
        "공유하는지 알 수 없다.", "",
        "\"GABA-A 에 작용한다\"는 기록에서 \"GABRA1 을 공유한다\"를 끌어내는 것은 DB 기록이 아니라",
        "분석자의 추론이다. 따라서 `SINGLE PROTEIN`·`PROTEIN COMPLEX`(특정됨)와",
        "`PROTEIN COMPLEX GROUP`·`PROTEIN FAMILY`·`SELECTIVITY GROUP`(묶음)을 분리해 세고,",
        "순위는 **특정된 근거**를 기준으로 매긴다.", "",
        "## 약동학(PK) 층은 ChEMBL 로 만들 수 없다", "",
        f"ChEMBL 기준 PK 공유 쌍: **{pk_n}쌍**", "",
        "- PK 단백질 대상 활성이 전체 1,811건 중 **31건**뿐이고, 그중 24건이 `assay_type=A`(약동학)이라",
        "  결합·기능 필터에 걸린다. 세기도 대부분 pchembl < 6 이다.",
        "- 더 근본적으로 **ChEMBL 활성 자료는 \"X가 Y에 작용한다\"를 기록하지 \"Y가 X를 대사한다\"를",
        "  기록하지 않는다.** MIDAZOLAM 의 CYP3A4 \"억제\" pchembl 7.1~7.3 은 미다졸람이 CYP3A4 의",
        "  표준 기질이라 생긴 측정이다. 이를 공유 표적으로 세면 방향을 뒤집은 주장이 된다.",
        "- 따라서 PK 층은 기질/억제제/유도제 관계를 직접 기록하는 DB 에서 가져온다.", "",
        "## 주의", "",
        "`pair_scores.csv` 의 모든 행은 `evidence_type=analyst_inferred`, `line_style=dashed` 이다.",
        "공통 노드 수는 상호작용 **가능성**의 지표이며, 상승독성이 입증됐다는 뜻이 아니다.", "",
        "## 상위 쌍 (사람 기준, 특정된 표적 공유 순)", "",
        "| 특정 | 묶음 | 경로 | 계열 | 물질 A | 물질 B | 공유 유전자 |",
        "|---:|---:|---:|---|---|---|---|",
    ]
    for r in hs_all[:15]:
        lines.append(f"| {r['shared_genes_specific']} | {r['shared_genes_group']} | {r['shared_pathways']} | "
                     f"{'교차' if r['cross_class']=='yes' else '동일'} | {r['substance_a']} | {r['substance_b']} | "
                     f"{r['shared_specific_list'][:60]} |")
    (OUT / "network_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    hs = [r for r in rows if r["scope"] == "human_only"]
    print(f"[노드] {len(nodes)}개  물질 {len(subs)} / 단백질 {len(prot)} / 경로 {len(paths)}")
    print(f"[간선] {len(edges)}개")
    for k in ("db_recorded_quantitative", "db_recorded_qualitative"):
        print(f"   {k:28s} {sum(1 for e in edges if e['evidence_type']==k):>5}")
    spec_e = sum(1 for e in edges if e.get("target_specificity") == "yes")
    print(f"   그중 표적이 특정된 간선        {spec_e:>5} / 묶음 표적 간선 {len(edges)-spec_e-len(paths):>5}")
    print(f"\n[걸러낸 활성]")
    for k, v in sorted(dropped.items(), key=lambda x: -x[1]):
        print(f"   {v:>5}  {k}")

    pk_edges = {e["gene_symbol"] for e in edges if e["gene_symbol"] and PK_PATTERN.match(e["gene_symbol"])}
    print(f"\n[약물대사·수송 단백질로 인식된 유전자] {sorted(pk_edges)}")
    print(f"\n[물질쌍] 사람 기준 {len(hs)}쌍 (계열 교차 {sum(1 for r in hs if r['cross_class']=='yes')}쌍)")
    print(f"\n상위 18쌍 — 같은 유해 결과(AO)로 수렴하는 순서, 그다음 약동학(PK):")
    print(f"   {'AO':>3} {'PK':>3} {'표적':>4} {'묶음':>4} {'경로':>4}  쌍")
    for r in hs[:18]:
        mark = "교차" if r["cross_class"] == "yes" else "동일"
        note = ""
        if int(r["shared_adverse_outcomes"]) > 0 and int(r["shared_genes_specific"]) == 0:
            note = "  <- 공유 표적 0인데 같은 결과로 수렴"
        print(f"   {r['shared_adverse_outcomes']:>3} {r['shared_pk']:>3} "
              f"{r['shared_genes_specific']:>4} {r['shared_genes_group']:>4} {r['shared_pathways']:>4}  "
              f"[{mark}] {r['substance_a'][:17]:17s} + {r['substance_b'][:17]:17s}{note}")

    # 이 프로젝트의 핵심 결과: 표적을 공유하지 않는데 위험한 쌍
    hidden = [r for r in hs if int(r["shared_adverse_outcomes"]) > 0
              and int(r["shared_genes_specific"]) == 0 and int(r["shared_genes_group"]) == 0]
    print(f"\n[표적 공유 0인데 같은 유해 결과로 수렴하는 쌍] {len(hidden)}개")
    print("   공통 노드 수만 세면 이 쌍들은 점수 0 으로 순위 맨 아래에 놓인다")
    for r in hidden[:12]:
        pk = f" · PK {r['shared_pk']}" if int(r["shared_pk"]) else ""
        print(f"   AO {r['shared_adverse_outcomes']}{pk}  {r['substance_a'][:17]:17s}"
              f"({r['class_a'][:12]:12s}) + {r['substance_b'][:17]:17s}({r['class_b'][:12]:12s})")

    cross = [r for r in hs if r["cross_class"] == "yes" and r["shared_genes_specific"] > 0]
    print(f"\n계열을 넘나들며 특정 표적을 공유하는 쌍 {len(cross)}개 — 상위 10:")
    for r in cross[:10]:
        print(f"   {r['shared_genes_specific']:>2}  {r['substance_a'][:16]:16s}({r['class_a'][:12]:12s}) + "
              f"{r['substance_b'][:16]:16s}({r['class_b'][:12]:12s})  {r['shared_specific_list'][:38]}")

    pk_pairs = [r for r in hs if r["shared_pk"]]
    print(f"\n약동학(PK) 간섭 가능 쌍 {len(pk_pairs)}개"
          + ("" if pk_pairs else "  <- ChEMBL 로는 만들 수 없음. network_summary.md 참조"))
    for r in pk_pairs[:10]:
        print(f"   {r['substance_a'][:18]:18s} + {r['substance_b'][:18]:18s} {r['shared_pk_list']}")
    print(f"\n요약 문서: experiment/results/network_summary.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
