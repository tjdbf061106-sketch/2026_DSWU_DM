"""등록부의 연구 조건과 CTD 의 문헌 연관을 나란히 둔다.

파이프라인 12쪽은 정신질환 분석에 "CTD 질환 문헌 + ClinicalTrials.gov
연구 조건" 을 쓰라고 한다. 지금까지 정신질환 층은 CTD 한 곳뿐이었다.

두 자료는 같은 것을 말하지 않는다. 이것이 이 분석의 요점이다.

    CTD          논문에 보고된 화학물질-질환 연관.
                 marker/mechanism 이면 유해 쪽, therapeutic 이면 치료 쪽.
    등록부        스폰서가 사람을 대상으로 무엇을 연구하기로 등록했는가.
                 조건이 '우울증' 이라고 해서 약이 우울증을 일으킨다는
                 뜻이 전혀 아니다. 그 약으로 우울증을 치료하려는
                 연구이거나, 우울증 환자를 대상으로 한 연구일 수 있다.

따라서 등록부 조건을 유해 근거로 쓰지 않는다. 맥락으로만 쓴다.
두 자료가 겹치는 지점 - 문헌이 연관을 보고했고 사람 대상 연구도
등록된 물질-질환 - 만 따로 센다. 겹친다는 것도 인과가 아니다.

교안 W13-1 의 경고를 숫자로 남긴다.
    등록 != 결과 있음. overallStatus 와 hasResults 는 별개다.
    등록 건수 != 위험의 크기. 많이 연구된 약이 많을 뿐이다.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RES = ROOT / "experiment" / "results"
# 스냅샷 날짜는 configs/data_snapshot.json 한 곳에서 온다.
# 예전에는 datetime.date.today() 로 입력 파일 이름을 만들었다. 수집일과
# 실행일이 같을 때만 돌아갔고, 하루 지나면 파일을 못 찾았는데 read() 가
# 조용히 [] 를 돌려줘서 0 이 적힌 보고서가 생성됐다. 두 날짜를 분리한다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import snapshot_date, raw_path, read_required, read_optional  # noqa: E402

STAMP = snapshot_date()

sys.path.insert(0, str(Path(__file__).resolve().parent))
# 정신질환 패턴은 build_network.py 에 한 번만 둔다. 두 군데 적어 두면
# 한쪽만 고쳐져 CTD 쪽 모집단과 등록부 쪽 모집단이 어긋난다.
from build_network import PSY_PATTERN as PSY


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, cols=None):
    cols = cols or list(rows[0])
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(rows)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).strip()


def main():
    studies = read_required(raw_path("ctgov_studies"))
    lookup = read_required(raw_path("ctgov_lookup"))
    ctd = read_required(raw_path("ctd_diseases"))

    # 1) 등록부: 물질별 정신질환 연구 조건
    reg = defaultdict(set)
    reg_all = defaultdict(set)
    for s in studies:
        for c in s["conditions"].split(";"):
            c = c.strip()
            if not c:
                continue
            reg_all[s["input_name"]].add(c)
            if PSY.search(c):
                reg[s["input_name"]].add(c)

    # 2) CTD: 물질별 정신질환 연관 (유해 방향만)
    ctd_psy = defaultdict(set)
    for r in ctd:
        if r.get("direct_evidence") == "therapeutic":
            continue
        if PSY.search(r.get("disease_name", "")):
            ctd_psy[r["input_name"]].add(r["disease_name"])

    # 3) 두 자료가 겹치는 물질
    rows = []
    for name in sorted(set(reg) | set(ctd_psy)):
        rset = {norm(x) for x in reg.get(name, ())}
        cset = {norm(x) for x in ctd_psy.get(name, ())}
        # 겹친 CTD 용어를 센다. 등록 조건 쪽을 세면 같은 CTD 용어에
        # 여러 조건이 걸려 수가 부풀려진다 (schizophrenia 하나에
        # 'schizophrenia', 'negative symptoms of schizophrenia',
        # 'schizophrenia and predominant negative symptoms' 셋이 걸린다).
        shared = sorted({b for a in rset for b in cset
                         if a == b or a in b or b in a}, key=len)
        rows.append({
            "input_name": name,
            "ctd_psychiatric_terms": len(ctd_psy.get(name, ())),
            "registry_psychiatric_conditions": len(reg.get(name, ())),
            "ctd_terms_corroborated_by_a_study": len(shared),
            "example_corroborated_term": shared[0] if shared else "",
            "registry_examples": ";".join(sorted(reg.get(name, ()))[:4]),
        })
    rows.sort(key=lambda r: (-r["ctd_terms_corroborated_by_a_study"],
                             -r["registry_psychiatric_conditions"],
                             r["input_name"]))
    write(RES / "s14_psychiatric_two_sources.csv", rows)

    # 4) 교안 W13-1 이 경고한 것을 숫자로
    st = Counter(s["overall_status"] for s in studies)
    hr = Counter(s["has_results"] for s in studies)
    comp = [s for s in studies if s["overall_status"] == "COMPLETED"]
    comp_no = [s for s in comp if s["has_results"] == "no"]
    trunc = [r for r in lookup if r["truncated"] == "yes"]
    zero = [r for r in lookup if r["status"] == "no_study"]
    caveat = [
        {"statement": "Studies retrieved", "value": len(studies),
         "reading": "Rows returned by an intervention-field query, not a "
                    "free-text search."},
        {"statement": "Substances with at least one registered study",
         "value": f"{len(lookup) - len(zero)} of {len(lookup)}",
         "reading": "Six substances return zero studies. That is registry "
                    "coverage, not evidence of safety or of disuse."},
        {"statement": "Substances whose result set hit the retrieval cap",
         "value": len(trunc),
         "reading": f"Capped at 600 rows each. Counts above the cap are "
                    f"reported from the registry total, and the retrieved "
                    f"rows for those substances are a subset."},
        {"statement": "Completed studies", "value": len(comp),
         "reading": "Completed is a status field."},
        {"statement": "Completed studies with no posted results",
         "value": f"{len(comp_no)} of {len(comp)} "
                  f"({100 * len(comp_no) / max(1, len(comp)):.0f}%)",
         "reading": "Completion and posted results are separate fields. A "
                    "completed study with no posted results supports no "
                    "statement about an effect, in either direction."},
    ]
    write(RES / "s14_registry_caveats.csv", caveat)

    both = [r for r in rows if r["ctd_terms_corroborated_by_a_study"] > 0]
    print(f"  등록 연구 {len(studies)}행 · 물질 {len(lookup) - len(zero)}/{len(lookup)}")
    print(f"  완료 {len(comp)}건 중 결과 미게시 {len(comp_no)}건 "
          f"({100 * len(comp_no) / max(1, len(comp)):.0f}%)")
    print(f"  정신질환 조건이 등록된 물질 {len(reg)}개 · "
          f"CTD 정신질환 연관 물질 {len(ctd_psy)}개")
    print(f"  두 자료가 같은 용어로 겹치는 물질 {len(both)}개")
    for r in both[:8]:
        print(f"    {r['input_name']:14s} CTD {r['ctd_psychiatric_terms']:>3d} · "
              f"등록 {r['registry_psychiatric_conditions']:>3d} · "
              f"겹침 {r['ctd_terms_corroborated_by_a_study']:>2d}  ({r['example_corroborated_term'][:30]})")
    figure(rows)
    print("  fig9_two_sources.png")
    return 0


def figure(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    top = [r for r in rows if r["ctd_psychiatric_terms"]
           or r["registry_psychiatric_conditions"]][:18]
    y = np.arange(len(top))
    fig, ax = plt.subplots(figsize=(11.6, 7.4))
    h = 0.38
    ax.barh(y - h / 2, [r["ctd_psychiatric_terms"] for r in top], h,
            color="#4C72B0", edgecolor="#222222", linewidth=0.5,
            label="CTD: psychiatric terms reported in the literature "
                  "(adverse direction only)")
    ax.barh(y + h / 2, [r["registry_psychiatric_conditions"] for r in top], h,
            color="#CCB974", edgecolor="#222222", linewidth=0.5,
            label="ClinicalTrials.gov: distinct psychiatric conditions a "
                  "registered study lists")
    for i, r in enumerate(top):
        n = r["ctd_terms_corroborated_by_a_study"]
        if n:
            ax.text(max(r["ctd_psychiatric_terms"],
                        r["registry_psychiatric_conditions"]) + 0.8, i,
                    f"{n} CTD term{'s' if n > 1 else ''} also studied",
                    va="center", fontsize=8, color="#C44E52")
    # 주석이 오른쪽으로 넘치지 않게 축을 넓힌다.
    widest = max(max(r["ctd_psychiatric_terms"],
                     r["registry_psychiatric_conditions"]) for r in top)
    ax.set_xlim(0, widest * 1.42)
    ax.set_yticks(y)
    ax.set_yticklabels([r["input_name"].title() for r in top], fontsize=8.6)
    ax.invert_yaxis()
    ax.set_xlabel("number of distinct psychiatric terms", fontsize=9)
    ax.set_title(
        "Psychiatric signal from two sources that answer different questions\n"
        "CTD records associations reported in papers. The registry records "
        "what sponsors chose to study.\n"
        "A registry condition is NOT evidence that the substance causes it: "
        "the drug may be the treatment\nunder test, or the study may simply "
        "enrol that population.", fontsize=10.4, pad=14)
    ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=True, framealpha=0.95,
              edgecolor="#cccccc", fontsize=8.4)
    fig.tight_layout()
    fig.savefig(ROOT / "experiment" / "figures" / "fig9_two_sources.png",
                dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
