"""글 생성 탭"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QTextEdit,
    QGroupBox, QComboBox, QSplitter, QMessageBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import json
from pathlib import Path

GENERATED_PATH = Path(__file__).parent.parent / "data" / "generated.json"


class GenerateWorker(QThread):
    progress = pyqtSignal(str)
    result = pyqtSignal(str, str)   # keyword, content
    finished = pyqtSignal()

    def __init__(self, keywords: list, cfg: dict, engine: str):
        super().__init__()
        self.keywords = keywords
        self.cfg = cfg
        self.engine = engine

    def run(self):
        for kw in self.keywords:
            self.progress.emit(f"글 생성 중: {kw}")
            try:
                content = self._generate(kw)
                self.result.emit(kw, content)
            except Exception as e:
                self.progress.emit(f"오류 ({kw}): {e}")
        self.finished.emit()

    def _generate(self, keyword: str) -> str:
        b = self.cfg.get("business", {})
        prompt = self.cfg.get("prompt_template", "").format(
            name=b.get("name", ""),
            region=b.get("region", ""),
            services=", ".join(b.get("services", [])),
            keyword=keyword,
        )
        if self.engine == "gemini":
            from ai.gemini_playwright import generate
        else:
            from ai.chatgpt_playwright import generate
        return generate(prompt, self.cfg)


class GenerateTab(QWidget):
    # 업로드 탭으로 글 전달
    posts_ready = pyqtSignal(list)

    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self.generated = {}   # {keyword: content}
        self._build_ui()
        self._load_generated()

    def set_keywords(self, keywords: list):
        """키워드 탭에서 전달받은 키워드 설정"""
        self.kw_list.clear()
        for kw in keywords:
            self.kw_list.addItem(kw)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── 왼쪽: 키워드 목록 + 생성 버튼 ────────────────
        left = QWidget()
        left_v = QVBoxLayout(left)

        engine = self.cfg.get("ai", {}).get("engine", "gemini")
        self.cb_engine = QComboBox()
        self.cb_engine.addItems(["Gemini", "ChatGPT"])
        if engine == "chatgpt":
            self.cb_engine.setCurrentIndex(1)

        self.kw_list = QListWidget()
        self.kw_list.currentTextChanged.connect(self._show_content)

        self.btn_generate = QPushButton("선택 키워드 글 생성")
        self.btn_generate.clicked.connect(self._start_generate)
        self.btn_generate_all = QPushButton("전체 글 생성")
        self.btn_generate_all.clicked.connect(self._start_generate_all)
        self.lbl_status = QLabel("")

        left_v.addWidget(QLabel("AI 엔진:"))
        left_v.addWidget(self.cb_engine)
        left_v.addWidget(QLabel("키워드 목록:"))
        left_v.addWidget(self.kw_list)
        left_v.addWidget(self.btn_generate)
        left_v.addWidget(self.btn_generate_all)
        left_v.addWidget(self.lbl_status)

        # ── 오른쪽: 생성된 글 미리보기/편집 ──────────────
        right = QWidget()
        right_v = QVBoxLayout(right)

        self.lbl_kw = QLabel("키워드를 선택하면 생성된 글이 표시됩니다.")
        self.txt_content = QTextEdit()
        self.txt_content.setPlaceholderText("생성된 글이 여기 표시됩니다. 직접 수정도 가능합니다.")

        btn_row = QHBoxLayout()
        btn_save_edit = QPushButton("수정사항 저장")
        btn_save_edit.clicked.connect(self._save_edit)
        btn_to_upload = QPushButton("업로드 탭으로 보내기 →")
        btn_to_upload.clicked.connect(self._send_to_upload)
        btn_row.addWidget(btn_save_edit)
        btn_row.addStretch()
        btn_row.addWidget(btn_to_upload)

        right_v.addWidget(self.lbl_kw)
        right_v.addWidget(self.txt_content)
        right_v.addLayout(btn_row)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([250, 550])
        layout.addWidget(splitter)

    # ── 글 생성 ───────────────────────────────────────────────
    def _start_generate(self):
        selected = [item.text() for item in self.kw_list.selectedItems()]
        if not selected:
            QMessageBox.warning(self, "경고", "키워드를 선택해주세요.")
            return
        self._run_generate(selected)

    def _start_generate_all(self):
        keywords = [self.kw_list.item(i).text() for i in range(self.kw_list.count())]
        if not keywords:
            QMessageBox.warning(self, "경고", "키워드 목록이 비어있습니다.")
            return
        self._run_generate(keywords)

    def _run_generate(self, keywords: list):
        engine = "gemini" if self.cb_engine.currentIndex() == 0 else "chatgpt"
        self.btn_generate.setEnabled(False)
        self.btn_generate_all.setEnabled(False)
        self._worker = GenerateWorker(keywords, self.cfg, engine)
        self._worker.progress.connect(self.lbl_status.setText)
        self._worker.result.connect(self._on_result)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_result(self, keyword: str, content: str):
        self.generated[keyword] = content
        # 목록에 없으면 추가
        items = [self.kw_list.item(i).text() for i in range(self.kw_list.count())]
        if keyword not in items:
            self.kw_list.addItem(keyword)
        self._save_generated()

    def _on_finished(self):
        self.btn_generate.setEnabled(True)
        self.btn_generate_all.setEnabled(True)
        self.lbl_status.setText(f"완료 — {len(self.generated)}개 글 생성됨")

    # ── 미리보기/편집 ─────────────────────────────────────────
    def _show_content(self, keyword: str):
        if keyword in self.generated:
            self.lbl_kw.setText(f"키워드: {keyword}")
            self.txt_content.setPlainText(self.generated[keyword])
        else:
            self.txt_content.clear()
            self.lbl_kw.setText(f"키워드: {keyword}  (아직 생성 전)")

    def _save_edit(self):
        kw = self.lbl_kw.text().replace("키워드: ", "").split("  ")[0].strip()
        if kw and kw in self.generated:
            self.generated[kw] = self.txt_content.toPlainText()
            self._save_generated()
            self.lbl_status.setText(f"'{kw}' 수정사항 저장됨")

    def _send_to_upload(self):
        posts = [{"keyword": k, "content": v} for k, v in self.generated.items()]
        if not posts:
            QMessageBox.warning(self, "경고", "생성된 글이 없습니다.")
            return
        self.posts_ready.emit(posts)

    # ── 저장/로드 ─────────────────────────────────────────────
    def _save_generated(self):
        GENERATED_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(GENERATED_PATH, "w", encoding="utf-8") as f:
            json.dump(self.generated, f, ensure_ascii=False, indent=2)

    def _load_generated(self):
        if GENERATED_PATH.exists():
            try:
                with open(GENERATED_PATH, encoding="utf-8") as f:
                    self.generated = json.load(f)
                for kw in self.generated:
                    self.kw_list.addItem(kw)
            except Exception:
                pass
