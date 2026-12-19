"""Solar Pro 4 호출 클라이언트 (BAZE API Gateway, OpenAI 호환).

최종 보고서 작성 모델은 Solar Pro 4 여야 한다는 과제 규칙에 따라,
report/build_report.py 가 이 모듈을 통해 모델을 호출한다.

API 키는 코드나 설정 파일이 아니라 환경변수 BAZE_API_KEY 로 전달한다.
저장소 루트의 .env 에 두면 load_env() 가 읽는다 (.env 는 커밋하지 않는다).

사용:
    from scripts.solar_client import complete
    text = complete("Write a one-sentence summary.", system="You are concise.")

단독 실행(연결 확인):
    python scripts/solar_client.py
"""
from __future__ import annotations

import json
import os
import pathlib
import urllib.error
import urllib.request

# 두 곳에서 같은 모델을 부를 수 있다.
#
#   baze    수업에서 받은 게이트웨이. 기본값.
#   upstage Upstage 직접 엔드포인트. solar-mini-4-5 가 여기에만 있다.
#
# 환경변수 SOLAR_PROVIDER 로 고른다. 키는 .env 에만 둔다(커밋 금지).
# 한쪽 크레딧이 떨어져도 다른 쪽으로 재현할 수 있게 둘 다 지원한다.
PROVIDERS = {
    "baze": {"base_url": "https://factchat-cloud.mindlogic.ai/v1/gateway",
             "env_key": "BAZE_API_KEY",
             "models_path": "/models/"},
    "upstage": {"base_url": "https://api.upstage.ai/v1",
                "env_key": "UPSTAGE_API_KEY",
                "models_path": "/models"},
}
PROVIDER = os.environ.get("SOLAR_PROVIDER", "").strip().lower() or "baze"
if PROVIDER not in PROVIDERS:
    raise SystemExit(f"SOLAR_PROVIDER 가 이상합니다: {PROVIDER!r}. "
                     f"{' 또는 '.join(PROVIDERS)} 중 하나여야 합니다.")

BASE_URL = os.environ.get("SOLAR_BASE_URL", "").strip() or PROVIDERS[PROVIDER]["base_url"]
MODEL = "solar-pro4"
ENV_KEY = PROVIDERS[PROVIDER]["env_key"]

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_env(path: pathlib.Path | None = None) -> None:
    """저장소 루트의 .env 를 읽어 환경변수에 넣는다. 이미 설정된 값은 덮지 않는다."""
    path = path or (ROOT / ".env")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        # 이미 환경에 있으면 그쪽을 존중한다. 다만 **다른 값이면 알린다.**
        # 셸에 오래된 키가 남아 있으면 .env 를 고쳐도 계속 그 키가 쓰이고,
        # 401 이 나도 왜인지 알 수 없다. 실제로 그 일이 있었다.
        cur = os.environ.get(key)
        if cur is not None and cur != value and value:
            print(f"  [주의] 환경변수 {key} 가 이미 설정돼 있어 .env 값보다 "
                  f"우선합니다 (환경 {len(cur)}자 / .env {len(value)}자).\n"
                  f"         .env 쪽을 쓰려면 셸에서 그 변수를 지우거나 "
                  f"명시적으로 덮어쓰세요.")
        os.environ.setdefault(key, value)


def get_key() -> str:
    load_env()
    key = os.environ.get(ENV_KEY, "").strip()
    if not key:
        raise RuntimeError(
            f"{ENV_KEY} 가 설정되지 않았습니다. 저장소 루트의 .env 에 "
            f"{ENV_KEY}=<키> 를 넣거나 환경변수로 전달하세요. "
            "키를 코드나 configs/ 에 적지 마세요."
        )
    return key


def complete(
    prompt: str,
    system: str | None = None,
    model: str = MODEL,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    timeout: int = 300,
    reasoning_effort: str | None = "minimal",
) -> dict:
    """Solar Pro 4 를 호출하고 {'text', 'model', 'usage'} 를 돌려준다.

    temperature 는 0.0 이다. 다만 **이 게이트웨이는 temperature 0 에서도
    같은 프롬프트에 다른 글을 돌려준다.** 직접 두 번 호출해 확인했다
    (4장 프롬프트, 5,447자 vs 5,629자, 82자째부터 분기). 그러므로
    바이트 동일 재현은 글 수준에서 불가능하고, 재현의 실질은 '필요한
    요소를 매번 빠짐없이 넣는가'이다. 그 비율을 재서 설정을 정했다.

    reasoning_effort 는 기본 'minimal' 로 **명시해서** 보낸다. 아무것도
    보내지 않아도 게이트웨이 기본이 추론 0 이지만, 기본값은 바뀔 수 있고
    바뀌면 조용히 결과가 달라진다. 명시가 재현성이다.

    **경고 — reasoning 토큰은 max_tokens 예산에서 빠진다.**
    low 이상을 max_tokens=4096 으로 부르면 예산을 전부 추론에 쓰고
    본문 0자를 돌려준다(finish_reason='length'). 실제로 확인했다.
    reasoning 을 올리려면 max_tokens 도 같이 올려야 한다.
    """
    if reasoning_effort not in (None, "minimal", "low", "medium", "high", "max"):
        raise ValueError(
            f"reasoning_effort 가 이상합니다: {reasoning_effort!r}. "
            "minimal/low/medium/high/max 중 하나이거나 None 이어야 합니다.")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if reasoning_effort is not None:
        payload["reasoning_effort"] = reasoning_effort
    body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {get_key()}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:  # 실패를 조용히 넘기지 않는다
        detail = exc.read().decode("utf-8", "replace")[:500]
        hint = ""
        if exc.code == 402 or "insufficient_quota" in detail:
            hint = ("\n       이 키의 이번 달 크레딧이 소진됐습니다. "
                    "재시도해도 같은 오류가 납니다.\n"
                    "       보고서 본문 생성만 막히고 분석·그림·점검은 "
                    "모두 그대로 돌아갑니다.\n"
                    f"       다른 키를 .env 의 {ENV_KEY} 에 넣거나, "
                    "SOLAR_PROVIDER 로 다른 공급자를 쓰거나, "
                    "기존 report/sections/*.md 로 조립하세요.")
        elif exc.code == 401:
            hint = ("\n       키가 거부됐습니다. .env 의 BAZE_API_KEY 를 "
                    "확인하세요.")
        elif exc.code == 404:
            hint = (f"\n       모델 이름을 확인하세요: {model!r}. "
                    "사용 가능한 목록은 python scripts/solar_client.py 로 봅니다.")
        raise RuntimeError(
            f"Solar 호출 실패 HTTP {exc.code}: {detail}{hint}") from exc

    return {
        "text": data["choices"][0]["message"]["content"] or "",
        "reasoning_effort": reasoning_effort,
        "max_tokens": max_tokens,
        "model": data.get("model"),          # 실제 응답한 모델 버전을 기록용으로 보존
        "usage": data.get("usage"),
        "finish_reason": data["choices"][0].get("finish_reason"),
    }


def model_info(model: str = MODEL) -> dict:
    """게이트웨이가 알려 주는 모델 설정을 받아 온다.

    context_limit 과 max_output_tokens 를 사람이 외워서 적으면 모델이
    바뀔 때 조용히 틀린 값이 남는다. 생성할 때마다 받아서 기록한다.
    """
    req = urllib.request.Request(
        f"{BASE_URL}{PROVIDERS[PROVIDER]['models_path']}", headers={"Authorization": f"Bearer {get_key()}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    items = data.get("data", data) if isinstance(data, dict) else data
    for m in items:
        if isinstance(m, dict) and m.get("id") == model:
            return {k: m.get(k) for k in
                    ("id", "owned_by", "lifecycle", "deprecated_at",
                     "replacement", "context_limit", "max_output_tokens")}
    return {"id": model, "note": "게이트웨이 목록에 없음"}


def list_models() -> list[str]:
    req = urllib.request.Request(
        f"{BASE_URL}{PROVIDERS[PROVIDER]['models_path']}", headers={"Authorization": f"Bearer {get_key()}"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    items = data.get("data", data) if isinstance(data, dict) else data
    return [m["id"] if isinstance(m, dict) else m for m in items]


if __name__ == "__main__":
    models = list_models()
    print(f"게이트웨이 모델 {len(models)}개")
    print("solar 계열:", [m for m in models if "solar" in m.lower()])
    result = complete("Reply with exactly: SOLAR_OK", max_tokens=20)
    print("응답:", result["text"].strip())
    print("응답 모델:", result["model"])
    print("usage:", result["usage"])
