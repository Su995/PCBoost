"""进程调优页：实时曲线 + 进程日志"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import theme as T
from ui.widgets import BusyButton, LineChart, card, hbox, icon_label, label, pill


class Legend(QWidget):
    def __init__(self, text, color, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 3, 10, 3)
        lay.setSpacing(6)
        dot = QLabel()
        dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background:{color};border-radius:3px;")
        lay.addWidget(dot)
        self.text = QLabel(text)
        self.text.setStyleSheet(f"color:{T.TEXT};font-size:11px;")
        lay.addWidget(self.text)
        self.setStyleSheet(f"border:1px solid {T.BORDER};border-radius:3px;"
                           "background:#1c1c21;")

    def set(self, text):
        self.text.setText(text)


class ProcessPage(QWidget):
    kill_process = Signal(int, str)
    request_optimize = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._log_sig = None
        self._seeded = False
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # hero
        hero = QWidget()
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(14)
        hl.addWidget(icon_label("process", T.ACCENT, 46))
        txt = QWidget()
        tl = QVBoxLayout(txt)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(3)
        self.title = label("当前运行进程 -- 个，高占用进程 0 个", "heroTitle")
        self.sub = label("实时监控进程资源占用，异常时自动记录", "heroSub")
        tl.addWidget(self.title)
        tl.addWidget(self.sub)
        hl.addWidget(txt)
        hl.addStretch(1)
        self.btn = BusyButton("整理空闲进程")
        self.btn.setObjectName("primary")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setToolTip("把长时间空闲进程的工作集换出到页面文件。\n"
                            "任务管理器里的内存数字会下降，被换出的进程\n"
                            "下次访问内存时需要重新读盘，可能短暂变慢。")
        self.btn.clicked.connect(self.request_optimize.emit)
        hl.addWidget(self.btn)
        root.addWidget(hero)

        # 当前占用最高的进程：固定三行，只改文字，不重建控件
        top_card = card()
        tcl = QVBoxLayout(top_card)
        tcl.setContentsMargins(14, 8, 14, 8)
        tcl.setSpacing(2)
        tcl.addWidget(label("当前占用最高", "cardTitle"))
        self.top_rows = []
        for _ in range(3):
            r = QLabel("—")
            r.setStyleSheet(f"color:{T.TEXT2};font-size:11px;")
            tcl.addWidget(r)
            self.top_rows.append(r)
        top_card.setFixedHeight(104)
        root.addWidget(top_card, 0)

        # 图表
        chart_card = card()
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(14, 12, 14, 10)
        cl.setSpacing(6)
        self.chart = LineChart([("smooth", "#2f81f7"),
                                ("cpu", "#2ecc71"),
                                ("mem", "#f0a020")], max_points=120)
        cl.addWidget(self.chart, 1)

        lh = QHBoxLayout()
        lh.setContentsMargins(0, 0, 0, 0)
        lh.setSpacing(8)
        lh.addStretch(1)
        self.lg_s = Legend("系统流畅度：--", "#2f81f7")
        self.lg_c = Legend("CPU 利用率：--", "#2ecc71")
        self.lg_m = Legend("内存使用率：--", "#f0a020")
        for w in (self.lg_s, self.lg_c, self.lg_m):
            lh.addWidget(w)
        cl.addLayout(lh)
        root.addWidget(chart_card, 1)

        # 日志表
        log_card = card()
        ll = QVBoxLayout(log_card)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)
        head = QWidget()
        hhl = QHBoxLayout(head)
        hhl.setContentsMargins(16, 12, 16, 8)
        hhl.addWidget(label("进程日志", "cardTitle"))
        hhl.addStretch(1)
        self.count = label("最近 0 条", color=T.TEXT3, size="11px")
        hhl.addWidget(self.count)
        ll.addWidget(head)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["进程名称", "时间", "CPU 利用率", "内存占用", "操作"])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.verticalHeader().setDefaultSectionSize(32)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.Fixed)
        hh.setSectionResizeMode(2, QHeaderView.Fixed)
        hh.setSectionResizeMode(3, QHeaderView.Fixed)
        hh.setSectionResizeMode(4, QHeaderView.Fixed)
        self.table.setColumnWidth(1, 120)
        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 120)
        self.table.setColumnWidth(4, 180)
        for c in (2, 3):
            self.table.horizontalHeaderItem(c).setTextAlignment(
                Qt.AlignRight | Qt.AlignVCenter)
        ll.addWidget(self.table, 1)
        log_card.setFixedHeight(210)
        root.addWidget(log_card, 0)

    def on_sample(self, d):
        total = d.get("total_procs", 0)
        high = d.get("high_procs", 0)
        self.title.setText(f"当前运行进程 {total} 个，高占用进程 {high} 个")
        self.sub.setText("高占用进程会拖慢系统，可在此直接结束"
                         if high else "系统运行平稳，未发现异常占用")

        s, c, m = d.get("smooth", 0), d.get("cpu", 0), d.get("mem_percent", 0)
        if not self._seeded:
            # 第一次进这个页面时，用后台攒下的历史把曲线补满
            self._seeded = True
            hist = d.get("hist") or ()
            if len(hist) > 1:
                self.chart.seed(list(zip(*hist)))
        self.chart.push([s, c, m])
        self.lg_s.set(f"系统流畅度：{s}%")
        self.lg_c.set(f"CPU 利用率：{c:.0f}%")
        self.lg_m.set(f"内存使用率：{m:.0f}%")
        self._fill_top(d.get("procs") or [])
        self._fill_log(d.get("log") or [])

    def set_busy(self, on):
        self.btn.set_busy(on, "整理中…" if on else None)

    def _fill_top(self, procs):
        # procs 已由采样线程按占用排序；只更新三个 QLabel 的文本
        for i, row in enumerate(self.top_rows):
            if i < len(procs):
                p = procs[i]
                name = (p.get("name") or "?")[:24]
                row.setText(f"{i + 1}. {name}    {p.get('cpu', 0):.1f}%")
            else:
                row.setText(f"{i + 1}. —")

    def _fill_log(self, logs):
        sig = tuple((x.get("time"), x.get("name"), x.get("action")) for x in logs)
        if sig == self._log_sig:
            return
        self._log_sig = sig
        self.count.setText(f"最近 {len(logs)} 条")

        if not logs:
            self.table.clearSpans()
            self.table.setRowCount(1)
            hint = QTableWidgetItem("暂无异常记录，系统运行正常")
            hint.setForeground(QColor(T.TEXT3))
            self.table.setItem(0, 0, hint)
            self.table.setSpan(0, 0, 1, 5)
            return

        self.table.clearSpans()
        self.table.setRowCount(len(logs))
        from core.util import fmt_bytes
        for r, item in enumerate(logs):
            n = QTableWidgetItem(item["name"][:30])
            n.setForeground(QColor(T.TEXT))
            self.table.setItem(r, 0, n)

            t = QTableWidgetItem(item["time"])
            t.setForeground(QColor(T.TEXT3))
            self.table.setItem(r, 1, t)

            cpu = item.get("cpu")
            c = QTableWidgetItem("--" if cpu is None else f"{cpu:.2f}%")
            c.setForeground(QColor(T.RED if (cpu or 0) >= 25 else T.TEXT2))
            c.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(r, 2, c)

            mem = item.get("mem")
            mm = QTableWidgetItem("--" if mem is None else fmt_bytes(mem))
            mm.setForeground(QColor(T.TEXT2))
            mm.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(r, 3, mm)

            a = QTableWidgetItem(item["action"])
            a.setForeground(QColor(T.TEXT2))
            self.table.setItem(r, 4, a)
