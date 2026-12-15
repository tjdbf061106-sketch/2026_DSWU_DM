"""실행 사실과 식별자 매핑 판단을 기록한다.

보고서 필수 내용 2번("서로 다른 데이터를 연결한 방법")의 근거가 된다.
어느 식별자로 무엇을 이었는지, 무엇을 버렸는지, 왜 그랬는지를 데이터에서 뽑아 남긴다.
손으로 적으면 빠지고 틀린다.

출력
  experiment/results/run_metadata.json   실행 환경·수치 사실
  experiment/results/mapping_audit.csv   식별자 매핑 단계별 판단과 손실
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import json
import re
import platform
import subprocess
import sys
from collections import Counter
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


def read(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                              text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def count_attempts() -> int:
    """시행착오 항목 수. 표 행과 제목 두 형식을 모두 센다."""
    text = (ROOT / "experiment" / "attempt_log.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"^\|\s*(\d+)\s*\|", text, re.M))
    ids |= set(re.findall(r"^##\s*(\d+)\.", text, re.M))
    return len(ids)


def main() -> int:
    RES.mkdir(parents=True, exist_ok=True)
    # glob 으로 아무 날짜 파일이나 집던 것을 스냅샷 명시로 바꿨다.
    # 날짜가 다른 파일이 하나 섞이면 조용히 그쪽을 읽어 감사표가 틀어진다.
    chems = read_required(ROOT / "data" / "chemical_list.csv")
    cov = read_required(raw_path("incb_db_coverage"))
    excl = read_required(raw_path("incb_excluded_rows"))
    acts = read_required(raw_path("chembl_activities"))
    mechs = read_required(raw_path("chembl_mechanisms"))
    tgts = read_required(raw_path("chembl_targets"))
    ctd_map = read_required(raw_path("ctd_chemical_map"))
    ctd_ixn = read_required(raw_path("ctd_gene_ixns"))
    ctd_dis = read_required(raw_path("ctd_diseases"))
    pgx_look = read_required(raw_path("clinpgx_lookup"))
    pgx = read_required(raw_path("clinpgx_annotations"))
    nodes = read(RES / "nodes.csv")
    edges = read(RES / "edges.csv")
    pairs = read(RES / "pair_scores.csv")
    ev = read(RES / "evidence_table.csv")

    # ---------------- 매핑 감사 ----------------
    # 한 행 = 식별자 변환 한 단계. 들어간 수, 나온 수, 잃은 수, 왜 잃었는지.
    audit = []

    # 단계마다 세는 단위. n_in 과 n_out 은 반드시 같은 단위여야 한다.
    UNITS = {"1": "화합물", "2": "화합물", "3": "화합물", "4": "표적",
             "5": "활성 행", "6": "화합물", "7": "화합물",
             "8": "질환 연관 행", "9": "근거표 행"}

    # 보고서는 영문이다. 한국어 열만 두면 보고서 생성기가 그 표를 그대로
    # 옮겨 적어 본문에 한글이 섞인다(실제로 2·3절에서 그렇게 됐다).
    # 영문을 여기서 함께 내보내야 파이프라인을 다시 돌려도 유지된다.
    EN = {
        "1": ("1. Clean the source list", "compounds", "INCB table rows",
              "unique compounds", "InChIKey",
              "Rows without a usable structure, and duplicate schedule listings."),
        "2": ("2. Compound to ChEMBL", "compounds", "InChIKey",
              "ChEMBL molecule ID", "InChIKey",
              "Not present in ChEMBL. Looked up by InChIKey, not by name."),
        "3": ("3. Select substances for analysis", "compounds",
              "compounds in ChEMBL", "selected", "selection rule",
              "Selection rule: activities >= 50 AND (mechanisms >= 1 OR "
              "activities >= 200); mixtures excluded."),
        "4": ("4. ChEMBL target to protein", "targets", "ChEMBL target ID",
              "UniProt accession", "chembl_uniprot_mapping.txt",
              "No UniProt mapping in chembl_uniprot_mapping.txt."),
        "5": ("5. Filter activity records", "activity rows",
              "ChEMBL activity rows", "rows passing the filter",
              "pchembl + assay_type",
              "pchembl_value < 6.0, assay_type not B or F, or a "
              "PUBCHEM_BIOASSAY mass screen."),
        "6": ("6. Compound to CTD", "compounds", "CAS number",
              "MeSH ChemicalID", "CasRN",
              "None lost. 37 matched by CAS, 5 by a name alias."),
        "7": ("7. Compound to ClinPGx", "compounds", "substance name",
              "PA accession", "name (alias table)",
              "Three substances have no ClinPGx record."),
        "8": ("8. CTD disease to adverse outcome", "disease association rows",
              "CTD disease association rows", "marker/mechanism rows",
              "DirectEvidence",
              "DirectEvidence = therapeutic. Keeping these would invert the "
              "direction of the claim."),
        "9": ("9. Normalise species names", "evidence rows",
              "species name per database", "one spelling",
              "lowercase + strip parentheses",
              "None lost. 'human' and 'Homo sapiens (Human)' were the same "
              "species split in two."),
    }

    def step(stage, frm, to, key, n_in, n_out, lost, reason, note):
        """단계 하나를 기록한다.

        n_in 과 n_out 은 **같은 단위**여야 한다. 활성 행을 넣고 간선 수를 적으면
        복합체가 소단위로 풀리면서 늘어나 '잃음'이 음수가 된다 (실제로 -1076 이 나왔다).
        """
        k = stage.split(".")[0]
        unit = UNITS.get(k, "행")
        en = EN.get(k, (stage, unit, frm, to, key, reason))
        audit.append({
            "stage": stage, "unit": unit, "from_id": frm, "to_id": to, "join_key": key,
            "n_in": n_in, "n_out": n_out, "n_lost": lost,
            "loss_reason": reason, "note": note, "accessed": SNAPSHOT_ISO,
            "stage_en": en[0], "unit_en": en[1], "from_en": en[2],
            "to_en": en[3], "join_key_en": en[4], "reason_en": en[5]})

    step("1. 원본 리스트 정리", "INCB 대조표 행", "고유 화합물", "InChIKey",
         373, 320, 53,
         "구조 없음 33행(식물·혼합물·통계 코드) + InChIKey 중복 20행 통합",
         "수업안내가 '행 수는 고유 화합물 수가 아니다'라고 경고한 그대로였다. "
         "제외 행은 data/raw/incb_excluded_rows_*.csv 에 사유와 함께 보존")
    step("2. 화합물 -> ChEMBL", "InChIKey", "ChEMBL molecule ID", "InChIKey",
         320, sum(1 for r in cov if r.get("chembl_id")), 320 - sum(1 for r in cov if r.get("chembl_id")),
         "ChEMBL 미수록 (대부분 신종 유사체)",
         "이름으로 조회하면 METAMFETAMINE 처럼 철자 차이로 놓친다. 구조 기반 InChIKey 를 썼다")
    step("3. 분석 대상 선정", "ChEMBL 수록 화합물", "분석 대상", "선정 규칙",
         sum(1 for r in cov if r.get("chembl_id")), len(chems),
         sum(1 for r in cov if r.get("chembl_id")) - len(chems),
         "활성 <50 또는 (기전 0 이고 활성 <200), 혼합물 제외",
         "규칙은 scripts/02_select_substances.py 에 코드로 있다. 손으로 고르지 않았다")
    n_t = len({r["target_chembl_id"] for r in tgts})
    n_t_ok = len({r["target_chembl_id"] for r in tgts if r.get("is_protein") == "yes"})
    step("4. ChEMBL 표적 -> 단백질", "ChEMBL target ID", "UniProt accession",
         "chembl_uniprot_mapping.txt", n_t, n_t_ok, n_t - n_t_ok,
         "UniProt 매핑 없음 = 단백질이 아님 (종·세포주·조직·미배정)",
         "ChEMBL /target API 가 HTTP 500 이라 EBI FTP 매핑 파일로 우회. "
         "단백질 복합체는 소단위로 풀었다 (GABA-A -> GABRA1+GABRB2+GABRG2). "
         f"그 결과 표적 {n_t_ok}개가 단백질 "
         f"{len({r['uniprot_accession'] for r in tgts if r.get('uniprot_accession')})}개로 펼쳐진다")
    # 간선 수가 아니라 **통과한 활성 행 수**를 센다. 단위를 맞춘다.
    ok_act = {e["source_record_id"] for e in edges
              if e.get("evidence_type") == "db_recorded_quantitative"}
    step("5. 활성 자료 필터", "ChEMBL 활성 행", "통과한 활성 행", "pchembl + assay_type",
         len(acts), len(ok_act), len(acts) - len(ok_act),
         "pchembl<6(약한 비특이 결합) · assay_type 이 B/F 아님 · qHTS 대량 스크리닝 · 표적이 단백질 아님",
         "필터 없이 세면 벤조디아제핀 9종이 카파 오피오이드 수용체를 '공유'한다고 나온다. "
         "AC50 1.2~20 uM 의 약한 결합이다. "
         f"통과한 {len(ok_act)}행이 복합체 전개로 간선 "
         f"{sum(1 for e in edges if e.get('evidence_type')=='db_recorded_quantitative')}개가 된다")
    step("6. 화합물 -> CTD", "CAS 번호", "MeSH ChemicalID", "CasRN",
         len(chems), sum(1 for r in ctd_map if r.get("status") == "matched"),
         sum(1 for r in ctd_map if r.get("status") != "matched"),
         "없음 (42/42 매칭)",
         "CTD 의 InChIKey 열은 179,669행 전부 비어 있어 쓸 수 없다. CAS 37개 + 이름 5개. "
         "파일마다 ID 형식이 다르다: CTD_chemicals 는 MESH:D003975, 나머지는 D003975")
    step("7. 화합물 -> ClinPGx", "물질명", "PA accession", "name (별칭표)",
         len(chems), sum(1 for r in pgx_look if r.get("status") == "found"),
         sum(1 for r in pgx_look if r.get("status") != "found"),
         "ClinPGx 미수록 (NIMETAZEPAM · AMINEPTINE · METHAQUALONE)",
         "INCB 표기와 다르다: AMFETAMINE->amphetamine, MDMA->3,4-methylenedioxymethamphetamine. "
         "조회 실패와 '자료 없음'을 구분해 기록했다")
    th = sum(1 for r in ctd_dis if r.get("direct_evidence") == "therapeutic")
    step("8. CTD 질환 -> 유해 결과", "CTD 질환 연관 행", "marker/mechanism 행", "DirectEvidence",
         len(ctd_dis), sum(1 for r in ctd_dis if r.get("direct_evidence") == "marker/mechanism"), th,
         "DirectEvidence=therapeutic (치료 관계이므로 유해 결과가 아님)",
         "FENTANYL+Apnea 가 치료 관계로도 기록돼 있다. 섞으면 방향이 뒤집힌다")
    step("9. 종 표기 정규화", "DB별 종 이름", "통일 표기", "소문자 + 괄호 제거",
         len(ev), len(ev), 0,
         "없음 (표기만 통일, 행 손실 없음)",
         "CTD 는 'Homo sapiens (Human)', ChEMBL 은 'Homo sapiens'. "
         "정규화 전에는 human 6,798행과 'Homo sapiens (Human)' 640행으로 갈려 있었다")

    with (RES / "mapping_audit.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(audit[0].keys()))
        w.writeheader()
        w.writerows(audit)

    # ---------------- 실행 메타데이터 ----------------
    hs = [r for r in pairs if r.get("scope") == "human_only"]
    # 호흡 유해결과를 공유하는 쌍이 올바른 분모다. '아무 노드나 공유하는 쌍'
    # 을 분모로 쓰면 정신질환·변이 노드를 더하면서 분모만 커져 숫자가 흐려진다.
    share_ao = [r for r in hs if int(r.get("shared_adverse_outcomes") or 0) > 0]
    hidden = [r for r in share_ao
              if int(r.get("shared_genes_specific") or 0) == 0
              and int(r.get("shared_genes_group") or 0) == 0]
    # 정신질환·변이 노드를 더하기 전의 쌍 수. 변경 전후를 대조할 수 있게 남긴다.
    legacy = [r for r in hs if any(int(r.get(k) or 0) > 0 for k in
              ("shared_genes_specific", "shared_genes_group",
               "shared_pathways", "shared_pk", "shared_adverse_outcomes"))]
    meta = {
        "generated": RUN_DATE.isoformat(),
        "git_commit": git("rev-parse", "HEAD")[:12],
        "git_remote": git("config", "--get", "remote.origin.url"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "target": {
            "adverse_outcome": "Respiratory depression (secondary to CNS depression)",
            "adverse_outcome_rationale":
                "GABA-A positive allosteric modulation (20 substances) and "
                "mu-opioid receptor agonism (5 substances) converge on the same outcome",
            "primary_species": "Homo sapiens",
            "secondary_species_kept_separately": ["rat", "mouse", "guinea pig"],
        },
        "filters": {
            "pchembl_min": 6.0,
            "assay_types_kept": ["B (binding)", "F (functional)"],
            "excluded_assay_prefix": "PUBCHEM_BIOASSAY (qHTS mass screening)",
            "protein_test": "has a UniProt mapping in chembl_uniprot_mapping.txt",
            "adverse_outcome_evidence": "CTD DirectEvidence == marker/mechanism",
        },
        "counts": {
            "incb_rows": 373, "unique_compounds": 320,
            "excluded_no_structure": len(excl),
            "in_chembl": sum(1 for r in cov if r.get("chembl_id")),
            "selected_substances": len(chems),
            "chembl_activities": len(acts), "chembl_mechanisms": len(mechs),
            "unique_targets": len({r["target_chembl_id"] for r in tgts}),
            "unique_proteins": len({r["uniprot_accession"] for r in tgts if r.get("uniprot_accession")}),
            "unique_genes": len({r["gene_symbol"] for r in tgts if r.get("gene_symbol")}),
            "ctd_gene_interactions": len(ctd_ixn), "ctd_disease_associations": len(ctd_dis),
            "clinpgx_annotations": len(pgx),
            "nodes": len(nodes), "edges": len(edges),
            "evidence_table_rows": len(ev),
            "evidence_db_recorded": sum(1 for r in ev if r.get("evidence_type") == "db_recorded"),
            "evidence_analyst_inferred": sum(1 for r in ev if r.get("evidence_type") == "analyst_inferred"),
            "substance_pairs_human": len(hs),
            "substance_pairs_human_excluding_psych_and_variant": len(legacy),
            "pairs_sharing_respiratory_outcome": len(share_ao),
            "pairs_sharing_outcome_but_no_target": len(hidden),
            "pairs_sharing_psychiatric_outcome": sum(
                1 for r in hs if int(r.get("shared_psychiatric") or 0) > 0),
            "pairs_sharing_a_variant": sum(
                1 for r in hs if int(r.get("shared_variants") or 0) > 0),
            # 초기 항목은 표 행(| 38 | ...), 나중 항목은 제목(## 62. ...) 이다.
            # 표 행만 세면 61 에서 멈춘다. 둘 다 센다.
            "attempt_log_entries": count_attempts(),
        },
        "node_types": dict(Counter(r["node_type"] for r in nodes)),
        "evidence_by_source": dict(Counter(r["source_db"] for r in ev)),
        # 최상급을 쓰지 않는다. 이 분석은 조합들의 절대 위험도를 비교한 적이
        # 없으므로 '가장 위험한' 을 데이터로 뒷받침할 수 없다. 임상적 위험은
        # 외부 문헌(R5)에서 온 것이므로 그렇게 밝혀 적는다.
        "key_finding": {
            "statement": "Counting shared target proteins misses pairs that "
                         "reach the same adverse outcome by different routes.",
            "detail": f"Of the {len(share_ao)} human substance pairs that share "
                      f"at least one respiratory adverse outcome in CTD, "
                      f"{len(hidden)} "
                      f"({100 * len(hidden) // max(1, len(share_ao))}%) share "
                      "zero target proteins, at either the specific or the "
                      "group level, under this analysis's filters (human "
                      "records, pChEMBL >= 6.0, assay type B or F). Ranking "
                      "pairs by shared targets alone places them last. They "
                      "become visible only when outcome convergence and shared "
                      "pharmacokinetic genes are counted as separate layers.",
            "example_pair": "FENTANYL + MIDAZOLAM",
            "example_scores": {"shared_target_genes": 0, "shared_adverse_outcomes": 3,
                               "shared_pk_genes": 2},
            "why_this_matters": "Benzodiazepine-opioid co-prescription carries a "
                                "documented clinical risk that this target-based "
                                "ranking does not reproduce. That risk is reported "
                                "by external literature (literature_refs.csv R5: "
                                "Domzaridou 2023, weighted RR 1.45, 95% CI "
                                "1.26-1.67) and is NOT derived from this analysis.",
            "not_claimed": [
                "This analysis did not compare absolute risk between combinations.",
                "Sharing a pharmacokinetic gene is a shared annotation, not an "
                "observed pharmacokinetic interaction.",
                "Sharing an adverse outcome is co-annotation in CTD, not evidence "
                "of synergy. No mixture experiment was performed.",
                "Zero shared targets is a statement about this filtered dataset, "
                "not about biology: a target absent from ChEMBL under these "
                "filters is not thereby absent in vivo.",
            ],
            "consequence": "Layer scores are reported separately and never summed.",
        },
        # W8-2 교안: chemical-first 와 endpoint-first 를 모두 탐색한다.
        "search_directions": {
            "chemical_first": "INCB substance list -> ChEMBL targets -> "
                              "UniProt proteins -> Reactome pathways; and "
                              "substance -> CTD diseases / PK genes. This is "
                              "how most of the dataset was built.",
            "endpoint_first": "Respiratory adverse outcome -> substances CTD "
                              "records for it -> proteins those substances "
                              "bind. Result in s12_endpoint_first_genes.csv.",
            "endpoint_first_result": "Among the 13 substances CTD records for "
                                     "a respiratory outcome, every human "
                                     "specific protein reached is bound by "
                                     "ONE drug class only. No protein bridges "
                                     "benzodiazepines and opioids. The "
                                     "outcome-first direction reaches the same "
                                     "conclusion as the target-first direction "
                                     "by an independent route.",
            "endpoint_first_limit": "This reverses links already collected "
                                    "from the 42-substance set. CTD was not "
                                    "re-queried by disease, so substances "
                                    "outside that set cannot appear.",
        },
        # STRING 은 ChEMBL·CTD 와 독립된 세 번째 증거선이다. 핵심 주장에
        # 대한 가장 자연스러운 반론 - "공유하지 않는다고 무관한 것은
        # 아니다" - 을 직접 시험한다.
        "independent_check_string": {
            "question": "Are the target proteins of the converging substances "
                        "functionally associated with each other, even though "
                        "no protein is shared?",
            "settings": "STRING v12.5, Homo sapiens (9606), full network, "
                        "combined score >= 0.700, no added nodes.",
            "result": "33 associations among the 18 proteins that resolved. "
                      "28 are between benzodiazepine targets and 1 is between "
                      "opioid targets. Four cross a drug class, and all four "
                      "are carried by the text-mining channel alone, with no "
                      "experimental and no curated-database support. None of "
                      "the four survives in the physical subnetwork. No "
                      "association links a GABA-A subunit to an opioid "
                      "receptor at this threshold.",
            "reading": "Text mining records that two names appear together in "
                       "papers. Drugs of abuse are studied together, so a "
                       "co-mention edge between them is expected and is not "
                       "mechanistic evidence; treating it as such would be "
                       "circular. STRING therefore supports, by an independent "
                       "route, the reading that the two initiating events are "
                       "separate.",
            "not_claimed": "An absent edge at 0.700 means no high-confidence "
                           "association is recorded, not that the proteins are "
                           "unrelated. A STRING edge is an association, not "
                           "binding. OPRK1 could not be resolved to a STRING "
                           "identifier and is absent from this network by "
                           "search, not by biology.",
        },
        # 파이프라인 12쪽: 정신질환은 CTD 문헌 + 등록부 연구 조건으로 본다.
        "psychiatric_two_sources": {
            "ctd": "Chemical-disease associations reported in papers. Only "
                   "marker/mechanism rows are used; therapeutic rows are "
                   "excluded.",
            "registry": "ClinicalTrials.gov conditions listed by registered "
                        "studies, queried on the intervention field.",
            "why_both": "They answer different questions. A registry condition "
                        "says a sponsor chose to study the substance in that "
                        "condition. It is NOT evidence that the substance "
                        "causes it: the drug may be the treatment under test, "
                        "or the study may simply enrol that population.",
            "result": "17 substances have at least one CTD psychiatric term "
                      "that a registered study also lists as a condition.",
            "registry_caveat": "Of 3,694 completed studies retrieved, 2,499 "
                               "(68%) have posted no results. Completion and "
                               "posted results are separate fields, so a "
                               "completed study on its own supports no "
                               "statement about an effect in either direction.",
        },
        # W4-2 교안: '없음' 을 한 가지로 뭉뚱그리지 않는다.
        "data_status_legend": {
            "ok": "numeric activity value recorded",
            "1*": "records exist but none carry a numeric value above the "
                  "pChEMBL cut; NOT evidence that the substance is inactive",
            "ID?": "identity or search unresolved at collection time",
            "0": "no record retrieved in this search",
        },
        "known_gaps": [
            "No AOP exists in AOP-Wiki for opioid-induced respiratory depression; "
            "KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic).",
            "ChEMBL cannot support the pharmacokinetic layer: it records what a substance "
            "acts on, not what metabolises it.",
            "ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage; "
            "SECOBARBITAL also has no surviving edge. Both are marked ID?.",
            "The quantitative layer is systematically thin for barbiturates and "
            "older sedatives. 11 of 42 substances (AMOBARBITAL, BUTALBITAL, "
            "PHENOBARBITAL, PENTOBARBITAL, METHAQUALONE, GLUTETHIMIDE, "
            "MEPROBAMATE, METHYPRYLON, CARISOPRODOL, NIMETAZEPAM, PHENTERMINE) "
            "have records but no numeric activity above the pChEMBL cut. This "
            "is a gap in ChEMBL coverage of older drugs, not evidence that they "
            "do not act on these targets. It means the GABA-A side of the "
            "quantitative network is represented mainly by benzodiazepines.",
            "ClinPGx annotation rows are not independent observations: 209 rows "
            "collapse to 117 unique drug-gene associations, because the same "
            "association is split across phenotype categories (CODEINE x CYP2D6 "
            "appears as Metabolism/PK, Toxicity and Efficacy). All records are "
            "clinical annotations; no guideline or variant-annotation records "
            "are mixed in.",
            "Most ClinPGx annotations are Level 3 (low).",
            "CTD associations reflect how much a substance has been studied, "
            "not how dangerous it is.",
            # 교안 W6-1 은 Expression Atlas 를 '맥락 층'으로 가르친다.
            # 물질이 단백질에 결합한다는 것과 그 단백질이 호흡 조절 조직에서
            # 발현된다는 것은 다른 사실인데, 후자를 확인하지 않았다.
            # '확인하지 않음'을 '발현 없음'으로 읽히게 쓰면 안 된다.
            "Tissue expression of the target proteins was never checked. No "
            "expression database (for example Expression Atlas) was queried, so "
            "this analysis cannot say whether a target is present in the "
            "brainstem tissue that controls breathing. Binding a protein and "
            "that protein being expressed where the outcome arises are two "
            "different facts, and only the first is evidenced here. Not "
            "checked is not the same as not expressed: no absence of "
            "expression may be inferred from this gap.",
            # 교안 W10-2 는 Reactome 의 기록 단위가 '반응'이라고 가르친다.
            # 촉매가 집합일 때 member 와 candidates 는 다르다 - candidates 는
            # 서열 유사성으로 들어온 것이지 assay 로 확인된 것이 아니다.
            "Reactome evidence here is pathway membership only. Individual "
            "reaction records were not opened, so the inputs, outputs and "
            "catalyst of each reaction are unverified, and set members were "
            "not separated from candidates, which Reactome adds by sequence "
            "similarity rather than by assay. Membership places a protein "
            "inside a pathway; it does not show which reaction step it "
            "performs or that it acts on any substance studied here.",
        ],
    }
    (RES / "run_metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"mapping_audit.csv   {len(audit)}단계")
    print(f"run_metadata.json   커밋 {meta['git_commit']} · 근거표 {meta['counts']['evidence_table_rows']}행")
    print(f"  표적 공유 0인데 같은 유해 결과로 수렴하는 쌍: {len(hidden)}")
    for a in audit:
        warn = "  <- 단위 불일치!" if a["n_lost"] < 0 else ""
        print(f"   {a['stage']:22s} {a['n_in']:>6} -> {a['n_out']:>6} {a['unit']:<10s}"
              f"(잃음 {a['n_lost']}){warn}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
