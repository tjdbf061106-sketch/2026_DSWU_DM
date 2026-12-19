# -*- coding: utf-8 -*-
"""호흡 억제에 대한 **AOP 후보 뼈대**를 저장소의 근거만으로 조립한다.

왜 하는가
---------
AOP-Wiki 598개를 전수 조사했지만 오피오이드 유발 호흡 억제에 해당하는
AOP 는 없었다(`docs/ao_candidate_survey.md`). KE 1425 는 결과가 **진통**
인 AOP 들에 속한다. 보고서는 이 부재를 발견으로 기록했다.

거기서 멈추면 "없더라" 로 끝난다. 이 스크립트는 한 걸음 더 간다.
**우리가 모은 근거로 AOP 가 어떤 모양일지 후보 뼈대를 제시하고, 각
단계에 근거를 붙이고, 근거가 없는 칸을 비워 둔다.**

비어 있는 칸이 이 분석의 한계를 가장 정직하게 보여 준다. 특히 분자
수준(MIE)과 개체 수준(AO) 사이가 비어 있다. 보고서 3장이 "경로를
유해결과에 잇는 간선은 하나도 없다" 고 적은 것과 같은 사실이다.

**이것은 제안이지 확립된 AOP 가 아니다.** AOP-Wiki 에 등재하려면 각
KER 마다 생물학적 타당성과 경험적 근거를 따로 평가해야 하고, 여기서는
하지 않았다.
"""
from __future__ import annotations

import csv
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"


def read(p: pathlib.Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    E = read(RES / "edges.csv")

    gaba = [e for e in E if (e["gene_symbol"] or "").startswith("GABR")]
    opr = [e for e in E if (e["gene_symbol"] or "").startswith("OPR")]
    ao = [e for e in E if e["target_type"] == "adverse_outcome"]
    pw = [e for e in E if e["target_type"] == "pathway"]
    pgx = read(RES / "s12_pgx_associations.csv")
    lvl1 = [r for r in pgx if r.get("best_level_of_evidence", "").startswith("1")]

    # 각 단계: 사건, 수준, 우리 근거, 근거 수, 출처 DB, 빈 칸이면 이유
    steps = [
        {"step": "MIE-1", "level": "molecular",
         "event": "GABA-A receptor positive allosteric modulation",
         "evidence_in_this_project": "substance-protein edges to GABR* subunits",
         "n_records": len(gaba),
         "n_substances": len({e["source"] for e in gaba}),
         "source_db": "ChEMBL",
         "gap": ""},
        {"step": "MIE-2", "level": "molecular",
         "event": "Mu-opioid receptor agonism",
         "evidence_in_this_project": "substance-protein edges to OPR* receptors",
         "n_records": len(opr),
         "n_substances": len({e["source"] for e in opr}),
         "source_db": "ChEMBL",
         "gap": ""},
        {"step": "KE-1", "level": "cellular",
         "event": "Reduced neuronal excitability in respiratory centres",
         "evidence_in_this_project": "none",
         "n_records": 0, "n_substances": 0,
         "source_db": "",
         "gap": ("No database queried here records a cellular event. Pathway "
                 "membership places proteins inside a pathway but does not "
                 "reach a cellular outcome.")},
        {"step": "KE-2", "level": "organ",
         "event": "Depressed central respiratory drive",
         "evidence_in_this_project": "external literature only (refs 5, 6)",
         "n_records": 2, "n_substances": 0,
         "source_db": "PubMed",
         "gap": ("No record in the databases used links a substance to this "
                 "organ-level event. Tissue expression in the brainstem was "
                 "never checked.")},
        {"step": "AO", "level": "individual",
         "event": "Respiratory depression",
         "evidence_in_this_project": "substance-adverse outcome edges (CTD "
                                     "marker/mechanism)",
         "n_records": len(ao),
         "n_substances": len({e["source"] for e in ao}),
         "source_db": "CTD",
         "gap": ("Co-annotation in the literature, not a measured "
                 "dose-response.")},
        {"step": "MODULATOR", "level": "individual",
         "event": "CYP2D6 ultrarapid metaboliser genotype "
                  "(codeine to morphine)",
         "evidence_in_this_project": "ClinPGx clinical annotations, level 1A",
         "n_records": len(lvl1), "n_substances": len({r["input_name"]
                                                      for r in lvl1}),
         "source_db": "ClinPGx",
         "gap": "Allele frequency by population was not collected."},
    ]

    out = RES / "s18_aop_skeleton.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(steps[0]))
        w.writeheader()
        w.writerows(steps)

    print(f"  {out.relative_to(ROOT).as_posix()}")
    print(f"  단계 {len(steps)}개 · 근거 있는 단계 "
          f"{sum(1 for s in steps if s['n_records'])}개 · "
          f"빈 단계 {sum(1 for s in steps if not s['n_records'])}개")
    print()
    for s in steps:
        mark = "O" if s["n_records"] else "X"
        print(f"  {mark} {s['step']:10s} {s['level']:11s} "
              f"{s['event'][:46]:48s} {s['n_records']:>5}")
    print()
    print(f"  단백질->경로 간선 {len(pw)}개가 있지만 경로->유해결과 간선은 "
          "0개다.")
    print("  그래서 분자 수준과 개체 수준이 이어지지 않는다. 이 빈 칸이 "
          "뼈대의 핵심이다.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
