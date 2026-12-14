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

BASE_URL = "https://factchat-cloud.mindlogic.ai/v1/gateway"
MODEL = "solar-pro4"
ENV_KEY = "BAZE_API_KEY"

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
        os.environ.setdefault(key.strip(), value.strip())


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
) -> dict:
    """Solar Pro 4 를 호출하고 {'text', 'model', 'usage'} 를 돌려준다.

    temperature 기본값은 0.0 이다. 보고서 재생성의 변동을 줄이기 위한 것이며,
    변동 범위를 설명할 수 있도록 실제 사용한 값을 report/generation_log.md 에 기록한다.
    """
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")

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
        raise RuntimeError(
            f"Solar 호출 실패 HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:500]}"
        ) from exc

    return {
        "text": data["choices"][0]["message"]["content"],
        "model": data.get("model"),          # 실제 응답한 모델 버전을 기록용으로 보존
        "usage": data.get("usage"),
        "finish_reason": data["choices"][0].get("finish_reason"),
    }


def list_models() -> list[str]:
    req = urllib.request.Request(
        f"{BASE_URL}/models/", headers={"Authorization": f"Bearer {get_key()}"}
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
