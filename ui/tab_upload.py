"""업로드 탭 — 네이버/티스토리 발행"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QPushButton,
    QGroupBox, QComboBox, QCheckBox, QTextEdit,
    QHeaderView, QMessageBox, QTimeEdit,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTime
import datetime


class UploadWorker(QThread):
    progress = pyqtSignal(str)
    row_done = pyqtSignal(int, bool, str)   # row, success, message
    finished = pyqtSignal()

    def __init__(self, posts: list, blogs: list, cfg: dict):
        super().__init__()
        self.posts = posts    # [{row, keyword, content, platform, blog_id}]
        self.blogs = blogs
        self.cfg = cfg

    def run(self):
        for post in self.posts:
            self.progress.emit(f"업로드 중: {post['keyword']} → {post['platform']} / {post['blog_id']}")
            try:
                if post["platform"] == "naver":
                    from poster.naver import upload
                else:
                    from poster.tistory import upload
                upload(post["content"], post["keyword"], post["blog_id"], self.cfg)
                self.row_done.emit(post["row"], True, "완료")
            except Exception as e:
                self.row_done.emit(post["row"], False, str(e))
        self.finished.emit()


class UploadTab(QWidget):
    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self.posts = []   # [{keyword, content}]
        self._build_ui()

    def receive_posts(self, posts: list):
        """생성 탭에서 글 목록 수신"""
        self.posts = posts
        self._refresh_table()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # ── 블로그 선택 ────────────────────────────────
        blog_grp = QGroupBox("발행 대상 블로그")
        blog_v = QVBoxLayout(blog_grp)
        self.blog_checks = []
        self._refresh_blog_checks(blog_v)
        layout.addWidget(blog_grp)

        # ── 글 목록 테이블 ─────────────────────────────
        tbl_grp = QGroupBox("발행할 글 목록")
        tbl_v = QVBoxLayout(tbl_grp)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["키워드", "글 길이", "상태", ""])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        btn_row = QHBoxLayout()
        btn_refresh = QPushButton("목록 새로고침")
        btn_refresh.clicked.connect(self._refresh_table)
        btn_row.addWidget(btn_refresh)
        btn_row.addStretch()

        tbl_v.addLayout(btn_row)
        tbl_v.addWidget(self.table)
        layout.addWidget(tbl_grp)

        # ── 업로드 옵션 ────────────────────────────────
        opt_grp = QGroupBox("업로드 옵션")
        opt_h = QHBoxLayout(opt_grp)
        self.chk_schedule = QCheckBox("예약 발행")
        self.time_edit = QTimeEdit(QTime.currentTime())
        self.time_edit.setEnabled(False)
        self.chk_schedule.toggled.connect(self.time_edit.setEnabled)
        opt_h.addWidget(self.chk_schedule)
        opt_h.addWidget(self.time_edit)
        opt_h.addStretch()
        layout.addWidget(opt_grp)

        # ── 로그 + 실행 버튼 ───────────────────────────
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(120)
        layout.addWidget(self.log)

        btn_upload = QPushButton("업로드 시작")
        btn_upload.setStyleSheet("font-size:14px; padding:8px;")
        btn_upload.clicked.connect(self._start_upload)
        layout.addWidget(btn_upload)

    def _refresh_blog_checks(self, container_layout):
        for chk in self.blog_checks:
            chk.setParent(None)
        self.blog_checks.clear()
        for blog in self.cfg.get("blogs", []):
            chk = QCheckBox(f"[{blog['platform']}] {blog.get('name', blog['id'])}  ({blog['id']})")
            chk.setChecked(True)
            chk.setProperty("blog", blog)
            container_layout.addWidget(chk)
            self.blog_checks.append(chk)

    def _refresh_table(self):
        self.table.setRowCount(0)
        for post in self.posts:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(post["keyword"]))
            self.table.setItem(row, 1, QTableWidgetItem(f"{len(post['content'])}자"))
            self.table.setItem(row, 2, QTableWidgetItem("대기"))
            del_btn = QPushButton("제거")
            del_btn.clicked.connect(lambda _, r=row: self._remove_post(r))
            self.table.setCellWidget(row, 3, del_btn)

    def _remove_post(self, row: int):
        self.table.removeRow(row)
        if row < len(self.posts):
            self.posts.pop(row)

    def _start_upload(self):
        selected_blogs = [chk.property("blog") for chk in self.blog_checks if chk.isChecked()]
        if not selected_blogs:
            QMessageBox.warning(self, "경고", "업로드할 블로그를 선택해주세요.")
            return
        if not self.posts:
            QMessageBox.warning(self, "경고", "업로드할 글이 없습니다.")
            return

        # 각 글 × 각 블로그 조합
        tasks = []
        for row, post in enumerate(self.posts):
            for blog in selected_blogs:
                tasks.append({
                    "row": row,
                    "keyword": post["keyword"],
                    "content": post["content"],
                    "platform": blog["platform"],
                    "blog_id": blog["id"],
                })

        self._worker = UploadWorker(tasks, selected_blogs, self.cfg)
        self._worker.progress.connect(lambda msg: self.log.append(msg))
        self._worker.row_done.connect(self._on_row_done)
        self._worker.finished.connect(lambda: self.log.append("── 모든 업로드 완료 ──"))
        self._worker.start()

    def _on_row_done(self, row: int, success: bool, message: str):
        status = "✓ 완료" if success else f"✗ 실패: {message}"
        item = self.table.item(row, 2)
        if item:
            item.setText(status)
