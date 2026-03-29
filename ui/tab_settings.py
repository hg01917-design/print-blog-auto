"""설정 탭 — 업체 정보 / AI 설정 / 블로그 계정"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QTextEdit, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem,
    QGroupBox, QHeaderView, QMessageBox, QFileDialog,
)
from PyQt6.QtCore import Qt
import config


class SettingsTab(QWidget):
    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self._build_ui()
        self._load()

    # ── UI 구성 ──────────────────────────────────────────────
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(self._business_group())
        layout.addWidget(self._ai_group())
        layout.addWidget(self._blogs_group())

        save_btn = QPushButton("설정 저장")
        save_btn.clicked.connect(self._save)
        layout.addWidget(save_btn)

    def _business_group(self) -> QGroupBox:
        grp = QGroupBox("업체 정보")
        form = QFormLayout(grp)

        self.inp_name = QLineEdit()
        self.inp_region = QLineEdit()
        self.inp_services = QLineEdit()
        self.inp_services.setPlaceholderText("논문제본, 스프링제본, 현수막인쇄  (쉼표 구분)")
        self.inp_phone = QLineEdit()
        self.inp_address = QLineEdit()

        form.addRow("상호명", self.inp_name)
        form.addRow("지역", self.inp_region)
        form.addRow("주요 서비스", self.inp_services)
        form.addRow("전화번호", self.inp_phone)
        form.addRow("주소", self.inp_address)
        return grp

    def _ai_group(self) -> QGroupBox:
        grp = QGroupBox("AI 설정")
        form = QFormLayout(grp)

        self.cb_engine = QComboBox()
        self.cb_engine.addItems(["Gemini", "ChatGPT", "둘 다 (번갈아 사용)"])

        self.inp_profile = QLineEdit()
        self.inp_profile.setPlaceholderText("크롬 프로필 경로 (비워두면 기본 프로필 사용)")
        btn_browse = QPushButton("찾기")
        btn_browse.clicked.connect(self._browse_profile)

        profile_row = QHBoxLayout()
        profile_row.addWidget(self.inp_profile)
        profile_row.addWidget(btn_browse)
        profile_widget = QWidget()
        profile_widget.setLayout(profile_row)

        form.addRow("AI 엔진", self.cb_engine)
        form.addRow("크롬 프로필", profile_widget)
        return grp

    def _blogs_group(self) -> QGroupBox:
        grp = QGroupBox("블로그 계정")
        layout = QVBoxLayout(grp)

        # 테이블
        self.blog_table = QTableWidget(0, 4)
        self.blog_table.setHorizontalHeaderLabels(["플랫폼", "아이디/URL", "블로그명", ""])
        self.blog_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.blog_table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked)

        # 추가 버튼
        btn_row = QHBoxLayout()
        self.cb_platform = QComboBox()
        self.cb_platform.addItems(["naver", "tistory"])
        self.inp_blog_id = QLineEdit()
        self.inp_blog_id.setPlaceholderText("아이디 또는 티스토리 URL")
        self.inp_blog_name = QLineEdit()
        self.inp_blog_name.setPlaceholderText("블로그명")
        btn_add = QPushButton("추가")
        btn_add.clicked.connect(self._add_blog)

        btn_row.addWidget(self.cb_platform)
        btn_row.addWidget(self.inp_blog_id)
        btn_row.addWidget(self.inp_blog_name)
        btn_row.addWidget(btn_add)

        layout.addWidget(self.blog_table)
        layout.addLayout(btn_row)
        return grp

    # ── 이벤트 ───────────────────────────────────────────────
    def _browse_profile(self):
        path = QFileDialog.getExistingDirectory(self, "크롬 프로필 폴더 선택")
        if path:
            self.inp_profile.setText(path)

    def _add_blog(self):
        platform = self.cb_platform.currentText()
        blog_id = self.inp_blog_id.text().strip()
        blog_name = self.inp_blog_name.text().strip()
        if not blog_id:
            return
        row = self.blog_table.rowCount()
        self.blog_table.insertRow(row)
        self.blog_table.setItem(row, 0, QTableWidgetItem(platform))
        self.blog_table.setItem(row, 1, QTableWidgetItem(blog_id))
        self.blog_table.setItem(row, 2, QTableWidgetItem(blog_name))
        del_btn = QPushButton("삭제")
        del_btn.clicked.connect(lambda _, r=row: self._del_blog(r))
        self.blog_table.setCellWidget(row, 3, del_btn)
        self.inp_blog_id.clear()
        self.inp_blog_name.clear()

    def _del_blog(self, row: int):
        self.blog_table.removeRow(row)

    # ── 저장/로드 ─────────────────────────────────────────────
    def _load(self):
        b = self.cfg.get("business", {})
        self.inp_name.setText(b.get("name", ""))
        self.inp_region.setText(b.get("region", ""))
        self.inp_services.setText(", ".join(b.get("services", [])))
        self.inp_phone.setText(b.get("phone", ""))
        self.inp_address.setText(b.get("address", ""))

        ai = self.cfg.get("ai", {})
        engine_map = {"gemini": 0, "chatgpt": 1, "both": 2}
        self.cb_engine.setCurrentIndex(engine_map.get(ai.get("engine", "gemini"), 0))
        self.inp_profile.setText(ai.get("chrome_profile", ""))

        for blog in self.cfg.get("blogs", []):
            row = self.blog_table.rowCount()
            self.blog_table.insertRow(row)
            self.blog_table.setItem(row, 0, QTableWidgetItem(blog.get("platform", "")))
            self.blog_table.setItem(row, 1, QTableWidgetItem(blog.get("id", "")))
            self.blog_table.setItem(row, 2, QTableWidgetItem(blog.get("name", "")))
            del_btn = QPushButton("삭제")
            del_btn.clicked.connect(lambda _, r=row: self._del_blog(r))
            self.blog_table.setCellWidget(row, 3, del_btn)

    def _save(self):
        self.cfg["business"] = {
            "name": self.inp_name.text().strip(),
            "region": self.inp_region.text().strip(),
            "services": [s.strip() for s in self.inp_services.text().split(",") if s.strip()],
            "phone": self.inp_phone.text().strip(),
            "address": self.inp_address.text().strip(),
        }
        engine_list = ["gemini", "chatgpt", "both"]
        self.cfg["ai"] = {
            "engine": engine_list[self.cb_engine.currentIndex()],
            "chrome_profile": self.inp_profile.text().strip(),
        }
        blogs = []
        for row in range(self.blog_table.rowCount()):
            blogs.append({
                "platform": self.blog_table.item(row, 0).text(),
                "id": self.blog_table.item(row, 1).text(),
                "name": self.blog_table.item(row, 2).text(),
            })
        self.cfg["blogs"] = blogs
        config.save(self.cfg)
        QMessageBox.information(self, "저장", "설정이 저장되었습니다.")

    def get_config(self) -> dict:
        return self.cfg
