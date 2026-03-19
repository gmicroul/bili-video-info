#!/usr/bin/env python3
# bilibili_stats_qt.py

import sys
import requests
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QTextEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel
)
from PySide6.QtCore import QTimer

API_URL = "https://api.bilibili.com/x/web-interface/view?bvid="

class BilibiliStatsUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bilibili 视频统计 (5 min 刷新)")
        self.resize(600, 400)

        # Create a session once so headers are reused
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com/",
        })

        # Main widget & layout
        main = QWidget()
        self.setCentralWidget(main)
        vbox = QVBoxLayout(main)

        # Instructions / status
        self.status_lbl = QLabel("输入 BVID（一个一行） → Load → Start")
        vbox.addWidget(self.status_lbl)

        # Text area for BVID list
        self.bvid_edit = QTextEdit()
        self.bvid_edit.setPlaceholderText("BVID 示例:\nBV1ZpwTzqEsw\nBV1xyz...")
        vbox.addWidget(self.bvid_edit)

        # Buttons
        btn_box = QHBoxLayout()
        self.load_btn = QPushButton("Load")
        self.load_btn.clicked.connect(self.load_bvids)
        btn_box.addWidget(self.load_btn)

        self.start_btn = QPushButton("Start")
        self.start_btn.clicked.connect(self.start_timer)
        btn_box.addWidget(self.start_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop_timer)
        self.stop_btn.setEnabled(False)
        btn_box.addWidget(self.stop_btn)

        vbox.addLayout(btn_box)

        # Table for results
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["BVID", "标题", "观看数", "点赞数"])
        self.table.horizontalHeader().setStretchLastSection(True)
        vbox.addWidget(self.table)

        # Timer for auto-refresh
        self.timer = QTimer()
        self.timer.setInterval(5 * 60 * 1000)  # 5 min
        self.timer.timeout.connect(self.refresh_all)

        # Load any existing list
        self.load_bvids()

    def load_bvids(self):
        try:
            with open("videos.txt", "r", encoding="utf-8") as f:
                text = f.read()
                self.bvid_edit.setPlainText(text)
        except FileNotFoundError:
            pass
        self.status_lbl.setText("BVID 列表已加载 (Ctrl+S 可保存)")

    def save_bvids(self):
        with open("videos.txt", "w", encoding="utf-8") as f:
            f.write(self.bvid_edit.toPlainText())

    def start_timer(self):
        self.save_bvids()
        self.refresh_all()
        self.timer.start()
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_lbl.setText("开始定时刷新 (每 5 分钟)")

    def stop_timer(self):
        self.timer.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_lbl.setText("已停止定时刷新")

    def fetch_video(self, bvid: str):
        try:
            url = API_URL + bvid
            r = self.session.get(url, timeout=10)
            if r.status_code != 200:
                print(f"Error fetching {bvid}: HTTP {r.status_code}")
                return None
            data = r.json()
            if data.get("code") != 0:
                print(f"BVID {bvid} API error: {data.get('message')} (code {data.get('code')})")
                return None
            d = data["data"]
            stat = d["stat"]
            return {
                "title": d.get("title", ""),
                "view": stat.get("view", 0),
                "like": stat.get("like", 0),
            }
        except Exception as e:
            print(f"Error fetching {bvid}: {e}")
            return None

    def refresh_one(self, row: int, bvid: str):
        # Show BVID first column
        self.table.setItem(row, 0, QTableWidgetItem(bvid))
        info = self.fetch_video(bvid)
        if info is None:
            self.table.setItem(row, 1, QTableWidgetItem("<no data>"))
            self.table.setItem(row, 2, QTableWidgetItem("⚠"))
            self.table.setItem(row, 3, QTableWidgetItem("⚠"))
        else:
            self.table.setItem(row, 1, QTableWidgetItem(info["title"]))
            self.table.setItem(row, 2, QTableWidgetItem(str(info["view"])) )
            self.table.setItem(row, 3, QTableWidgetItem(str(info["like"])) )

    def refresh_all(self):
        bvids = [
            line.strip()
            for line in self.bvid_edit.toPlainText().splitlines()
            if line.strip().startswith("BV")
        ]
        print("[DEBUG] refreshing", bvids)
        self.table.setRowCount(len(bvids))
        self.status_lbl.setText(f"正在抓取 {len(bvids)} 个视频…")
        for i, bvid in enumerate(bvids):
            self.refresh_one(i, bvid)
        self.status_lbl.setText("刷新完成")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = BilibiliStatsUI()
    win.show()
    sys.exit(app.exec())
