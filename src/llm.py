# -*- coding: utf-8 -*-
"""평가 파이프라인을 위한 LLM 호출 기능입니다. (완성본 — 수정하지 마세요)

프로젝트 루트의 .env 를 읽어 OpenAI 호환 Chat Completions API를 호출합니다.
API 키가 없거나 LLM_MOCK=1 이면 결정적인 오프라인 mock으로 동작합니다.

- complete(question, context) -> str
- judge(question, model_output, expected, prompt="") -> str (JSON 문자열)
"""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"


def _load_env_file():
    """간단한 KEY=VALUE 형식의 .env 파일을 환경변수에 반영합니다."""
    if not ENV_PATH.exists():
        return

    for raw_line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_env_file()


def _api_key():
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key or key.startswith("발급받은"):
        return ""
    return key


def _use_mock():
    return os.environ.get("LLM_MOCK") == "1" or not _api_key()


def _base_url():
    return os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")


def _model():
    return os.environ.get("OPENAI_MODEL", "openai/gpt-5-nano")


def _post(messages):
    payload = {"model": _model(), "messages": messages}
    request = urllib.request.Request(
        _base_url() + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {_api_key()}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM API 요청이 실패했습니다. HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"LLM API에 연결하지 못했습니다: {exc.reason}") from exc


def _strip_code_fence(text):
    value = str(text).strip()
    if value.startswith("```"):
        value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
        value = re.sub(r"\s*```$", "", value)
    return value.strip()


def complete(question, context):
    """전달받은 평가 결과(context)만 근거로 한국어 답변을 생성합니다."""
    if _use_mock():
        return f"[평가 결과] {context}"

    response = _post([
        {
            "role": "system",
            "content": (
                "당신은 QA 시스템 평가 담당자입니다. 제공된 평가 결과만 근거로 "
                "한국어로 간결하게 답하세요. 수치는 그대로 인용하세요.\n\n"
                f"[평가 결과]\n{context}"
            ),
        },
        {"role": "user", "content": str(question)},
    ])
    content = response["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise RuntimeError("LLM 응답 형식이 올바르지 않습니다.")
    return content.strip()


def _mock_judge(model_output, expected):
    """정답 키워드 포함 여부로 결정적인 판정 결과를 만듭니다."""
    keywords = [kw.strip() for kw in str(expected).split(",") if kw.strip()]
    if any(kw in str(model_output) for kw in keywords):
        return json.dumps(
            {"score": 5, "reasoning": "정답 키워드 포함 — 정확한 답변입니다."},
            ensure_ascii=False,
        )
    return json.dumps(
        {"score": 1, "reasoning": "정답 키워드 미포함 — 부정확한 답변입니다."},
        ensure_ascii=False,
    )


def judge(question, model_output, expected, prompt=""):
    """LLM-as-Judge — 모델 출력을 평가해 JSON 문자열(score, reasoning)을 반환합니다."""
    if _use_mock():
        return _mock_judge(model_output, expected)

    response = _post([
        {
            "role": "system",
            "content": (
                f"{prompt}\n"
                '반드시 JSON 객체만 반환하세요. 형식: {"score": 1-5 정수, "reasoning": "판정 근거"}'
            ),
        },
        {
            "role": "user",
            "content": f"질문: {question}\n모델 답변: {model_output}\n정답 키워드: {expected}",
        },
    ])
    content = response["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise RuntimeError("LLM 응답 형식이 올바르지 않습니다.")
    return _strip_code_fence(content)
