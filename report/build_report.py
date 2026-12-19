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
import os
import pathlib
import sys
import re
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from report.build_context import build as build_context      # noqa: E402
from scripts.solar_client import complete, model_info  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "report"
SECTIONS_DIR = OUT / "sections"
# ---------------------------------------------------------------------------
# 모델 호출 설정. 값은 configs/model_settings.json 한 곳에서만 온다.
#
# 여기에 숫자를 적어 두면 설정 파일과 어긋날 수 있고, 어긋나면 어느
# 설정으로 만든 보고서인지 아무도 모르게 된다. 그래서 읽어서 쓴다.
#
# 재현하는 분께: 설정을 바꾸려면 configs/model_settings.json 을 고치거나
# 환경변수 SOLAR_MODEL · SOLAR_REASONING_EFFORT 를 주세요. 실제로 쓴 값은
# report/generation_run.json 에 그대로 기록됩니다.
# ---------------------------------------------------------------------------
_MS = json.loads((ROOT / "configs" / "model_settings.json")
                 .read_text(encoding="utf-8"))

MODEL = os.environ.get("SOLAR_MODEL", "").strip() or _MS["model"]
TEMPERATURE = float(os.environ.get("SOLAR_TEMPERATURE", "") or _MS["temperature"])
REASONING_EFFORT = (os.environ.get("SOLAR_REASONING_EFFORT", "").strip()
                    or _MS["reasoning_effort"])
if REASONING_EFFORT.lower() in ("none", "off", "null"):
    REASONING_EFFORT = None

# reasoning 토큰은 max_tokens 예산에서 빠진다. 수준을 올려 놓고 예산을
# 그대로 두면 모델이 예산을 전부 생각하는 데 쓰고 본문 0자를 돌려준다.
# 그래서 수준에 맞는 최소 예산까지 **자동으로 올린다.** 사람이 두 값을
# 같이 바꾸는 걸 기억하게 만들면 언젠가 잊는다.
MAX_TOKENS = int(os.environ.get("SOLAR_MAX_TOKENS", "") or _MS["max_tokens"])
_floor = _MS["min_max_tokens_by_reasoning"].get(REASONING_EFFORT or "minimal")
if _floor and MAX_TOKENS < _floor:
    print(f"  [설정] reasoning_effort={REASONING_EFFORT!r} 이므로 "
          f"max_tokens 를 {MAX_TOKENS} -> {_floor} 로 올립니다. "
          f"(추론 토큰이 이 예산에서 빠집니다)")
    MAX_TOKENS = _floor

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
  stated in the figure descriptions you were given. Never describe a figure you
  were not given a description for.
- When you are told to reproduce a table, copy every row and every cell exactly
  as given. Never summarise a table into prose, never replace a number with a
  phrase such as "count holds" or "see the CSV", and never drop rows. If a table
  has four rows, your table has four rows.
- A figure caption line never counts toward the word limit and must never be
  dropped to stay inside it. If you are short of words, cut prose, not a
  figure or its caption.
- Every table must be preceded by its own caption line, on a line of its own,
  of the form **Table - what this table shows.** A table with no caption is
  incomplete. Do not number tables yourself; write the dash form and the build
  numbers them.
- Cite a repository file path only when it tells the reader where to check a
  number, at most once per section, and never invent one: write only a path
  that appears in the material you were given. Do not repeat the same path in
  several sections.
- Never write the word EVIDENCE, and never name an internal key such as
  network_size, key_finding, relation_types_table or metadata.filters. The
  reader cannot see those. Cite a repository FILE path instead, for example
  `experiment/results/run_metadata.json`.
- Write no Hangul anywhere, not one character. Some source material is in
  Korean; translate ALL of it, including counts and units written with Korean
  characters, for example "9종" becomes "nine" and "쌍" becomes "pairs". The
  report is checked for Hangul and a single character fails it.
- Output GitHub-flavoured Markdown. No preamble, no "Here is", no closing remarks.
- Start directly with the section heading you were asked for.
- Tables and figures first, interpretation in one or two sentences after them.
- Keep paragraphs to three sentences or fewer."""

# 어느 절에 어느 그림이 들어가야 하는가.
# 모델에게 캡션을 맡기면 재생성할 때마다 다른 그림 하나가 빠진다.
# 네 번 겪었다. 프롬프트로는 고쳐지지 않는다. 여기에 선언해 두고
# fix_figure_numbers.py 가 빠진 캡션을 채운다. 캡션은 창작이 아니라
# 그림 설명의 전사이므로 코드가 만들어도 된다 - 참고문헌과 같다.
FIGURE_PLACEMENT = {
    "3": ["fig6_link_map.png"],
    "4": ["fig1_target_network.png", "fig2_pair_heatmap.png"],
    "5": ["fig7_two_directions.png"],
    "6": ["fig8_string_network.png"],
    "7": ["fig4_psychiatric.png"],
    "8": ["fig9_two_sources.png"],
    "9": ["fig5_pharmacogenomics.png"],
}

# 절마다 반드시 표로 찍혀야 하는 EVIDENCE 키.
# 프롬프트가 길어지면 모델이 끝쪽 지시를 조용히 버린다. 실제로 4장에
# 세 유형 설명을 더했더니 민감도 표가 통째로 사라졌는데 종료코드는 0
# 이었다. evidence 목록에서 추론하면 9장의 literature_table 처럼
# 인용 맥락으로만 쓰는 키를 오탐한다. 그래서 손으로 선언한다.
REQUIRED_TABLES = {
    "1": ["chemicals_summary", "aop_skeleton_table"],
    "2": ["databases_table"],
    "3": ["relation_types_table", "mapping_audit_table"],
    "4": ["top_pairs_table", "cross_class_table", "sensitivity_table"],
    "5": ["endpoint_first_table"],
    "6": ["string_table", "link_prediction_table", "link_prediction_top"],
    "7": ["psychiatric_table"],
    "8": ["psychiatric_sources_table", "registry_caveat_table"],
    "9": ["pgx_table"],
    "10": ["attempt_log"],
    "11": ["coverage_table"],
    # 12장(참고문헌)은 번호 목록으로 쓴다. 표가 아니므로 넣지 않는다.
    # 편수는 check_provenance.py 가 따로 센다.
}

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
     "experiment was performed. The level-1 heading is the report title. "
     "The title must agree with the finding: most pairs that share an "
     "adverse outcome share NO target protein. A title containing the "
     "words 'Shared Targets' therefore states the opposite of the "
     "result and is wrong. Name the convergence on the outcome, or the "
     "absence of shared targets, or both. The level-1 heading is the title "
     "itself. Put the authorship line and the date on their own lines "
     "under it, then the abstract. Do not label them 'Title:'."),

    # AOP 부재를 적고 끝내면 "없더라" 로 끝난다. 교수자 파이프라인의
    # 중심 개념이 AOP 이므로, 모은 근거로 후보 뼈대를 제시하고 비어 있는
    # 칸을 드러내는 데까지 간다. 빈 칸이 이 분석의 한계를 가장 정직하게
    # 보여 준다.
    ("1", "Scope and target adverse outcome", 1.0,
     ["metadata", "chemicals_summary", "aop_skeleton_table",
      "aop_skeleton_note", "figures"],
     "State the target adverse outcome and why it was chosen from the data "
     "rather than from an AOP-Wiki ID. Name the two converging initiating "
     "events and how many substances each covers. Reproduce EVIDENCE: "
     "chemicals_summary, including its table of substance counts by drug "
     "class. "
     # 373 -> 320 단계에서 빠진 33 을 '320 에서 뺐다' 고 쓴 적이 있다.
     # 숫자는 맞지만 단계가 틀렸다. 사슬을 순서대로 주고 그대로 쓰게 한다.
     "When you give the narrowing, follow this order exactly and do not "
     "rearrange it: 373 INCB table rows, of which 33 carry no usable "
     "structure, leave 320 unique compounds; 251 of those are in ChEMBL; the "
     "selection rule leaves 42. Do not attach the 33 to any step other than "
     "the first. "
     "Mention that no AOP-Wiki AOP exists for this "
     "outcome (see metadata.known_gaps) and that this is a finding, not a gap "
     "in the work. "
     "Then reproduce EVIDENCE: aop_skeleton_table and follow EVIDENCE: "
     "aop_skeleton_note in at most four sentences. Call it a candidate "
     "skeleton and a proposal every time you name it; never call it an AOP "
     "this project established. Name the empty step and say what is missing "
     "there. "
     "Include exactly one figure here, as its own bold caption line naming "
     "its source path: fig11_aop_skeleton.png. Write it as a caption line, "
     "never as a markdown image."),

    ("2", "Databases used", 1,
     ["databases_table", "metadata"],
     "Reproduce the databases table exactly as given. Add two sentences: which "
     "database answered which kind of question, and one sentence naming the "
     "layer that ChEMBL could not support and which database replaced it "
     "(see metadata.known_gaps)."),

    ("3", "Linking method", 1.5,
     ["relation_types_table", "relation_types_note", "mapping_audit_table",
      "metadata", "figures"],
     "Start from EVIDENCE: relation_types_table, which lists every kind of "
     "link in the dataset. Reproduce that table. Obey relation_types_note "
     "exactly: describe the data as a substance node with four separate "
     "branches recorded by different databases, and state explicitly that no "
     "edge joins a pathway to an adverse outcome, so the pathway branch does "
     "not reach the outcome. Do not present the identifier chain as one "
     "continuous causal path. Then reproduce the mapping audit table exactly. "
     "Then explain, in at most three sentences, the filters in metadata.filters "
     "and why each exists. State the species policy. Include figure "
     "experiment/figures/fig6_link_map.png with a caption giving its source "
     "path, and reference fig1_target_network.png."),

    ("4", "Results: network and candidate combinations", 2.5,
     ["network_size", "network_summary", "top_pairs_table", "cross_class_table",
      "blind_spot", "sensitivity_table", "sensitivity_note",
      "metadata", "figures"],
     "This is the core section. Report the network size from EVIDENCE: "
     "network_size, which gives the exact node breakdown and totals. Some "
     "tables below are samples of a larger set and say so in bold; never "
     "write that the rows you can see are the only ones. Give the ranked pair "
     "table. Then state the key finding in metadata.key_finding: the "
     "benzodiazepine-opioid combination shares zero target genes and is ranked "
     "last by shared-target counting, yet converges on the same adverse outcome "
     "and shares pharmacokinetic genes. Give the blind-spot table. State plainly "
     "that layer scores are reported separately and never summed, and why. "
     # 교수자 파이프라인 11쪽은 상호작용을 상가·상승·길항 세 유형으로 나눈
     # 뒤, 현재 DB 로는 세 유형을 구분할 수 없으므로 기본 지표를 중립적인
     # '상호작용'(공통 노드 수)으로 둔다고 했다. 보고서는 synergy 를
     # 부정만 했지 세 유형을 이름 붙이거나 지표 선택의 근거로 잇지 않았다.
     # 지표를 정의하는 자리에서 세 문장으로 못박게 한다.
     "In three sentences: toxicology distinguishes additive, synergistic "
     "(potentiating) and antagonistic interaction, and this analysis assigns "
     "no pair to any of them; separating them needs a dose-response "
     "measurement of the mixture against the effect expected from each "
     "substance alone, and no database used here records mixture "
     "measurements; the metric reported is therefore interaction in the "
     "neutral sense of how many nodes two substances share. Never call a "
     "pair additive, synergistic or antagonistic. "
     "Include exactly two figures here, each as its own bold caption line "
     "naming its source path: fig1_target_network.png, then "
     "fig2_pair_heatmap.png. Write every figure as a caption line, never as "
     "a markdown image. Do not mention fig3 or fig7 in this part. "
     "MANDATORY, and never omitted however long this instruction runs: "
     "reproduce EVIDENCE: "
     "sensitivity_table under a short sub-heading on robustness, and say in at "
     "most three sentences what it tests: the shared adverse outcomes include "
     "both narrow MeSH terms such as Apnea and broad ones such as Respiratory "
     "Tract Diseases, so the table re-counts the zero-target pairs after "
     "removing the broad categories. State whether the count holds. Use "
     "metadata.key_finding.not_claimed to state plainly what this analysis "
     "does NOT establish."),

    # W8-2 교안은 chemical-first 와 endpoint-first 를 모두 탐색하라고 한다.
    # 4장 끝에 붙였더니 모델이 긴 프롬프트의 마지막 지시(그림)를 계속
    # 빠뜨렸다. 독립된 기여이므로 절을 따로 둔다.
    ("5", "Searching from the outcome", 1,
     ["endpoint_first_table", "endpoint_first_note", "figures"],
     "This section reports the second search direction. The rest of the "
     "report starts from substances; this starts from the adverse outcome and "
     "works back to the proteins. Open with one sentence saying so. Reproduce "
     "the endpoint-first table exactly, every row. Then state the result: "
     "every protein reached is bound by one drug class only, so this "
     "direction reaches the same conclusion as the target-first direction by "
     "an independent route. State the limit in its own sentence beginning "
     "'Limit:'. Finish with exactly one figure, written as a bold caption "
     "line beginning '**Figure.**' and naming the source path "
     "experiment/figures/fig7_two_directions.png, describing both of its "
     "panels. Keep the whole section under one page."),

    # 한 절에 생각 둘을 넣으면 Solar 가 뒤의 것을 통째로 빠뜨린다. 두 번
    # 겪었다. 프롬프트를 강하게 쓰는 것으로는 고쳐지지 않았다.
    # 한 절 = 한 생각 = 한 그림으로 둔다.
    # STRING 과 링크 예측은 같은 주장을 서로 다른 방법으로 검사한다.
    # STRING: 공유되지 않는 단백질들이 그래도 연관되는가 -> 아니다.
    # 링크 예측: 표적이 그저 기록되지 않았을 뿐인가 -> 아니다.
    # 둘 다 음성이고, 두 음성이 같은 결론을 받친다. 한 절에 둔다.
    ("6", "Two independent checks of the zero-shared-target finding", 1.8,
     ["string_table", "string_note", "string_unresolved",
      "link_prediction_table", "link_prediction_top", "link_prediction_note",
      "figures"],
     "Section 4 found that 48 human pairs share an adverse outcome and zero "
     "target proteins. Two objections to that finding can be tested, and this "
     "section tests both. Open by naming them in two sentences: proteins that "
     "are not shared may still be functionally linked, and the targets may "
     "simply not be recorded yet. "
     "FIRST CHECK, STRING. Reproduce the STRING table exactly, every row. "
     "Then use string_note for the settings, the result, how to read it and "
     "what is not claimed. The distinction between a text-mining edge and an "
     "experimental or curated one is the point, so state it plainly and do "
     "not soften it. Name the unresolved protein from string_unresolved and "
     "say its absence is a property of the search, not of biology. Then one "
     "figure, a bold caption line beginning '**Figure.**' naming the source "
     "path experiment/figures/fig8_string_network.png. "
     "SECOND CHECK, link prediction. Under its own short sub-heading, follow "
     "EVIDENCE: link_prediction_note. Give the method and the matrix size in "
     "one sentence, say why group targets were excluded in one sentence, and "
     "report the validation AUCs against the popularity baseline and random. "
     "MANDATORY, and never omitted however long this instruction runs: "
     "reproduce EVIDENCE: link_prediction_table in full, with the p-values, "
     "and say in at most three sentences that the observed overlap does not "
     "exceed the random expectation, that the apparent complete overlap at "
     "the top 10 cut-off is an artefact of a 26-protein pool, and that "
     "database incompleteness therefore does not explain the zero-shared-"
     "target finding. Give EVIDENCE: link_prediction_top as the highest "
     "scoring candidate edges and label them predictions, never records. "
     "State that only 14 of the 48 pairs are testable and why. Then one "
     "figure, a bold caption line beginning '**Figure.**' naming the source "
     "path experiment/figures/fig10_link_prediction.png. "
     "CLOSE in one sentence: both checks return a negative result, and two "
     "negatives from independent methods support the separate-route reading. "
     # 'experiment/results/string_note' 를 's15_string.csv' 로 바꿔 쓴 적이
     # 있다. 옆 번호 파일이 보이면 모델이 번호를 맞춰 지어낸다.
     "Name a file path only if that exact path appears in the EVIDENCE given "
     "to you. Never adjust a file name to match a neighbouring one and never "
     "invent a path."),

    ("7", "Psychiatric association", 0.8,
     ["psychiatric_table", "s10_summary", "integration_note", "figures"],
     "Open with integration_note: state that psychiatric outcomes are node "
     "types in the same network, give the node and pair counts, and say "
     "plainly that these counts are kept separate from the respiratory-outcome "
     "count and never added to it. Reproduce the psychiatric table exactly, "
     "every row. Then summarise the associations. State how "
     "many CTD rows were excluded because their DirectEvidence was "
     "'therapeutic' rather than 'marker/mechanism', and why mixing them would "
     "invert the direction of the claim. Add one sentence saying that a CTD "
     "association count reflects how much a substance has been studied, not "
     "patient incidence or risk. Finish with exactly one figure, a bold "
     "caption line beginning '**Figure.**' naming the source path "
     "experiment/figures/fig4_psychiatric.png."),

    ("8", "A second source for the psychiatric signal", 1,
     ["psychiatric_sources_table", "psychiatric_sources_note",
      "registry_caveat_table", "figures"],
     "This section sets ClinicalTrials.gov, a registry used nowhere else in "
     "this report, beside the CTD evidence of the previous section. Follow "
     "psychiatric_sources_note. The crucial sentence, which must appear in "
     "your own words and must not be softened, is that a condition listed by "
     "a registered study is NOT evidence that the substance causes it: the "
     "drug may be the treatment under test, or the study may simply enrol "
     "that population. Reproduce the two-source table exactly, then the "
     "registry-caveat table exactly. Finish with exactly one figure, a bold "
     "caption line beginning '**Figure.**' naming the source path "
     "experiment/figures/fig9_two_sources.png. Keep this under one page."),

    ("9", "Inter-individual variability", 1.2,
     ["pgx_table", "s10_summary", "literature_table", "integration_note",
      "pgx_association_note", "figures"],
     "Reproduce the pharmacogenomics table exactly, every row. Then summarise "
     "the layer. Use integration_note to say that "
     "variant alleles are node types in the same network and how many pairs "
     "share one. Lead with the CODEINE and CYP2D6 Level 1A annotation and "
     "explain that ultrarapid metabolisers convert codeine to morphine faster, "
     "reaching the same adverse outcome as the pharmacodynamic layer. Cite R8 "
     "and R9 by author and year, not by reference id. State that most "
     "annotations are level 3 or 4, and that a low-level annotation is not a "
     "clinical conclusion. Distinguish plainly between what ClinPGx recorded "
     "(the annotation) and what is interpretation (that this produces a "
     "different outcome in a given person). Finish with exactly one figure, "
     # 다른 절과 캡션 형식이 달라 혼자 파일명으로 시작하고 출처를 괄호로
     # 적었다. 지시가 '캡션과 함께 넣어라' 뿐이어서 모델이 알아서 썼다.
     "written as a bold caption line beginning '**Figure.**' followed by a "
     "sentence describing what the figure shows - never the file name - and "
     "ending with 'Source: `experiment/figures/fig5_pharmacogenomics.png`.' "
     "Write it as a caption line, never as a markdown image."),

    ("10", "Attempts, mistakes and improvements", 1,
     ["attempt_log"],
     "Select the EIGHT most instructive entries from the attempt log. Render "
     "them as one table with columns: What was tried, What happened, What it "
     "taught, What changed. Prefer entries where a wrong result was caught and "
     "corrected over entries that merely record a successful step. Translate "
     "the Korean entries into English. Do not invent entries."),

    ("11", "Limitations and what is not shown", 1.0,
     ["metadata", "coverage_table", "coverage_note"],
     # known_gaps 를 '뼈대'라고만 적었더니 분량이 모자랄 때 모델이 뒤쪽
     # 항목을 조용히 버렸다. 항목마다 한 문장을 요구하고, 버리지 말고
     # 줄이라고 적는다. 두 한계는 교안(W6-1 Expression Atlas, W10-2
     # Reactome)에서 온 것이라 특히 빠지면 안 된다.
     "Cover EVERY entry in metadata.known_gaps, one sentence each, in that "
     "order. If space is short, shorten sentences; never drop an entry. "
     "Two of them must appear in full and must not be merged with anything "
     "else: (a) tissue expression of the target proteins was never checked, "
     "and (b) Reactome evidence is pathway membership only, not verified "
     "reaction records. For (a) write that this is unchecked, never that the "
     "proteins are absent or not expressed - the analysis queried no "
     "expression database, so it can state nothing either way. "
     "Say each limitation once; if two entries overlap, merge them into one "
     "sentence rather than repeating the point. "
     "Reproduce the coverage table "
     "exactly, every row, and obey coverage_note. The record-loss table "
     "is in the linking-method section; refer to it in words, do not "
     "repeat it here. Add: species mismatch, the fact "
     "that CTD association counts reflect how much a substance has been studied "
     "rather than how dangerous it is, that binding-only measurements are not "
     "evidence of inhibition, and that mixture toxicity was never measured in "
     "this project. Bullet points are acceptable here. Do not delete this "
     "section to save space."),

    # 9장은 모델을 거치지 않는다. 서지정보는 생성이 아니라 전사이고,
    # 맡겼더니 10번의 저널을 9번 것으로 바꿔 적었다(Clinical Toxicology ->
    # Forensic Science International). build_context.bibliography() 가 만든다.
    ("12", "References", 1, ["bibliography"], None),
]


def verbatim_section(num, title, keys, ctx):
    """모델을 거치지 않고 근거를 그대로 쓰는 섹션.

    참고문헌처럼 '지어낼 여지가 있으면 안 되는' 내용에 쓴다.
    """
    body = "\n\n".join(ctx[k] for k in keys if k in ctx)
    return f"## {num}. {title}\n\n{body}"


def prompt_for(num, title, pages, keys, task, ctx, skill_text):
    # 쪽 수로 말하면 모델이 맞추지 못한다. 단어로 바꿔 말한다.
    # 11pt 한 쪽에 표와 그림이 섞이면 산문은 대략 200 단어다.
    words = int(pages * 165)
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

HARD LENGTH LIMIT: at most {words} words of prose in this section, not counting table rows and caption lines. This is a cap, not a target: write fewer if the evidence needs fewer. Say each thing once. Do not restate in prose a number the reader can read in the table beside it.
Begin with the heading. For section 0 the first line is "# " followed by the
report's OWN title - a real title that names the finding. Never write the words
"Title and one-line summary", and never write a separate "Title:" line: the
heading IS the title. For every other section use "## {num}. ".
"""


# 한글 조각 검출. 시행착오 기록이 한국어라 번역이 새면 제출 조건에 걸린다.
HANGUL = re.compile(r"[\uac00-\ud7a3]+")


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
                print(f"  [{num}] 건너뜀 (기존 사용)", flush=True)
                continue
        # task 가 None 이면 모델을 부르지 않는다. 참고문헌이 그런 경우다.
        if task is None:
            path.write_text(verbatim_section(num, title, keys, ctx) + "\n",
                            encoding="utf-8")
            print(f"  [{num}] {title:42s} 모델 비경유 (코드 생성)", flush=True)
            continue
        p = prompt_for(num, title, pages, keys, task, ctx, skill_text)
        t0 = time.time()
        # 게이트웨이가 504 를 돌려주는 일이 실제로 있었다. 재현 시험에서
        # 0장이 그렇게 날아갔는데, 한 번 실패하면 그 절을 건너뛰고 나머지를
        # 그대로 써서 '제목 없는 보고서'가 조용히 만들어졌다. 되살릴 수 있는
        # 실패는 되살리고, 되살리지 못하면 아래에서 종료코드로 알린다.
        r = None
        for attempt in range(1, 4):
            try:
                r = complete(p, system=SYSTEM, temperature=TEMPERATURE,
                             max_tokens=MAX_TOKENS, timeout=600,
                             reasoning_effort=REASONING_EFFORT)
                break
            except Exception as exc:
                msg = str(exc)
                last = exc
                transient = any(c in msg for c in
                                ("502", "503", "504", "429", "timed out", "timeout"))
                if attempt < 3 and transient:
                    wait = 5 * attempt
                    print(f"  [{num}] 일시 실패({msg[:60]}) - {wait}초 후 재시도 {attempt}/2")
                    time.sleep(wait)
                    continue
                break
        if r is None:
            print(f"  [{num}] 실패: {last}", flush=True)
            log.append({"section": num, "error": str(last)})
            continue
        dt = time.time() - t0
        text = r["text"].strip()

        # 빈 응답과 잘린 응답을 **그냥 쓰지 않는다.**
        # 이 저장소에서 같은 모양의 실패가 세 번 있었다. 날짜가 어긋나
        # read() 가 []를 돌려준 것, 504 가 (not generated) 를 남긴 것,
        # 그리고 reasoning 을 켰을 때 모델이 본문 0자를 돌려준 것이다.
        # 앞의 둘은 막아 놨는데 이건 파일이 '존재'하므로 모든 검사를
        # 통과해 빈 절이 그대로 제출될 수 있었다.
        if r.get("finish_reason") == "length":
            u0 = r.get("usage") or {}
            print(f"  [{num}] 잘렸습니다 (finish=length, max_tokens={MAX_TOKENS}). "
                  f"본문을 쓰지 않습니다. (토큰 소모: "
                  f"입력 {u0.get('prompt_tokens', 0):,} · "
                  f"출력 {u0.get('completion_tokens', 0):,})", flush=True)
            log.append({"section": num, "error": "truncated (finish_reason=length)",
                        "usage": u0, "finish_reason": "length", "wasted": True})
            continue
        if len(text) < 200:
            # 빈 응답도 토큰을 쓴다. 추론에 예산을 다 쓰고 본문이 비면
            # 가장 비싼 호출인데 기록이 없어 비용이 보이지 않았다.
            u0 = r.get("usage") or {}
            rt = (u0.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
            print(f"  [{num}] 응답이 {len(text)}자뿐입니다. 본문을 쓰지 않습니다. "
                  f"(토큰은 소모됐습니다: 입력 {u0.get('prompt_tokens', 0):,} · "
                  f"출력 {u0.get('completion_tokens', 0):,} 그중 추론 {rt:,})",
                  flush=True)
            log.append({"section": num,
                        "error": f"empty or too short ({len(text)} chars)",
                        "usage": u0, "finish_reason": r.get("finish_reason"),
                        "wasted": True})
            continue
        # 모델이 코드펜스로 감싸는 경우가 있다. 본문만 남긴다.
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.rstrip().endswith("```"):
                text = text.rstrip()[:-3].rstrip()
        # 한글이 남았으면 한 번 다시 시킨다. 시행착오 기록이 한국어라
        # 번역을 맡기는데, SYSTEM 에 금지 규칙을 넣어도 '9종', '1 µM 이하'
        # 같은 조각이 남았다. 사람이 손으로 고치면 안 되는 부분이므로
        # 모델에게 무엇이 남았는지 보여주고 한 번 더 시킨다.
        left = HANGUL.findall(text)
        if left:
            print(f"       한글 {len(left)}조각 남음 {left[:4]} -> 재시도")
            retry = (p + "\n\nYour previous draft left these Korean "
                     f"fragments: {', '.join(sorted(set(left)))}. "
                     "Rewrite the whole section with every one of them "
                     "translated into English. Change nothing else.")
            try:
                r2 = complete(retry, system=SYSTEM, temperature=TEMPERATURE,
                              max_tokens=MAX_TOKENS, timeout=600,
                              reasoning_effort=REASONING_EFFORT)
                t2 = r2["text"].strip()
                if t2 and not HANGUL.search(t2):
                    text, r = t2, r2
                    print("       재시도 성공")
                else:
                    print("       재시도에도 남음. 검사가 잡는다.")
            except Exception as exc:
                print(f"       재시도 실패: {exc}")

        path.write_text(text, encoding="utf-8")
        u = r.get("usage") or {}
        print(f"  [{num}] {title[:38]:40s} {len(text):6d}자 "
              f"{dt:5.1f}초 finish={r.get('finish_reason')}", flush=True)
        log.append({"section": num, "title": title, "chars": len(text),
                    "seconds": round(dt, 1), "model": r.get("model"),
                    "usage": u, "finish_reason": r.get("finish_reason")})

    parts, missing = [], []
    for num, title, *_ in SECTIONS:
        f = SECTIONS_DIR / f"{num}.md"
        if f.exists():
            parts.append(f.read_text(encoding="utf-8").strip())
        else:
            missing.append(f"{num}. {title}")
            parts.append(f"## {num}. {title}\n\n*(not generated)*")
    md = "\n\n".join(parts) + "\n"

    # 절이 하나라도 비면 **제출본을 덮지 않는다.**
    # 크레딧 소진(HTTP 402)으로 12개 절이 전부 실패했을 때, 예전 코드는
    # '(not generated)' 로 채운 3,895자짜리 파일로 멀쩡한 보고서를
    # 덮어썼다. 재현하려던 사람이 제출본을 잃는다.
    if missing:
        broken = OUT / "final_report.INCOMPLETE.md"
        broken.write_text(md, encoding="utf-8")
        print(f"\n[보호] 생성되지 않은 절이 {len(missing)}개 있어 "
              f"report/final_report.md 를 그대로 두었습니다.")
        print(f"       이번 결과는 {broken.name} 에 따로 적었습니다.")
    else:
        (OUT / "final_report.md").write_text(md, encoding="utf-8")

    # 게이트웨이가 알려 주는 모델 설정을 생성할 때마다 받아서 남긴다.
    # 외워서 적으면 모델이 바뀔 때 틀린 값이 조용히 남는다.
    try:
        gw = model_info(MODEL)
    except Exception as exc:                                 # noqa: BLE001
        gw = {"error": f"조회 실패: {exc}"}

    # 절 기록은 **덮지 않고 합친다.**
    # 예전에는 이번에 만든 절만 적었다. 그래서 한 절만 다시 만들면 나머지
    # 12개의 기록이 사라지고, 보고서를 어떤 설정으로 만들었는지 알 수
    # 없게 됐다. 재현하려는 사람이 가장 먼저 볼 파일인데 그랬다.
    run_file = OUT / "generation_run.json"
    prev = {}
    if run_file.exists():
        try:
            old_rec = json.loads(run_file.read_text(encoding="utf-8"))
            prev = {str(x.get("section")): x for x in old_rec.get("sections", [])}
        except Exception:                                    # noqa: BLE001
            prev = {}
    for entry in log:
        prev[str(entry.get("section"))] = entry
    merged = [prev[k] for k in sorted(prev, key=lambda x: int(x) if x.isdigit() else 99)]
    this_run = sorted((str(e.get("section")) for e in log),
                      key=lambda x: int(x) if x.isdigit() else 99)

    (OUT / "generation_run.json").write_text(
        json.dumps({"generated": datetime.date.today().isoformat(),
                    "sections_generated_this_run": this_run,
                    "model": MODEL,
                    # 호출할 때 실제로 보낸 값. 바꾸면 결과가 달라지므로
                    # 재현하려는 사람이 그대로 맞출 수 있게 전부 적는다.
                    "request_settings": {
                        "temperature": TEMPERATURE,
                        "reasoning_effort": REASONING_EFFORT,
                        "max_tokens": MAX_TOKENS,
                    },
                    # 게이트웨이가 보고한 모델 한계. 요청 설정과 다르다.
                    "gateway_model_info": gw,
                    "determinism_note": (
                        "temperature 0 이어도 이 게이트웨이는 같은 프롬프트에 "
                        "다른 글을 돌려준다. 글자 단위 재현은 되지 않는다. "
                        "재현 대조는 수치와 필수 요소로 한다."),
                    "temperature": TEMPERATURE,
                    "sections": merged,
                    "context_counts": ctx.get("_counts")},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    # 이번 실행이 쓴 토큰을 합쳐서 보여 준다. 크레딧이 한정돼 있으면
    # 얼마를 썼는지 바로 알아야 한다. 버려진 호출을 따로 센다.
    ti = to = tr = 0
    wi = wo = 0
    for e in log:
        u = e.get("usage") or {}
        ti += u.get("prompt_tokens", 0)
        to += u.get("completion_tokens", 0)
        tr += (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        if e.get("wasted"):
            wi += u.get("prompt_tokens", 0)
            wo += u.get("completion_tokens", 0)
    if ti or to:
        print(f"\n토큰  입력 {ti:,} · 출력 {to:,} (추론 {tr:,}) · 합계 {ti + to:,}")
        if wi or wo:
            print(f"      그중 버려진 호출: 입력 {wi:,} · 출력 {wo:,} "
                  f"= {wi + wo:,} 토큰이 결과 없이 소모됐습니다.")

    if not missing:
        print(f"\nreport/final_report.md  {len(md)} 자")
    if missing:
        print("\n[중단] 생성되지 않은 절이 있습니다. 보고서를 완성본으로 쓰지 마세요:")
        for x in missing:
            print("   -", x)
        print("  해당 절만 다시 만들려면: python report/build_report.py "
              + " ".join(x.split(".")[0] for x in missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv))
