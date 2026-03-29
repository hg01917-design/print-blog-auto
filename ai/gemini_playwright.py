"""Gemini 웹 Playwright 자동화 — 프롬프트 전송 후 응답 수집"""
import time
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

GEMINI_URL = "https://gemini.google.com/app"

# 셀렉터 (Gemini UI 변경 시 여기만 수정)
INPUT_SEL = "div.ql-editor[contenteditable='true']"
SEND_BTN_SEL = "button[aria-label='Send message'], button.send-button"
RESPONSE_SEL = "message-content .markdown, .response-content"
STOP_BTN_SEL = "button[aria-label='Stop response']"


def generate(prompt: str, cfg: dict) -> str:
    """Gemini 웹에서 프롬프트를 보내고 응답 텍스트를 반환"""
    chrome_profile = cfg.get("ai", {}).get("chrome_profile", "")

    with sync_playwright() as p:
        launch_args = {
            "headless": False,
            "args": ["--start-maximized"],
        }
        if chrome_profile:
            launch_args["user_data_dir"] = chrome_profile

        browser = p.chromium.launch_persistent_context(
            user_data_dir=chrome_profile or "",
            headless=False,
            args=["--start-maximized"],
        ) if chrome_profile else None

        if browser is None:
            browser = p.chromium.launch(**launch_args)
            page = browser.new_page()
        else:
            page = browser.new_page()

        try:
            page.goto(GEMINI_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            # 입력창 찾기
            page.wait_for_selector(INPUT_SEL, timeout=15000)
            page.click(INPUT_SEL)
            page.type(INPUT_SEL, prompt, delay=20)
            page.wait_for_timeout(500)

            # 전송
            page.keyboard.press("Enter")
            page.wait_for_timeout(1000)

            # 응답 완료 대기 (Stop 버튼이 사라질 때까지)
            _wait_for_response(page)

            # 마지막 응답 텍스트 추출
            responses = page.query_selector_all(RESPONSE_SEL)
            if responses:
                return responses[-1].inner_text()
            return page.inner_text("body")

        finally:
            page.close()
            if hasattr(browser, "close"):
                browser.close()


def _wait_for_response(page, timeout: int = 120):
    """응답 생성 완료까지 대기"""
    start = time.time()
    while time.time() - start < timeout:
        # Stop 버튼이 없으면 응답 완료
        stop_btn = page.query_selector(STOP_BTN_SEL)
        if stop_btn is None:
            # 응답이 실제로 나타날 때까지 조금 더 대기
            time.sleep(2)
            break
        time.sleep(1)
