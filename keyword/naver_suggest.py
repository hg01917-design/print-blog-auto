"""네이버 자동완성 키워드 수집"""
import requests


def fetch_suggest(keyword: str) -> list[str]:
    """네이버 검색 자동완성 API로 연관 키워드 수집"""
    url = "https://ac.search.naver.com/nx/ac"
    params = {
        "q": keyword,
        "st": 100,
        "frm": "nv",
        "r_format": "json",
        "r_enc": "UTF-8",
        "q_enc": "UTF-8",
        "con_ind": "0",
        "t_koreng": "1",
        "ans": "2",
        "run": "2",
        "rev": "4",
        "q_dt": "0",
    }
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=5)
        data = resp.json()
        results = []
        for item in data.get("items", [[]])[0]:
            if isinstance(item, list) and item:
                results.append(item[0])
            elif isinstance(item, str):
                results.append(item)
        return results
    except Exception:
        return []
