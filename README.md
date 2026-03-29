# 인쇄제본 블로그 자동화

## 설치 (개발 환경)

```bash
pip install -r requirements.txt
playwright install chromium
python main.py
```

## exe 빌드 (Windows)

```bash
pip install pyinstaller
pyinstaller build.spec
# dist/인쇄제본블로그자동화/ 폴더가 생성됨
```

## 사용 순서

1. **설정 탭** — 업체 정보, AI 엔진, 블로그 계정 입력 후 저장
2. **키워드 탭** — 씨앗 키워드 수집 후 글 작성할 키워드 선택
3. **글 생성 탭** — AI로 글 자동 생성, 필요시 수동 편집
4. **업로드 탭** — 블로그 선택 후 발행

## 주의사항

- AI 웹(Gemini/ChatGPT)에 로그인된 Chrome 프로필을 설정에서 지정해야 함
- 블로그도 동일한 Chrome 프로필에서 로그인 상태여야 자동 업로드 가능
- 네이버 데이터랩 트렌드 수집은 네이버 오픈API 키 필요 (선택사항)
