"""키워드 탭 — 수집 + 관리"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QGroupBox, QCheckBox, QProgressBar, QMessageBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import json
from pathlib import Path

KEYWORDS_PATH = Path(__file__).parent.parent / "data" / "keywords.json"

# 인쇄제본 기본 씨앗 키워드
SEED_KEYWORDS = [
    "논문제본", "스프링제본", "양장제본", "책자인쇄",
    "현수막인쇄", "명함제작", "포스터인쇄", "소량인쇄",
    "제본집", "인쇄소", "당일제본", "당일인쇄",
]


class CollectWorker(QThread):
    """키워드 수집 백그라운드 스레드"""
    progress = pyqtSignal(str)       # 상태 메시지
    result = pyqtSignal(list)        # 수집된 키워드 리스트
    finished = pyqtSignal()

    def __init__(self, seeds: list, methods: dict):
        super().__init__()
        self.seeds = seeds
        self.methods = methods  # {related, suggest, trend}

    def run(self):
        collected = set()
        try:
            if self.methods.get("related"):
                from keyword.naver_related import fetch_related
                for seed in self.seeds:
                    self.progress.emit(f"연관검색어 수집 중: {seed}")
                    collected.update(fetch_related(seed))

            if self.methods.get("suggest"):
                from keyword.naver_suggest import fetch_suggest
                for seed in self.seeds:
                    self.progress.emit(f"자동완성 수집 중: {seed}")
                    collected.update(fetch_suggest(seed))

            if self.methods.get("trend"):
                from keyword.naver_trend import fetch_trend
                self.progress.emit("네이버 트렌드 수집 중...")
                collected.update(fetch_trend(self.seeds))

        except Exception as e:
            self.progress.emit(f"오류: {e}")

        self.result.emit(sorted(collected))
        self.finished.emit()


class KeywordsTab(QWidget):
    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self._build_ui()
        self._load_saved()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # ── 수동 입력 ─────────────────────────────────
        manual_grp = QGroupBox("직접 입력")
        manual_layout = QHBoxLayout(manual_grp)
        self.inp_manual = QLineEdit()
        self.inp_manual.setPlaceholderText("키워드 입력 (쉼표 구분 가능)")
        self.inp_manual.returnPressed.connect(self._add_manual)
        btn_add = QPushButton("추가")
        btn_add.clicked.connect(self._add_manual)
        manual_layout.addWidget(self.inp_manual)
        manual_layout.addWidget(btn_add)
        layout.addWidget(manual_grp)

        # ── 자동 수집 옵션 ─────────────────────────────
        collect_grp = QGroupBox("자동 수집")
        collect_v = QVBoxLayout(collect_grp)

        self.chk_related = QCheckBox("연관검색어")
        self.chk_suggest = QCheckBox("자동완성")
        self.chk_trend = QCheckBox("네이버 트렌드")
        self.chk_related.setChecked(True)
        self.chk_suggest.setChecked(True)

        chk_row = QHBoxLayout()
        chk_row.addWidget(self.chk_related)
        chk_row.addWidget(self.chk_suggest)
        chk_row.addWidget(self.chk_trend)

        # 씨앗 키워드 편집
        self.inp_seeds = QLineEdit(", ".join(SEED_KEYWORDS))
        self.inp_seeds.setPlaceholderText("씨앗 키워드 (쉼표 구분)")

        self.btn_collect = QPushButton("수집 시작")
        self.btn_collect.clicked.connect(self._start_collect)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%v")
        self.lbl_status = QLabel("")

        collect_v.addLayout(chk_row)
        collect_v.addWidget(QLabel("씨앗 키워드:"))
        collect_v.addWidget(self.inp_seeds)
        collect_v.addWidget(self.btn_collect)
        collect_v.addWidget(self.lbl_status)
        layout.addWidget(collect_grp)

        # ── 키워드 목록 ────────────────────────────────
        list_grp = QGroupBox("키워드 목록")
        list_v = QVBoxLayout(list_grp)

        btn_row2 = QHBoxLayout()
        btn_all = QPushButton("전체 선택")
        btn_none = QPushButton("전체 해제")
        btn_del = QPushButton("선택 삭제")
        btn_save = QPushButton("목록 저장")
        btn_all.clicked.connect(self._select_all)
        btn_none.clicked.connect(self._select_none)
        btn_del.clicked.connect(self._delete_selected)
        btn_save.clicked.connect(self._save_keywords)
        btn_row2.addWidget(btn_all)
        btn_row2.addWidget(btn_none)
        btn_row2.addWidget(btn_del)
        btn_row2.addStretch()
        btn_row2.addWidget(btn_save)

        self.kw_list = QListWidget()
        self.kw_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)

        list_v.addLayout(btn_row2)
        list_v.addWidget(self.kw_list)
        layout.addWidget(list_grp)

    # ── 수동 입력 ─────────────────────────────────────────────
    def _add_manual(self):
        text = self.inp_manual.text().strip()
        if not text:
            return
        keywords = [k.strip() for k in text.split(",") if k.strip()]
        existing = self._current_keywords()
        for kw in keywords:
            if kw not in existing:
                self.kw_list.addItem(kw)
        self.inp_manual.clear()

    # ── 자동 수집 ─────────────────────────────────────────────
    def _start_collect(self):
        seeds = [s.strip() for s in self.inp_seeds.text().split(",") if s.strip()]
        if not seeds:
            QMessageBox.warning(self, "경고", "씨앗 키워드를 입력해주세요.")
            return
        methods = {
            "related": self.chk_related.isChecked(),
            "suggest": self.chk_suggest.isChecked(),
            "trend": self.chk_trend.isChecked(),
        }
        self.btn_collect.setEnabled(False)
        self.lbl_status.setText("수집 중...")
        self._worker = CollectWorker(seeds, methods)
        self._worker.progress.connect(self.lbl_status.setText)
        self._worker.result.connect(self._on_collect_result)
        self._worker.finished.connect(lambda: self.btn_collect.setEnabled(True))
        self._worker.start()

    def _on_collect_result(self, keywords: list):
        existing = self._current_keywords()
        added = 0
        for kw in keywords:
            if kw not in existing:
                self.kw_list.addItem(kw)
                added += 1
        self.lbl_status.setText(f"수집 완료 — {added}개 추가됨 (총 {self.kw_list.count()}개)")

    # ── 목록 조작 ─────────────────────────────────────────────
    def _select_all(self):
        for i in range(self.kw_list.count()):
            self.kw_list.item(i).setSelected(True)

    def _select_none(self):
        self.kw_list.clearSelection()

    def _delete_selected(self):
        for item in self.kw_list.selectedItems():
            self.kw_list.takeItem(self.kw_list.row(item))

    def _current_keywords(self) -> set:
        return {self.kw_list.item(i).text() for i in range(self.kw_list.count())}

    def get_selected_keywords(self) -> list:
        selected = self.kw_list.selectedItems()
        if selected:
            return [item.text() for item in selected]
        return self._current_keywords_list()

    def _current_keywords_list(self) -> list:
        return [self.kw_list.item(i).text() for i in range(self.kw_list.count())]

    # ── 저장/로드 ─────────────────────────────────────────────
    def _save_keywords(self):
        KEYWORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
        keywords = self._current_keywords_list()
        with open(KEYWORDS_PATH, "w", encoding="utf-8") as f:
            json.dump(keywords, f, ensure_ascii=False, indent=2)
        QMessageBox.information(self, "저장", f"{len(keywords)}개 키워드가 저장되었습니다.")

    def _load_saved(self):
        if KEYWORDS_PATH.exists():
            try:
                with open(KEYWORDS_PATH, encoding="utf-8") as f:
                    keywords = json.load(f)
                for kw in keywords:
                    self.kw_list.addItem(kw)
            except Exception:
                pass
