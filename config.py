"""설정 저장/로드"""
import json
import os
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "data" / "settings.json"

DEFAULT_CONFIG = {
    "business": {
        "name": "",
        "region": "",
        "services": [],
        "phone": "",
        "address": "",
    },
    "ai": {
        "engine": "gemini",  # "gemini" | "chatgpt" | "both"
        "chrome_profile": "",
    },
    "blogs": [
        # {"platform": "naver", "id": "...", "name": "블로그명"}
        # {"platform": "tistory", "id": "...", "url": "https://xxx.tistory.com", "name": "블로그명"}
    ],
    "prompt_template": (
        "당신은 인쇄제본 전문 블로거입니다.\n"
        "업체명: {name}\n"
        "지역: {region}\n"
        "주요 서비스: {services}\n\n"
        "아래 키워드를 중심으로 SEO에 최적화된 블로그 글을 작성해주세요.\n"
        "키워드: {keyword}\n\n"
        "조건:\n"
        "- 제목 포함\n"
        "- 소제목(H2) 3~5개\n"
        "- 2000자 이상\n"
        "- 자연스러운 구어체\n"
        "- 업체 정보를 글 말미에 자연스럽게 포함\n"
    ),
}


def load() -> dict:
    if not CONFIG_PATH.exists():
        return dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        # 누락된 키 보완
        for k, v in DEFAULT_CONFIG.items():
            if k not in data:
                data[k] = v
        return data
    except Exception:
        return dict(DEFAULT_CONFIG)


def save(config: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
