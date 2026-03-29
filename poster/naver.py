"""네이버 블로그 Playwright 업로드"""
import time
from playwright.sync_api import sync_playwright

EDITOR_URL = "https://blog.naver.com/{naver_id}/postwrite"


def upload(content: str, keyword: str, blog_id: str, cfg: dict) -> None:
    """네이버 블로그 에디터에 글 작성 후 발행"""
    chrome_profile = cfg.get("ai", {}).get("chrome_profile", "")
    editor_url = f"https://blog.naver.com/{blog_id}/postwrite"

    # 첫 줄을 제목으로, 나머지를 본문으로 분리
    lines = content.strip().split("\n")
    title = lines[0].lstrip("#").strip() if lines else keyword
    body = "\n".join(lines[1:]).strip() if len(lines) > 1 else content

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
            page.goto(editor_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)

            # 제목 입력
            title_sel = ".se-title-input, #title"
            page.wait_for_selector(title_sel, timeout=15000)
            page.click(title_sel)
            page.fill(title_sel, title)

            # 본문 영역 클릭 후 붙여넣기
            body_sel = ".se-component-content .se-text-paragraph, .se-text-paragraph"
            page.wait_for_selector(body_sel, timeout=10000)
            page.click(body_sel)
            page.wait_for_timeout(500)

            # 클립보드 방식으로 붙여넣기
            page.evaluate(f"""
                async function paste(text) {{
                    const dt = new DataTransfer();
                    dt.setData('text/plain', text);
                    document.activeElement.dispatchEvent(
                        new ClipboardEvent('paste', {{clipboardData: dt, bubbles: true}})
                    );
                }}
                paste({repr(body)});
            """)
            page.wait_for_timeout(1000)

            # 발행 버튼 클릭
            publish_btn = page.query_selector("button.publish_btn__Y0LJx, button[aria-label='발행']")
            if publish_btn:
                publish_btn.click()
                page.wait_for_timeout(2000)

                # 최종 발행 확인 팝업
                confirm_btn = page.query_selector("button.confirm_btn, .btn_publish")
                if confirm_btn:
                    confirm_btn.click()
                    page.wait_for_timeout(2000)

        finally:
            page.close()
            if hasattr(browser, "close"):
                browser.close()
