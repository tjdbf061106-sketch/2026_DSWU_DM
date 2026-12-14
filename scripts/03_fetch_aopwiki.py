"""AOP-Wiki에서 대상 AOP의 사건(KE)·관계(KER)·스트레서·AOP network 근거를 수집한다.

물질 리스트와 무관하게 실행할 수 있다. 부작용(AO)에서 거슬러 오르는 쪽의 뼈대를 만든다.

수집하는 것
  1. AOP 개요와 작성 상태            -> aopwiki_aops_<날짜>.csv
  2. AOP별 사건(MIE/KE/AO)           -> aopwiki_events_<날짜>.csv
  3. 사건 사이 관계(KER)와 근거 수준 -> aopwiki_kers_<날짜>.csv
  4. 대표 스트레서                   -> aopwiki_stressors_<날짜>.csv
  5. 사건을 공유하는 다른 AOP        -> aopwiki_event_membership_<날짜>.csv  (AOP network 근거)

모든 행에 source_url 과 retrieved(조회일)를 남긴다.
실행할 때마다 data/sources_manifest.csv 에 행을 자동 추가한다.

인용 가능 여부
  AOP-Wiki 의 author status 에 "do not cite" 가 들어가면 citable=no 로 기록한다.
  citable=no 인 AOP 는 근거로 인용하지 않고 네트워크 구조 설명에만 쓴다.

실행
  python scripts/03_fetch_aopwiki.py                 # configs 의 target.aop_ids 사용
  python scripts/03_fetch_aopwiki.py 10 57 646       # AOP ID 직접 지정
  python scripts/03_fetch_aopwiki.py --dry-run 10    # 받을 목록만 보여주고 저장하지 않음

출처: AOP-Wiki (https://aopwiki.org), CC BY-SA
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup

try:  # 설정이 없어도 CLI 인자로 돌아간다
    import yaml
except ImportError:
    yaml = None

if hasattr(sys.stdout, "reconfigure"):  # 한글 윈도 콘솔에서 깨지지 않게
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "https://aopwiki.org"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "sources_manifest.csv"
TODAY = datetime.date.today().isoformat()
USER_AGENT = "Mozilla/5.0 (DSWU data-mining course project; contact via repository)"

DEFAULT_SLEEP = 1.0   # AOP-Wiki 에 부담을 주지 않도록 호출 간격을 둔다
DEFAULT_RETRIES = 3

# 각 출력 파일이 답하는 질문. sources_manifest.csv 의 question 열에 그대로 들어간다.
QUESTIONS = {
    "aops": "대상 AOP의 제목과 작성 상태는? 근거로 인용해도 되는가?",
    "events": "이 AOP는 어떤 사건(MIE/KE/AO)으로 이루어져 있는가?",
    "kers": "사건 사이의 방향성 관계와 그 근거 수준은?",
    "stressors": "이 AOP의 대표 스트레서로 기록된 물질은?",
    "event_membership": "이 사건을 공유하는 다른 AOP는? (AOP network 구성)",
}


# --------------------------------------------------------------------------- 수집

class FetchError(RuntimeError):
    pass


def fetch(path: str, sleep: float, retries: int) -> BeautifulSoup:
    """AOP-Wiki 페이지 하나를 받는다. 실패를 조용히 넘기지 않는다."""
    url = BASE + path
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                html = resp.read().decode("utf-8", "replace")
            time.sleep(sleep)
            return BeautifulSoup(html, "html.parser")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            last = exc
            print(f"    재시도 {attempt}/{retries}: {path} -> {type(exc).__name__}")
            time.sleep(sleep * attempt)
    raise FetchError(f"{url} 수집 실패: {last}")


def item_rows(soup: BeautifulSoup):
    return [tr for tr in soup.find_all("tr") if tr.get("class") and "item" in tr.get("class")]


def is_citable(author_status: str) -> str:
    """AOP-Wiki 작성 상태로 인용 가능 여부를 판정한다."""
    if not author_status.strip():
        return "unknown"
    return "no" if "do not cite" in author_status.lower() else "yes"


def text(node, default: str = "") -> str:
    return node.get_text(" ", strip=True) if node else default


def parse_aop_page(aop_id: int, soup: BeautifulSoup):
    """AOP 페이지에서 제목, 사건, KER, 스트레서를 뽑는다."""
    url = f"{BASE}/aops/{aop_id}"
    # section 전체를 읽으면 "Title"이라는 라벨과 작성 안내문까지 섞인다. 본문 div 만 읽는다.
    title_section = soup.find("section", id="aop_title")
    title = text(title_section.find("div", class_="section-content")) if title_section else ""

    events, kers, stressors = [], [], []
    event_id_by_title: dict[str, int] = {}

    for tr in item_rows(soup):
        a = tr.find("a", href=re.compile(r"^/events/\d+"))
        if not a:
            continue
        tds = tr.find_all("td")
        if len(tds) < 3:
            continue
        try:
            event_id = int(tds[1].get_text(strip=True))
        except ValueError:
            continue
        ev_title = a.get_text(strip=True)
        event_id_by_title[ev_title] = event_id
        events.append({
            "aop_id": aop_id,
            "event_id": event_id,
            "event_type": tds[0].get_text(strip=True),        # MIE / KE / AO
            "title": ev_title,
            "short_name": tds[3].get_text(" ", strip=True) if len(tds) > 3 else "",
            "source_url": f"{BASE}/events/{event_id}",
            "retrieved": TODAY,
        })

    for tr in item_rows(soup):
        a = tr.find("a", href=re.compile(r"^/relationships/\d+"))
        if not a:
            continue
        label = a.get_text(strip=True)
        if " leads to " not in label:
            continue
        upstream, downstream = label.split(" leads to ", 1)
        tds = tr.find_all("td")
        kers.append({
            "aop_id": aop_id,
            "ker_id": int(a["href"].rstrip("/").split("/")[-1]),
            "upstream_event_id": event_id_by_title.get(upstream, ""),
            "upstream_title": upstream,
            "downstream_event_id": event_id_by_title.get(downstream, ""),
            "downstream_title": downstream,
            "adjacency": tds[1].get_text(strip=True) if len(tds) > 1 else "",
            "evidence": tds[2].get_text(strip=True) if len(tds) > 2 else "",
            "quantitative_understanding": tds[3].get_text(strip=True) if len(tds) > 3 else "",
            "source_url": f"{BASE}{a['href']}",
            "retrieved": TODAY,
        })

    section = soup.find("section", id="prototypical-stressors")
    body = section.find("tbody") if section else None
    if body:
        for a in body.find_all("a"):
            name = a.get_text(strip=True)
            if name:
                stressors.append({
                    "aop_id": aop_id, "stressor": name,
                    "source_url": url, "retrieved": TODAY,
                })
    return title, events, kers, stressors


def parse_event_membership(event_id: int, soup: BeautifulSoup):
    """사건 페이지의 'AOPs Including This Event' 표.

    이 사건을 공유하는 AOP 목록이자, 각 AOP의 작성 상태를 알려 주는 유일한 위치다.
    AOP network 는 이 공유 관계로 만든다.
    """
    rows = []
    for table in soup.find_all("table"):
        head = [th.get_text(strip=True) for th in table.find_all("th")]
        if "Author Status" not in head:
            continue
        for tr in table.find_all("tr")[1:]:
            a = tr.find("a", href=re.compile(r"^/aops/\d+"))
            if not a:
                continue
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            author_status = tds[3] if len(tds) > 3 else ""
            rows.append({
                "event_id": event_id,
                "aop_id": int(a["href"].rstrip("/").split("/")[-1]),
                "aop_name": tds[0] if tds else "",
                "role_in_aop": tds[1] if len(tds) > 1 else "",
                "author_status": author_status,
                "oecd_status": tds[4] if len(tds) > 4 else "",
                "citable": is_citable(author_status),
                "source_url": f"{BASE}/events/{event_id}",
                "retrieved": TODAY,
            })
    return rows


# --------------------------------------------------------------------------- 저장

def write_csv(name: str, fieldnames: list[str], rows: list[dict]) -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"aopwiki_{name}_{TODAY.replace('-', '')}.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  {path.relative_to(ROOT).as_posix():54s} {len(rows):4d} rows")
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def append_manifest(entries: list[dict]) -> None:
    """data/sources_manifest.csv 에 이번 추출을 기록한다. 손으로 적으면 빠지므로 자동화한다."""
    with MANIFEST.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        existing = list(reader)
    used = {r["entry_id"] for r in existing}
    seq = 1
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        for entry in entries:
            while f"SRC{seq:03d}" in used:
                seq += 1
            entry_id = f"SRC{seq:03d}"
            used.add(entry_id)
            writer.writerow({k: "" for k in fieldnames} | entry | {"entry_id": entry_id})
    print(f"  data/sources_manifest.csv 에 {len(entries)}행 기록")


# --------------------------------------------------------------------------- 설정

def load_aop_ids() -> list[int]:
    if yaml is None:
        return []
    for name in ("project.local.yaml", "project.template.yaml"):
        path = ROOT / "configs" / name
        if not path.exists():
            continue
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        ids = (cfg.get("target") or {}).get("aop_ids") or []
        if ids:
            print(f"설정에서 AOP ID를 읽었습니다: configs/{name} -> {ids}")
            return [int(i) for i in ids]
    return []


def load_request_settings() -> tuple[float, int]:
    if yaml is None:
        return DEFAULT_SLEEP, DEFAULT_RETRIES
    path = ROOT / "configs" / "project.local.yaml"
    if not path.exists():
        path = ROOT / "configs" / "project.template.yaml"
    if not path.exists():
        return DEFAULT_SLEEP, DEFAULT_RETRIES
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    req = (cfg.get("collection") or {}).get("request") or {}
    return float(req.get("sleep_between_calls_sec", DEFAULT_SLEEP)), int(req.get("retries", DEFAULT_RETRIES))


# --------------------------------------------------------------------------- 본체

def main() -> int:
    parser = argparse.ArgumentParser(description="AOP-Wiki 수집")
    parser.add_argument("aop_ids", nargs="*", type=int, help="수집할 AOP ID. 생략하면 configs 에서 읽는다")
    parser.add_argument("--dry-run", action="store_true", help="받을 목록만 보여주고 저장하지 않는다")
    parser.add_argument("--no-membership", action="store_true", help="사건별 AOP network 수집을 건너뛴다")
    args = parser.parse_args()

    aop_ids = args.aop_ids or load_aop_ids()
    if not aop_ids:
        print(
            "수집할 AOP ID가 없습니다.\n"
            "  configs/project.local.yaml 의 target.aop_ids 를 채우거나,\n"
            "  python scripts/03_fetch_aopwiki.py 10 57 646 처럼 직접 지정하세요.\n"
            "  대상 AO 선정 기준은 docs/project_plan.md A2 를 참고하세요."
        )
        return 1

    sleep, retries = load_request_settings()
    print(f"AOP {aop_ids} 수집 (호출 간격 {sleep}s, 재시도 {retries}회)")
    if args.dry_run:
        print("  [dry-run] 받을 페이지:")
        for aop in aop_ids:
            print(f"    {BASE}/aops/{aop}")
        print("    + 각 AOP의 사건 페이지 (AOP network 근거)")
        return 0

    aops, events, kers, stressors, membership = [], [], [], [], []
    failures: list[str] = []

    for aop_id in aop_ids:
        print(f"\n[AOP {aop_id}]")
        try:
            soup = fetch(f"/aops/{aop_id}", sleep, retries)
        except FetchError as exc:
            print(f"  실패: {exc}")
            failures.append(f"aops/{aop_id}: {exc}")
            continue
        title, ev, ke, st = parse_aop_page(aop_id, soup)
        print(f"  {title[:70]}")
        print(f"  사건 {len(ev)} · KER {len(ke)} · 스트레서 {len(st)}")
        events += ev
        kers += ke
        stressors += st
        aops.append({
            "aop_id": aop_id, "title": title,
            "author_status": "", "oecd_status": "", "citable": "unknown",
            "source_url": f"{BASE}/aops/{aop_id}", "retrieved": TODAY,
        })

    # 사건 페이지에서 AOP network 근거와 작성 상태를 읽는다
    if not args.no_membership:
        event_ids = sorted({e["event_id"] for e in events})
        print(f"\n[사건 페이지 {len(event_ids)}개 — AOP network 와 작성 상태]")
        for event_id in event_ids:
            try:
                soup = fetch(f"/events/{event_id}", sleep, retries)
            except FetchError as exc:
                print(f"  실패: event {event_id}: {exc}")
                failures.append(f"events/{event_id}: {exc}")
                continue
            rows = parse_event_membership(event_id, soup)
            membership += rows
            shared = [r["aop_id"] for r in rows]
            flag = " ← 공유됨" if len(shared) > 1 else ""
            print(f"  event {event_id}: 수록 AOP {shared}{flag}")

        # 작성 상태를 AOP 표에 채운다
        status = {r["aop_id"]: (r["author_status"], r["oecd_status"], r["citable"]) for r in membership}
        for row in aops:
            if row["aop_id"] in status:
                row["author_status"], row["oecd_status"], row["citable"] = status[row["aop_id"]]

    print("\n[저장]")
    written = [
        ("aops", write_csv("aops", list(aops[0]) if aops else
                           ["aop_id", "title", "author_status", "oecd_status", "citable", "source_url", "retrieved"],
                           aops), len(aops), "aop_id"),
        ("events", write_csv("events",
                             ["aop_id", "event_id", "event_type", "title", "short_name", "source_url", "retrieved"],
                             events), len(events), "event_id (KE/MIE/AO)"),
        ("kers", write_csv("kers",
                           ["aop_id", "ker_id", "upstream_event_id", "upstream_title", "downstream_event_id",
                            "downstream_title", "adjacency", "evidence", "quantitative_understanding",
                            "source_url", "retrieved"],
                           kers), len(kers), "ker_id"),
        ("stressors", write_csv("stressors", ["aop_id", "stressor", "source_url", "retrieved"],
                                stressors), len(stressors), "물질명 (식별자 아님 — 별도 매핑 필요)"),
        ("event_membership", write_csv("event_membership",
                                       ["event_id", "aop_id", "aop_name", "role_in_aop", "author_status",
                                        "oecd_status", "citable", "source_url", "retrieved"],
                                       membership), len(membership), "event_id + aop_id"),
    ]

    append_manifest([
        {
            "db_name": "AOP-Wiki",
            "question": QUESTIONS[key],
            "access_method": "HTML 페이지 파싱",
            "endpoint_or_url": f"{BASE}/aops/<id>, {BASE}/events/<id>",
            "query_or_filter": f"aop_ids={aop_ids}",
            "accessed": TODAY,
            "db_version": "",
            "output_file": path.relative_to(ROOT).as_posix(),
            "record_count": count,
            "id_type": id_type,
            "script": "scripts/03_fetch_aopwiki.py",
            "sha256": sha256(path),
            "license": "CC BY-SA",
            "citable": "행별 citable 열 참조",
            "redistributable": "yes",
            "notes": "author status 에 'Do not cite' 가 있는 AOP 는 근거로 인용하지 않고 구조 설명에만 사용",
        }
        for key, path, count, id_type in written
    ])

    # 요약
    target = set(aop_ids)
    aops_by_event: dict[int, set[int]] = {}
    for row in membership:
        aops_by_event.setdefault(row["event_id"], set()).add(row["aop_id"])

    # 대상 AOP끼리 공유하는 사건이 이번 수집으로 만들어지는 AOP network 다.
    shared_within = sorted(ev for ev, ids in aops_by_event.items() if len(ids & target) > 1)
    # 대상 밖의 AOP와도 공유되는 사건은 network 를 넓힐 때의 후보다.
    shared_outside = sorted(ev for ev, ids in aops_by_event.items()
                            if len(ids & target) <= 1 and len(ids) > 1)
    not_citable_target = sorted(a for a in target
                                if any(r["aop_id"] == a and r["citable"] == "no" for r in membership))
    not_citable_other = {r["aop_id"] for r in membership if r["citable"] == "no"} - target

    print("\n[요약]")
    print(f"  AOP {len(aops)} · 사건 {len(events)} · KER {len(kers)} · 스트레서 {len(stressors)}")
    print(f"  대상 AOP끼리 공유하는 사건 (= 이번 AOP network): {shared_within or '없음'}")
    for ev in shared_within:
        print(f"      event {ev}: AOP {sorted(aops_by_event[ev] & target)}")
    print(f"  대상 밖 AOP와도 공유되는 사건 (network 확장 후보): {len(shared_outside)}개")
    if not_citable_target:
        print(f"  ⚠ 대상 AOP 중 인용 불가 (citable=no): {not_citable_target} — 구조 설명에만 사용")
    if not_citable_other:
        print(f"  참고: 대상 밖 AOP {len(not_citable_other)}개도 citable=no 로 기록됨")
    if failures:
        print(f"  ⚠ 실패 {len(failures)}건:")
        for item in failures:
            print(f"      {item}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
