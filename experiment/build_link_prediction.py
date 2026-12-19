# -*- coding: utf-8 -*-
"""물질-단백질 이분 그래프에서 **아직 기록되지 않은 결합**을 예측한다.

왜 하는가
---------
보고서의 중심 주장은 "공통 표적이 0개인데 같은 유해결과를 공유하는 쌍이
48개 있다" 이다. 여기에는 반론이 하나 가능하다. **정말로 경로가 다른 게
아니라, ChEMBL 이 아직 기록하지 않았을 뿐 아닌가?**

이 스크립트가 그 반론을 검사한다. 관측된 결합만으로 이분 그래프를 만들고,
비어 있는 칸에 점수를 매겨 "있을 법한데 기록되지 않은 결합"을 고른다.
그 다음 48쌍에 **잠재 공통 표적**이 예측되는지 본다.

  예측된다  -> 경로가 다르다는 결론이 약해진다. 검증할 가설이 생긴다.
  예측 안 됨 -> 기록 부족이 아니라 정말 다른 경로라는 결론이 강해진다.

어느 쪽이 나와도 결과다. 이것은 **가설 생성**이지 결합의 증명이 아니다.

왜 특정 표적만 쓰는가
--------------------
`attempt_log` 1번과 보고서 표 14 첫 줄에 적힌 것과 같은 이유다. 그룹
표적(COMPLEX GROUP/FAMILY)은 GABA-A 하나가 16개 소단위로 쪼개져 있어,
GABA-A 에 작용하는 물질 18종이 **모두 똑같은 16개**를 가진다. 이 블록을
넣으면 그 18종끼리 유사도가 1.0 이 되어 예측이 전부 그 블록 안에서만
나온다. 보고서가 `shared_genes_specific` 과 `shared_genes_group` 을 나눈
것과 같은 기준으로, 여기서도 특정 표적만 쓴다.

점수
----
이분 그래프에서 물질 s 와 단백질 p 사이의 길이 3 경로 s -> p' -> s' -> p
를 센다. "나와 표적을 공유하는 물질이 결합하는 단백질" 이라는 뜻이다.

  CN   경로 수
  AA   경로마다 1/log(중간 물질의 표적 수) 로 가중. 아무 데나 결합하는
       물질이 만드는 경로를 덜 믿는다.
  PA   deg(s) x deg(p). 인기만 보는 기준선. AA 가 이것보다 나아야 한다.

검증
----
관측된 간선 하나를 빼고(leave-one-out) 나머지로 점수를 매겨, 뺀 간선이
비어 있는 칸들보다 높은 점수를 받는 비율을 센다. 평균이 AUC 다.
무작위면 0.5 다.
"""
from __future__ import annotations

import csv
import math
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"


def read(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def build_matrix() -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """사람 + 특정 표적만으로 이분 그래프를 만든다."""
    subs: dict[str, set[str]] = defaultdict(set)
    prots: dict[str, set[str]] = defaultdict(set)
    for e in read(RES / "edges.csv"):
        if e["target_type"] != "protein":
            continue
        if "Human" not in e["protein_species"]:
            continue
        if e["target_specificity"] != "yes":
            continue
        gene = e["gene_symbol"] or e["target"]
        if not gene:
            continue
        subs[e["source"]].add(gene)
        prots[gene].add(e["source"])
    return dict(subs), dict(prots)


def score_all(subs, prots, skip: tuple[str, str] | None = None):
    """비어 있는 칸(그리고 skip 으로 뺀 칸)에 점수를 매긴다."""
    sub_deg = {s: len(v - ({skip[1]} if skip and skip[0] == s else set()))
               for s, v in subs.items()}
    out: dict[tuple[str, str], dict[str, float]] = {}
    for s in subs:
        ns = subs[s] - ({skip[1]} if skip and skip[0] == s else set())
        for p in prots:
            np_ = prots[p] - ({skip[0]} if skip and skip[1] == p else set())
            if p in ns:                      # 이미 관측된 칸
                continue
            cn = aa = 0.0
            for other in np_:                # s' : p 에 결합하는 다른 물질
                if other == s:
                    continue
                no = subs[other] - ({skip[1]} if skip and skip[0] == other
                                    else set())
                shared = len(ns & no)        # s 와 s' 가 공유하는 표적 수
                if shared:
                    cn += shared
                    aa += shared / math.log(max(len(no), 2))
            out[(s, p)] = {"CN": cn, "AA": aa,
                           "PA": float(sub_deg.get(s, 0) * len(np_))}
    return out


def auc(subs, prots, method: str) -> tuple[float, int]:
    """관측 간선을 하나씩 빼서 순위를 매긴다."""
    edges = [(s, p) for s, ps in subs.items() for p in ps]
    wins = ties = total = 0
    for s, p in edges:
        sc = score_all(subs, prots, skip=(s, p))
        held = sc.get((s, p))
        if held is None:
            continue
        hv = held[method]
        others = [v[method] for k, v in sc.items() if k != (s, p)]
        if not others:
            continue
        wins += sum(1 for o in others if hv > o)
        ties += sum(1 for o in others if hv == o)
        total += len(others)
    return ((wins + 0.5 * ties) / total if total else 0.0), len(edges)


def main() -> int:
    subs, prots = build_matrix()
    n_edges = sum(len(v) for v in subs.values())
    cells = len(subs) * len(prots)
    print(f"  행렬 물질 {len(subs)} x 단백질 {len(prots)} = {cells} 칸 중 "
          f"{n_edges} 관측 (희소도 {1 - n_edges / cells:.0%})")

    print("\n  leave-one-out 검증 (무작위 = 0.500)")
    aucs = {}
    for m in ("AA", "CN", "PA"):
        a, n = auc(subs, prots, m)
        aucs[m] = a
        print(f"    {m:3s}  AUC {a:.3f}   (간선 {n}개)")

    best = max(aucs, key=aucs.get)
    print(f"  -> 가장 나은 점수: {best}")

    # 전체 예측
    sc = score_all(subs, prots)
    ranked = sorted(sc.items(), key=lambda kv: -kv[1][best])

    rows = [{"substance": s, "gene_symbol": p,
             "score_AA": f"{v['AA']:.3f}", "score_CN": f"{v['CN']:.0f}",
             "score_PA": f"{v['PA']:.0f}",
             "observed_targets_of_substance": len(subs[s]),
             "observed_substances_of_protein": len(prots[p])}
            for (s, p), v in ranked]
    out = RES / "s17_link_prediction.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\n  {out.relative_to(ROOT).as_posix()}  예측 후보 {len(rows)}칸")

    print("\n  상위 예측 10건")
    for r in rows[:10]:
        print(f"    {r['substance']:16s} -> {r['gene_symbol']:10s} "
              f"AA {r['score_AA']:>7s}")

    # --- 핵심 질문: 공통 표적 0쌍에 잠재 공통 표적이 예측되는가 ---
    #
    # 상위 K개만 '예측됨' 으로 본다. 전부를 예측으로 치면 어떤 쌍이든
    # 결국 겹치므로 아무 말도 하지 않는 것과 같다. K 를 바꿔 가며
    # 결과가 뒤집히는지 함께 적는다.
    # 보고서 4장의 48쌍과 같은 정의를 쓴다: human_only, 유해결과를 하나
    # 이상 공유하고, 특정 표적과 그룹 표적이 **둘 다** 0 인 쌍.
    pairs = read(RES / "pair_scores.csv")
    zero = [r for r in pairs
            if r["scope"] == "human_only"
            and int(r["shared_adverse_outcomes"] or 0) > 0
            and int(r["shared_genes_specific"] or 0) == 0
            and int(r["shared_genes_group"] or 0) == 0]
    print(f"\n  공통 표적 0 · 유해결과 공유 쌍 {len(zero)}개 (보고서 4장과 같은 48쌍)")

    byrank: dict[str, list[str]] = defaultdict(list)
    for (s_, p_), _v in ranked:
        byrank[s_].append(p_)

    # 겹침 비율만 보면 안 된다. 단백질이 26개뿐이라 상위 10개씩 뽑으면
    # 아무 쌍이나 우연히 겹친다. 그래서 같은 쌍에 대해 **무작위로 뽑은**
    # 같은 개수의 단백질이 얼마나 겹치는지를 함께 재고(귀무모형),
    # 관측이 그보다 높은지를 본다. 높지 않으면 아무 말도 하지 않는다.
    import random

    def overlap_rate(topk: dict[str, list[str]], K: int) -> tuple[int, int]:
        hit = both = 0
        for r in zero:
            a, b = r["substance_a"], r["substance_b"]
            if a not in topk or b not in topk:
                continue
            both += 1
            if set(topk[a][:K]) & set(topk[b][:K]):
                hit += 1
        return hit, both

    all_prots = sorted(prots)
    rng = random.Random(20261220)
    lines = []
    for K in (3, 5, 10):
        hit, both = overlap_rate(byrank, K)
        # 귀무: 각 물질에게 미관측 단백질 중 K개를 무작위로 준다
        null = []
        for _ in range(200):
            shuffled = {}
            for s_ in byrank:
                pool = [p_ for p_ in all_prots if p_ not in subs.get(s_, set())]
                shuffled[s_] = rng.sample(pool, min(K, len(pool)))
            null.append(overlap_rate(shuffled, K)[0])
        nm = sum(null) / len(null)
        pval = (sum(1 for x in null if x >= hit) + 1) / (len(null) + 1)
        lines.append({"top_k": K, "pairs_testable": both,
                      "observed_pairs_with_shared_prediction": hit,
                      "null_mean": f"{nm:.1f}",
                      "p_value": f"{pval:.3f}"})
        print(f"    상위 {K:2d}개: {both}쌍 중 관측 {hit}쌍 · "
              f"무작위 기대 {nm:.1f}쌍 · p={pval:.3f}")

    out2 = RES / "s17_latent_shared_targets.csv"
    with out2.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lines[0]))
        w.writeheader()
        w.writerows(lines)
    print(f"  {out2.relative_to(ROOT).as_posix()}")

    # FENTANYL + MIDAZOLAM 을 따로 본다. 보고서가 드는 대표 사례다.
    for a, b in (("FENTANYL", "MIDAZOLAM"),):
        if a in byrank and b in byrank:
            ov = set(byrank[a][:10]) & set(byrank[b][:10])
            print(f"\n  {a} + {b}: 상위 10개 예측 교집합 "
                  f"{sorted(ov) if ov else '없음'}")
            print(f"    {a} 상위 5: {byrank[a][:5]}")
            print(f"    {b} 상위 5: {byrank[b][:5]}")
        else:
            missing = [x for x in (a, b) if x not in byrank]
            print(f"\n  {a} + {b}: {missing} 가 특정표적 행렬에 없어 "
                  "예측 대상이 아니다")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
