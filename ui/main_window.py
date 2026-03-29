"""메인 윈도우"""
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar
from PyQt6.QtCore import Qt
import config
from ui.tab_settings import SettingsTab
from ui.tab_keywords import KeywordsTab
from ui.tab_generate import GenerateTab
from ui.tab_upload import UploadTab


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("인쇄제본 블로그 자동화")
        self.setMinimumSize(900, 700)

        self.cfg = config.load()
        self._build_ui()

    def _build_ui(self):
        tabs = QTabWidget()

        self.tab_settings = SettingsTab(self.cfg)
        self.tab_keywords = KeywordsTab(self.cfg)
        self.tab_generate = GenerateTab(self.cfg)
        self.tab_upload = UploadTab(self.cfg)

        tabs.addTab(self.tab_settings, "⚙ 설정")
        tabs.addTab(self.tab_keywords, "🔍 키워드")
        tabs.addTab(self.tab_generate, "✍ 글 생성")
        tabs.addTab(self.tab_upload, "📤 업로드")

        # 탭 전환 시 키워드 → 생성 탭 연동
        tabs.currentChanged.connect(self._on_tab_changed)

        # 생성 완료 → 업로드 탭 연동
        self.tab_generate.posts_ready.connect(self.tab_upload.receive_posts)
        self.tab_generate.posts_ready.connect(lambda _: tabs.setCurrentIndex(3))

        self.setCentralWidget(tabs)
        self.setStatusBar(QStatusBar())

    def _on_tab_changed(self, index: int):
        # 글 생성 탭으로 이동할 때 선택된 키워드 전달
        if index == 2:
            keywords = self.tab_keywords.get_selected_keywords()
            self.tab_generate.set_keywords(keywords)
            self.tab_generate.cfg = self.tab_settings.get_config()
