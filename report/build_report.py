"""Solar Pro 4 로 영문 최종 보고서를 생성한다.

과제 규칙: 최종 보고서는 Solar Pro 4 가 skill/ 을 읽고 작성해야 한다.
그래서 이 스크립트는 글을 쓰지 않는다. 스킬 문서와 근거 묶음을 모델에
넘기고, 모델이 돌려준 문장을 그대로 모은다.

수치는 report/build_context.py 가 저장소에서 직접 세어 완성된 표로 넘긴다.
모델이 숫자를 다시 계산하거나 지어내지 않게 하기 위한 것이다.

저장소 루트에서 실행:
    python report/build_report.py            # 전체 생성
    python report/build_report.py 4 5        # 특정 섹션만 다시 생성
"""
from __future__ import annotations

import datetime
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from report.build_context import build as build_context      # noqa: E402
from scripts.solar_client import complete, MODEL             # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "report"
SECTIONS_DIR = OUT / "sections"
TEMPERATURE = 0.0

SYSTEM = """You write the final report for a data-mining course project.

You must obey the repository's own skill files, which are given to you verbatim.
They are the specification; this message only tells you how to behave.

Hard rules:
- Write in English. Never output Korean.
- Use ONLY the numbers in the evidence given to you. Never compute a new number,
  never estimate, never round differently, never invent a substance, gene,
  target, pair or citation.
- If the evidence does not support a sentence you want to write, do not write it.
- Never claim synergy was demonstrated. These are hypotheses from shared nodes.
- Never sum scores from different layers (targets, outcomes, pharmacokinetics).
- A figure caption must describe what that figure actually shows, as
  stated in EVIDENCE: figures. Never describe a figure you were not given a
  description for.
- Output GitHub-flavoured Markdown. No preamble, no "Here is", no closing remarks.
- Start directly with the section heading you were asked for.
- Tables and figures first, interpretation in one or two sentences after them.
- Keep paragraphs to three sentences or fewer."""

SECTIONS = [
    ("0", "Title and one-line summary", 0.5,
     ["metadata"],
     "Write the report title, the authorship line (DSWU Data Mining 2026 Final "
     "Project), the date from metadata.generated, then a short abstract of at "
     "most four sentences. Sentence 1: what was asked. Sentence 2: the key "
     "finding from metadata.key_finding, with the FENTANYL + MIDAZOLAM scores. "
     "Sentence 3: that a third route reaches the same outcome through "
     "individual genotype, naming CODEINE and CYP2D6 at ClinPGx evidence level "
     "1A, where ultrarapid metabolisers convert codeine to morphine faster. "
     "Sentence 4: that these are hypotheses from shared nodes and no mixture "
     "experiment was performed. Use a level-1 heading for the title."),

    ("1", "Scope and target adverse outcome", 0.5,
     ["metadata", "chemicals_summary"],
     "State the target adverse outcome and why it was chosen from the data "
     "rather than from an AOP-Wiki ID. Name the two converging initiating "
     "events and how many substances each covers. State the substance count "
     "and how it was narrowed. Mention that no AOP-Wiki AOP exists for this "
     "outcome (see metadata.known_gaps) and that this is a finding, not a gap "
     "in the work."),

    ("2", "Databases used", 1,
     ["databases_table", "metadata"],
     "Reproduce the databases table exactly as given. Add two sentences: which "
     "database answered which kind of question, and one sentence naming the "
     "layer that ChEMBL could not support and which database replaced it "
     "(see metadata.known_gaps)."),

    ("3", "Linking method", 2,
     ["mapping_audit_table", "metadata", "figures"],
     "Explain the identifier chain: InChIKey to ChEMBL ID to UniProt accession "
     "to gene symbol to Reactome pathway, and CAS or name to MeSH for CTD. "
     "Reproduce the mapping audit table exactly. Then explain, in at most three "
     "sentences, the filters in metadata.filters and why each exists. State the "
     "species policy. Reference figure experiment/figures/fig1_target_network.png "
     "with a caption giving its source path."),

    ("4", "Results: network and candidate combinations", 4,
     ["network_size", "network_summary", "top_pairs_table", "cross_class_table",
      "blind_spot", "metadata", "figures"],
     "This is the core section. Report the network size from EVIDENCE: "
     "network_size, which gives the exact node breakdown and totals. Some "
     "tables below are samples of a larger set and say so in bold; never "
     "write that the rows you can see are the only ones. Give the ranked pair "
     "table. Then state the key finding in metadata.key_finding: the "
     "benzodiazepine-opioid combination shares zero target genes and is ranked "
     "last by shared-target counting, yet converges on the same adverse outcome "
     "and shares pharmacokinetic genes. Give the blind-spot table. State plainly "
     "that layer scores are reported separately and never summed, and why. "
     "Include figures fig2_pair_heatmap.png and fig3_evidence_counts.png with "
     "captions naming their source paths."),

    ("5", "Psychiatric association", 1,
     ["psychiatric_table", "s10_summary"],
     "Summarise the psychiatric associations. State how many CTD rows were "
     "excluded because their DirectEvidence was 'therapeutic' rather than "
     "'marker/mechanism', and why mixing them would invert the direction of the "
     "claim. Include figure fig4_psychiatric.png with a caption."),

    ("6", "Inter-individual variability", 1,
     ["pgx_table", "s10_summary", "literature_table"],
     "Summarise the pharmacogenomic layer. Lead with the CODEINE and CYP2D6 "
     "Level 1A annotation and explain that ultrarapid metabolisers convert "
     "codeine to morphine faster, reaching the same adverse outcome as the "
     "pharmacodynamic layer. Cite R8 and R9 from the literature table. State "
     "that most annotations are low level. Include figure "
     "fig5_pharmacogenomics.png with a caption."),

    ("7", "Attempts, mistakes and improvements", 1,
     ["attempt_log"],
     "Select the EIGHT most instructive entries from the attempt log. Render "
     "them as one table with columns: What was tried, What happened, What it "
     "taught, What changed. Prefer entries where a wrong result was caught and "
     "corrected over entries that merely record a successful step. Translate "
     "the Korean entries into English. Do not invent entries."),

    ("8", "Limitations and what is not shown", 1,
     ["metadata", "mapping_audit_table"],
     "Use metadata.known_gaps as the backbone. Add: species mismatch, the fact "
     "that CTD association counts reflect how much a substance has been studied "
     "rather than how dangerous it is, that binding-only measurements are not "
     "evidence of inhibition, and that mixture toxicity was never measured in "
     "this project. Bullet points are acceptable here. Do not delete this "
     "section to save space."),

    ("9", "References", 1,
     ["literature_table"],
     "Render all twelve references in a numbered list: authors, year, title, "
     "journal, DOI URL. Group them under the headings given by the layer "
     "column. Then one sentence saying they were retrieved from PubMed on the "
     "date in the evidence and that no citation was written from memory."),
]


def prompt_for(num, title, pages, keys, task, ctx, skill_text):
    evidence = "\n\n".join(
        f"### EVIDENCE: {k}\n\n{ctx[k]}" for k in keys if k in ctx)
    return f"""{skill_text}

================================================================
EVIDENCE AVAILABLE TO YOU FOR THIS SECTION
================================================================

{evidence}

================================================================
YOUR TASK
================================================================

Write section {num}: "{title}".

{task}

Length limit: about {pages} page(s) at 11pt. Do not pad to fill it.
Begin with the heading. For section 0 use "# ", for all others use "## {num}. ".
"""


def main(argv):
    only = set(argv[1:])
    SECTIONS_DIR.mkdir(exist_ok=True)

    skill_text = "\n\n".join(
        f"================ {p} ================\n\n"
        + (ROOT / p).read_text(encoding="utf-8")
        for p in ("skill/SKILL.md", "skill/report_instructions.md",
                  "skill/evidence_map.md"))

    ctx = build_context()
    log = []
    print(f"모델 {MODEL} · 섹션 {len(SECTIONS)}개 · temperature {TEMPERATURE}")

    for num, title, pages, keys, task in SECTIONS:
        path = SECTIONS_DIR / f"{num}.md"
        if only and num not in only:
            if path.exists():
                print(f"  [{num}] 건너뜀 (기존 사용)")
                continue
        p = prompt_for(num, title, pages, keys, task, ctx, skill_text)
        t0 = time.time()
        try:
            r = complete(p, system=SYSTEM, temperature=TEMPERATURE,
                         max_tokens=4096, timeout=600)
        except Exception as exc:
            print(f"  [{num}] 실패: {exc}")
            log.append({"section": num, "error": str(exc)})
            continue
        dt = time.time() - t0
        text = r["text"].strip()
        # 모델이 코드펜스로 감싸는 경우가 있다. 본문만 남긴다.
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.rstrip().endswith("```"):
                text = text.rstrip()[:-3].rstrip()
        path.write_text(text, encoding="utf-8")
        u = r.get("usage") or {}
        print(f"  [{num}] {title[:38]:40s} {len(text):6d}자 "
              f"{dt:5.1f}초 finish={r.get('finish_reason')}")
        log.append({"section": num, "title": title, "chars": len(text),
                    "seconds": round(dt, 1), "model": r.get("model"),
                    "usage": u, "finish_reason": r.get("finish_reason")})

    parts = []
    for num, title, *_ in SECTIONS:
        f = SECTIONS_DIR / f"{num}.md"
        if f.exists():
            parts.append(f.read_text(encoding="utf-8").strip())
        else:
            parts.append(f"## {num}. {title}\n\n*(not generated)*")
    md = "\n\n".join(parts) + "\n"
    (OUT / "final_report.md").write_text(md, encoding="utf-8")

    (OUT / "generation_run.json").write_text(
        json.dumps({"generated": datetime.date.today().isoformat(),
                    "model": MODEL, "temperature": TEMPERATURE,
                    "sections": log,
                    "context_counts": ctx.get("_counts")},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nreport/final_report.md  {len(md)} 자")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv))
