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
TODAY = datetime.date.today()
STAMP = TODAY.strftime("%Y%m%d")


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


def main() -> int:
    RES.mkdir(parents=True, exist_ok=True)
    chems = read(ROOT / "data" / "chemical_list.csv")
    cov = read(next(iter(sorted(RAW.glob("incb_db_coverage_*.csv"))), Path("x")))
    excl = read(next(iter(sorted(RAW.glob("incb_excluded_rows_*.csv"))), Path("x")))
    acts = read(RAW / f"chembl_activities_{STAMP}.csv")
    mechs = read(RAW / f"chembl_mechanisms_{STAMP}.csv")
    tgts = read(RAW / f"chembl_targets_{STAMP}.csv")
    ctd_map = read(RAW / f"ctd_chemical_map_{STAMP}.csv")
    ctd_ixn = read(RAW / f"ctd_gene_ixns_{STAMP}.csv")
    ctd_dis = read(RAW / f"ctd_diseases_{STAMP}.csv")
    pgx_look = read(RAW / f"clinpgx_lookup_{STAMP}.csv")
    pgx = read(RAW / f"clinpgx_annotations_{STAMP}.csv")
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
            "loss_reason": reason, "note": note, "accessed": TODAY.isoformat(),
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
    hidden = [r for r in hs if int(r.get("shared_adverse_outcomes") or 0) > 0
              and int(r.get("shared_genes_specific") or 0) == 0
              and int(r.get("shared_genes_group") or 0) == 0]
    meta = {
        "generated": TODAY.isoformat(),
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
            "pairs_sharing_outcome_but_no_target": len(hidden),
            "attempt_log_entries": sum(
                1 for ln in (ROOT / "experiment" / "attempt_log.md").read_text(
                    encoding="utf-8").splitlines() if ln.startswith("| ") and ln[2:3].isdigit()),
        },
        "node_types": dict(Counter(r["node_type"] for r in nodes)),
        "evidence_by_source": dict(Counter(r["source_db"] for r in ev)),
        "key_finding": {
            "statement": "The most dangerous combination is invisible to shared-target counting.",
            "detail": "Benzodiazepines and opioids share zero target proteins. "
                      "Counting shared nodes ranks them last. They are visible only when "
                      "outcome convergence and pharmacokinetic interference are added.",
            "example_pair": "FENTANYL + MIDAZOLAM",
            "example_scores": {"shared_target_genes": 0, "shared_adverse_outcomes": 3,
                               "shared_pk_genes": 2},
            "consequence": "Layer scores are reported separately and never summed.",
        },
        "known_gaps": [
            "No AOP exists in AOP-Wiki for opioid-induced respiratory depression; "
            "KE 1425 belongs to AOPs whose outcome is Analgesia (therapeutic).",
            "ChEMBL cannot support the pharmacokinetic layer: it records what a substance "
            "acts on, not what metabolises it.",
            "ETHINAMATE (CHEMBL1576) failed to collect during a ChEMBL outage.",
            "Most ClinPGx annotations are Level 3 (low).",
            "CTD associations reflect how much a substance has been studied, "
            "not how dangerous it is.",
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
