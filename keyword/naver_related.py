"""네이버 연관검색어 수집"""
import requests
from bs4 import BeautifulSoup


def fetch_related(keyword: str) -> list[str]:
    """네이버 검색 결과 페이지에서 연관검색어 파싱"""
    url = "https://search.naver.com/search.naver"
    params = {"query": keyword, "where": "nexearch"}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept-Language": "ko-KR,ko;q=0.9",
    }
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")

        results = []
        # 연관검색어 영역
        for tag in soup.select("a.tnt_keyword, .related_srch a, a[data-area='related']"):
            text = tag.get_text(strip=True)
            if text:
                results.append(text)

        # 추가: 하단 연관검색어 박스
        for tag in soup.select(".related_srch .keyword"):
            text = tag.get_text(strip=True)
            if text and text not in results:
                results.append(text)

        return results
    except Exception:
        return []
