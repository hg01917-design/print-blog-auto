"""ChatGPT 웹 Playwright 자동화 — 프롬프트 전송 후 응답 수집"""
import time

CHATGPT_URL = "https://chatgpt.com"

# 셀렉터
INPUT_SEL = "#prompt-textarea"
SEND_BTN_SEL = "button[data-testid='send-button']"
RESPONSE_SEL = "article[data-testid^='conversation-turn'] .markdown"
STOP_BTN_SEL = "button[data-testid='stop-button']"


def generate(prompt: str, cfg: dict) -> str:
    """ChatGPT 웹에서 프롬프트를 보내고 응답 텍스트를 반환"""
    from playwright.sync_api import sync_playwright

    chrome_profile = cfg.get("ai", {}).get("chrome_profile", "")

    with sync_playwright() as p:
        if chrome_profile:
            browser = p.chromium.launch_persistent_context(
                user_data_dir=chrome_profile,
                headless=False,
                args=["--start-maximized"],
            )
            page = browser.new_page()
        else:
            browser = p.chromium.launch(headless=False, args=["--start-maximized"])
            page = browser.new_page()

        try:
            page.goto(CHATGPT_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            # 입력창 대기
            page.wait_for_selector(INPUT_SEL, timeout=15000)
            page.click(INPUT_SEL)

            # 긴 프롬프트는 클립보드 붙여넣기로 입력 (type은 느림)
            page.evaluate(f"""
                const ta = document.querySelector('{INPUT_SEL}');
                const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                    window.HTMLTextAreaElement.prototype, 'value').set;
                nativeInputValueSetter.call(ta, {repr(prompt)});
                ta.dispatchEvent(new Event('input', {{ bubbles: true }}));
            """)
            page.wait_for_timeout(500)

            # 전송 버튼 클릭
            send_btn = page.query_selector(SEND_BTN_SEL)
            if send_btn:
                send_btn.click()
            else:
                page.keyboard.press("Enter")

            page.wait_for_timeout(1500)

            # 응답 완료 대기
            _wait_for_response(page)

            # 마지막 응답 추출
            responses = page.query_selector_all(RESPONSE_SEL)
            if responses:
                return responses[-1].inner_text()

            # 폴백: 전체 대화 영역
            all_turns = page.query_selector_all("article[data-testid^='conversation-turn']")
            if all_turns:
                return all_turns[-1].inner_text()
            return ""

        finally:
            page.close()
            if hasattr(browser, "close"):
                browser.close()


def _wait_for_response(page, timeout: int = 120):
    """응답 생성 완료까지 대기"""
    start = time.time()
    while time.time() - start < timeout:
        stop_btn = page.query_selector(STOP_BTN_SEL)
        if stop_btn is None:
            time.sleep(2)
            break
        time.sleep(1)
