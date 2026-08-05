# -*- coding: utf-8 -*-
"""QA 시스템 평가 파이프라인 실습.

data/docs 의 평가 기록을 읽어 eval셋을 만들고, 지표를 측정하고,
LLM-as-Judge 로 자동 평가한 뒤 리포트를 저장하는 파이프라인을 구현하세요.
"""
import json
import time
from pathlib import Path

import llm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "data" / "docs"
REPORT_PATH = PROJECT_ROOT / "output" / "eval_report.json"

RUBRIC_CRITERION = "accuracy"
JUDGE_PROMPT = "당신은 QA 평가자입니다. 답변이 정답 키워드를 포함하면 5점, 아니면 1점을 주고 JSON 형식으로 답해 주세요."
ERROR_REPLY = "평가 중 오류가 발생했습니다."


def load_eval_cases():
    """data/docs 의 평가 기록 문서를 읽어 평가 케이스 목록을 반환합니다."""
    raise NotImplementedError


def build_eval_set(cases):
    """평가 케이스에 정답과 루브릭 기준을 붙여 eval셋을 만듭니다."""
    raise NotImplementedError


def measure_metrics(eval_set):
    """eval셋 전체의 정확도와 평균 사람 점수를 계산합니다."""
    raise NotImplementedError


def run_judge(eval_set):
    """각 케이스에 LLM-as-Judge를 실행해 판정 결과를 덧붙입니다."""
    raise NotImplementedError


def judge_agreement(eval_set):
    """judge 점수와 사람 점수의 일치율을 계산합니다."""
    raise NotImplementedError


def save_report(metrics, agreement):
    """측정 결과를 output/eval_report.json에 저장합니다."""
    raise NotImplementedError


def answer(question, mode=None):
    """질문을 받아 평가 파이프라인을 실행하고 결과를 설명합니다."""
    raise NotImplementedError


def _run_demo():
    print("QA 평가 파이프라인 데모입니다. 종료하려면 exit를 입력하세요.")
    while True:
        question = input("\n질문: ").strip()
        if question.lower() in {"exit", "quit", "종료"}:
            break
        print(json.dumps(answer(question), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    _run_demo()
