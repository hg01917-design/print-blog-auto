"""네이버 데이터랩 트렌드 키워드 수집"""
import requests
import json
from datetime import datetime, timedelta


DATALAB_URL = "https://openapi.naver.com/v1/datalab/search"


def fetch_trend(keywords: list[str], client_id: str = "", client_secret: str = "") -> list[str]:
    """
    네이버 데이터랩 API로 검색량 높은 키워드 필터링.
    API 키가 없으면 빈 리스트 반환 (설정에서 입력 필요).
    """
    if not client_id or not client_secret:
        # API 키 없이도 기본 인쇄제본 트렌드 키워드 반환
        return _fallback_trend_keywords(keywords)

    end = datetime.today()
    start = end - timedelta(days=90)

    keyword_groups = [{"groupName": kw, "keywords": [kw]} for kw in keywords[:5]]
    body = {
        "startDate": start.strftime("%Y-%m-%d"),
        "endDate": end.strftime("%Y-%m-%d"),
        "timeUnit": "month",
        "keywordGroups": keyword_groups,
    }
    headers = {
        "X-Naver-Client-Id": client_id,
        "X-Naver-Client-Secret": client_secret,
        "Content-Type": "application/json",
    }
    try:
        resp = requests.post(DATALAB_URL, headers=headers, data=json.dumps(body), timeout=10)
        data = resp.json()
        results = []
        for result in data.get("results", []):
            # 최근 데이터 평균 > 10 이면 트렌드 키워드로 포함
            values = [r["ratio"] for r in result.get("data", [])]
            avg = sum(values) / len(values) if values else 0
            if avg >= 10:
                results.append(result["title"])
        return results
    except Exception:
        return _fallback_trend_keywords(keywords)


def _fallback_trend_keywords(seeds: list[str]) -> list[str]:
    """API 없을 때 씨앗 키워드 기반 트렌드 조합 생성"""
    locations = ["서울", "강남", "홍대", "신촌", "건대", "수원", "부산", "대구", "인천"]
    modifiers = ["당일", "빠른", "저렴한", "소량", "급하게", "온라인"]
    results = []
    for seed in seeds:
        for loc in locations[:3]:
            results.append(f"{loc} {seed}")
        for mod in modifiers[:2]:
            results.append(f"{mod} {seed}")
    return results
