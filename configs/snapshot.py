"""원시 자료 스냅샷 날짜를 한 곳에서 관리한다.

왜 이 파일이 생겼는가
---------------------
분석 스크립트들이 입력 파일 이름을 `datetime.date.today()` 로 만들고 있었다.
수집한 날(20261215)과 실행한 날이 같을 때는 돌아갔지만, 하루만 지나면
`chembl_activities_20261216.csv` 를 찾다가 없어서 빈 목록을 받았다.
게다가 `read()` 가 없는 파일을 조용히 `[]` 로 돌려줬기 때문에 터지지 않고
**0 이 적힌 보고서가 생성됐다.** 외부 재현 시험에서 그대로 재현됐다
(매핑 감사의 ChEMBL 표적 0, CTD 0, ClinPGx 0, 질환 필터 0).

그래서 두 날짜를 분리한다.

  스냅샷 날짜  data/raw 의 파일에 붙은 수집일. 이 파일이 들고 있다.
              분석은 **오직 이 값만** 쓴다.
  실행 날짜    지금 코드를 돌린 날. 실행 메타데이터와 보고서 생성일에만 쓴다.
              입력 파일 이름에는 절대 쓰지 않는다.

새 자료를 수집할 때만 스냅샷이 바뀐다. 수집 스크립트에 `--new-snapshot`
을 주면 오늘 날짜로 새 스냅샷을 열고 이 설정을 갱신한다. 그 플래그 없이
수집 스크립트를 다시 돌리면 **기존 스냅샷을 채운다** — 3단계를 어제
돌리고 4단계를 오늘 돌려도 같은 스냅샷을 읽고 쓴다는 뜻이다.
"""
from __future__ import annotations

import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "configs" / "data_snapshot.json"
RAW = ROOT / "data" / "raw"

_STAMP = re.compile(r"^\d{8}$")


def snapshot_date() -> str:
    """data/raw 파일에 붙은 수집 날짜. 없거나 형식이 틀리면 즉시 멈춘다."""
    if not CONFIG.exists():
        raise SystemExit(
            f"[중단] 스냅샷 설정이 없습니다: {CONFIG}\n"
            "       configs/data_snapshot.json 에 snapshot_date 를 적어 주세요.")
    try:
        value = json.loads(CONFIG.read_text(encoding="utf-8"))["snapshot_date"]
    except (json.JSONDecodeError, KeyError) as exc:
        raise SystemExit(f"[중단] 스냅샷 설정을 읽을 수 없습니다: {CONFIG} ({exc})")
    if not _STAMP.match(str(value)):
        raise SystemExit(
            f"[중단] snapshot_date 가 YYYYMMDD 형식이 아닙니다: {value!r}")
    return str(value)


def set_snapshot_date(stamp: str) -> None:
    """새 수집을 시작할 때만 호출한다. 분석 쪽에서는 쓰지 않는다."""
    if not _STAMP.match(stamp):
        raise ValueError(f"YYYYMMDD 형식이 아닙니다: {stamp!r}")
    data = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    data["snapshot_date"] = stamp
    data["updated"] = datetime.date.today().isoformat()
    CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")


def resolve_stamp(argv: list[str] | None = None) -> str:
    """수집 스크립트용. --new-snapshot 이면 오늘로 새 스냅샷을 연다.

    --snapshot YYYYMMDD 로 특정 스냅샷을 직접 지목할 수도 있다.
    아무것도 주지 않으면 설정에 적힌 현재 스냅샷을 쓴다.
    """
    argv = sys.argv[1:] if argv is None else argv
    if "--snapshot" in argv:
        stamp = argv[argv.index("--snapshot") + 1]
        if not _STAMP.match(stamp):
            raise SystemExit(f"[중단] --snapshot 값이 YYYYMMDD 가 아닙니다: {stamp!r}")
        return stamp
    if "--new-snapshot" in argv:
        stamp = datetime.date.today().strftime("%Y%m%d")
        set_snapshot_date(stamp)
        print(f"  새 스냅샷을 열었습니다: {stamp} (configs/data_snapshot.json 갱신)")
        return stamp
    return snapshot_date()


def raw_path(prefix: str, stamp: str | None = None) -> Path:
    """data/raw/<prefix>_<스냅샷>.csv 경로를 만든다."""
    return RAW / f"{prefix}_{stamp or snapshot_date()}.csv"


def _nearby(prefix: str) -> str:
    """같은 접두사로 실제 존재하는 파일을 찾아 알려준다."""
    found = sorted(p.name for p in RAW.glob(f"{prefix}_*.csv"))
    if not found:
        return "       같은 접두사의 파일이 data/raw 에 하나도 없습니다."
    return ("       data/raw 에 있는 같은 접두사의 파일:\n"
            + "\n".join(f"         {n}" for n in found))


def read_required(path: Path, prefix: str | None = None) -> list[dict]:
    """필수 입력 CSV 를 읽는다. 없으면 **조용히 넘어가지 않고 멈춘다.**

    예전 `read()` 는 없는 파일에 `[]` 를 돌려줬다. 그래서 날짜가 어긋나도
    분석이 끝까지 돌아가고 0 이 적힌 보고서가 나왔다. 그 조용한 실패가
    이 프로젝트에서 실제로 잘못된 보고서를 만들었으므로 이제 멈춘다.
    """
    if not path.exists():
        prefix = prefix or re.sub(r"_\d{8}$", "", path.stem)
        raise SystemExit(
            f"[중단] 필수 입력 파일이 없습니다: {path}\n"
            f"       현재 스냅샷: {snapshot_date()} "
            f"(configs/data_snapshot.json)\n"
            + _nearby(prefix) + "\n"
            "       스냅샷이 다르면 configs/data_snapshot.json 의 "
            "snapshot_date 를 고치고,\n"
            "       자료가 없으면 scripts/ 의 해당 수집 스크립트를 먼저 실행하세요.")
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(
            f"[중단] 필수 입력 파일이 비어 있습니다: {path}\n"
            "       수집이 중간에 끊겼을 수 있습니다. 다시 수집하세요.")
    return rows


def read_optional(path: Path) -> list[dict]:
    """없어도 되는 입력. 없으면 빈 목록을 돌려주되 그 사실을 알린다."""
    if not path.exists():
        print(f"  [선택 입력 없음] {path.name} - 빈 목록으로 진행합니다.")
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
