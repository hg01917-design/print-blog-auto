"""티스토리 블로그 Playwright 업로드"""
import time
from playwright.sync_api import sync_playwright


def upload(content: str, keyword: str, blog_id: str, cfg: dict) -> None:
    """
    티스토리 에디터에 글 작성 후 발행.
    blog_id = 티스토리 아이디 (예: myblog → myblog.tistory.com)
    설정에서 url이 있으면 우선 사용.
    """
    chrome_profile = cfg.get("ai", {}).get("chrome_profile", "")

    # URL 결정
    blog_cfg = next(
        (b for b in cfg.get("blogs", []) if b["id"] == blog_id and b["platform"] == "tistory"),
        {}
    )
    base_url = blog_cfg.get("url", f"https://{blog_id}.tistory.com")
    editor_url = f"{base_url}/manage/newpost"

    # 제목 / 본문 분리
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

            # 제목
            title_sel = "#post-title-inp, .TextField__input"
            page.wait_for_selector(title_sel, timeout=15000)
            page.click(title_sel)
            page.fill(title_sel, title)
            page.wait_for_timeout(300)

            # 기본 에디터(TinyMCE) vs 블록 에디터 판별
            if page.query_selector("#mceu_18-body, #content_ifr"):
                _upload_tinymce(page, body)
            else:
                _upload_block_editor(page, body)

            # 발행
            publish_btn = page.query_selector("button.publish, button[data-test='btn-publish']")
            if publish_btn:
                publish_btn.click()
                page.wait_for_timeout(2000)

                # 발행 확인
                ok_btn = page.query_selector("button.btn_ok, button[data-test='btn-ok']")
                if ok_btn:
                    ok_btn.click()
                    page.wait_for_timeout(2000)

        finally:
            page.close()
            if hasattr(browser, "close"):
                browser.close()


def _upload_tinymce(page, body: str):
    """구형 TinyMCE 에디터 입력"""
    frame = page.frame_locator("#content_ifr")
    body_el = frame.locator("body#tinymce")
    body_el.click()
    page.keyboard.type(body, delay=10)


def _upload_block_editor(page, body: str):
    """신형 블록 에디터 입력"""
    editor_sel = ".ProseMirror, div[contenteditable='true'].editor"
    page.wait_for_selector(editor_sel, timeout=10000)
    page.click(editor_sel)
    page.wait_for_timeout(300)
    # 클립보드 붙여넣기
    page.evaluate(f"""
        const el = document.querySelector('{editor_sel}');
        if (el) {{
            el.focus();
            const dt = new DataTransfer();
            dt.setData('text/plain', {repr(body)});
            el.dispatchEvent(new ClipboardEvent('paste', {{clipboardData: dt, bubbles: true}}));
        }}
    """)
    page.wait_for_timeout(1000)
