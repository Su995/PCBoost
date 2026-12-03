"""性能优化首页：CPU / GPU / 垃圾 / 内存 / 进程"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import theme as T
from core.tasks import Worker
from ui.widgets import (Bar, BusyButton, Gauge, card, hbox, icon_label, label,
                        temp_color, vbox)

PROC_ROWS = 9           # 首页进程表固定行数，避免每次刷新重建控件


class StatCol(QWidget):
    def __init__(self, unit="", name="", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.val = label("--", color=T.TEXT, size="13px", bold=True)
        self.unit = label(name, color=T.TEXT2, size="11px")
        lay.addWidget(self.val)
        lay.addWidget(self.unit)

    def set(self, text):
        self.val.setText(text)


class HomePage(QWidget):
    request_clean = Signal()
    request_memopt = Signal()
    goto_process = Signal()
    kill_process = Signal(int, str)
    request_driver = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._junk_bytes = 0
        self._proc_rows = []
        self._row_pid = {}
        self._high_color = None
        self._build()

    # ------------------------------------------------------------------
    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # ---------------- hero ----------------
        hero = QWidget()
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(14)
        self.hero_icon = icon_label("chip", T.ACCENT, 46)
        hl.addWidget(self.hero_icon)

        txt = QWidget()
        tl = QVBoxLayout(txt)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(3)
        self.hero_title = label("当前电脑性能：良好", "heroTitle")
        self.hero_sub = label("电脑运行平稳，数据每秒刷新", "heroSub")
        tl.addWidget(self.hero_title)
        tl.addWidget(self.hero_sub)
        hl.addWidget(txt)
        hl.addStretch(1)

        self.opt_btn = BusyButton("立即优化")
        self.opt_btn.setObjectName("primary")
        self.opt_btn.setCursor(Qt.PointingHandCursor)
        self.opt_btn.clicked.connect(self.request_clean.emit)
        hl.addWidget(self.opt_btn)
        root.addWidget(hero)

        # ---------------- 主体 ----------------
        body = QHBoxLayout()
        body.setSpacing(14)

        # 左列
        left = QWidget()
        left.setFixedWidth(272)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(14)

        # CPU
        cpu_card = card()
        cl = QVBoxLayout(cpu_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(8)
        ch = QHBoxLayout()
        ch.setContentsMargins(0, 0, 0, 0)
        ch.addWidget(label("CPU", "cardTitle"))
        ch.addStretch(1)
        self.cpu_name = label("--", color=T.TEXT3, size="11px")
        ch.addWidget(self.cpu_name)
        cl.addLayout(ch)

        cg = QHBoxLayout()
        cg.setContentsMargins(0, 0, 0, 0)
        cg.setSpacing(6)
        self.g_cpu = Gauge("%", T.ACCENT, 104)
        self.g_cpu_t = Gauge("°C", T.ACCENT, 104)
        cg.addWidget(self.g_cpu, 0, Qt.AlignHCenter)
        cg.addWidget(self.g_cpu_t, 0, Qt.AlignHCenter)
        cl.addLayout(cg)

        cb = QHBoxLayout()
        cb.setContentsMargins(4, 0, 4, 0)
        self.cpu_freq = StatCol("核心频率")
        self.cpu_power = StatCol("功耗")
        cb.addWidget(self.cpu_freq)
        cb.addStretch(1)
        cb.addWidget(self.cpu_power)
        cl.addLayout(cb)
        ll.addWidget(cpu_card)

        # GPU
        gpu_card = card()
        gl = QVBoxLayout(gpu_card)
        gl.setContentsMargins(16, 14, 16, 14)
        gl.setSpacing(8)
        gh = QHBoxLayout()
        gh.setContentsMargins(0, 0, 0, 0)
        gh.addWidget(label("GPU", "cardTitle"))
        gh.addStretch(1)
        self.gpu_name = label("--", color=T.TEXT3, size="11px")
        gh.addWidget(self.gpu_name)
        gl.addLayout(gh)

        gg = QHBoxLayout()
        gg.setContentsMargins(0, 0, 0, 0)
        gg.setSpacing(6)
        self.g_gpu = Gauge("%", T.ACCENT, 104)
        self.g_gpu_t = Gauge("°C", T.ACCENT, 104)
        gg.addWidget(self.g_gpu, 0, Qt.AlignHCenter)
        gg.addWidget(self.g_gpu_t, 0, Qt.AlignHCenter)
        gl.addLayout(gg)

        gb = QHBoxLayout()
        gb.setContentsMargins(4, 0, 4, 0)
        self.gpu_freq = StatCol("核心频率")
        self.gpu_power = StatCol("功耗")
        gb.addWidget(self.gpu_freq)
        gb.addStretch(1)
        gb.addWidget(self.gpu_power)
        gl.addLayout(gb)
        ll.addWidget(gpu_card)
        ll.addStretch(1)
        body.addWidget(left)

        # 右列
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(14)

        top = QHBoxLayout()
        top.setSpacing(14)

        # 系统垃圾
        junk = card()
        jl = QVBoxLayout(junk)
        jl.setContentsMargins(16, 14, 16, 14)
        jl.setSpacing(10)
        jh = QHBoxLayout()
        jh.setContentsMargins(0, 0, 0, 0)
        jh.setSpacing(6)
        jh.addWidget(label("系统垃圾", "cardTitle"))
        jh.addWidget(label("?", color=T.TEXT3, size="11px"))
        jh.addStretch(1)
        jh.addWidget(label("自动", color=T.TEXT2, size="11px"))
        jl.addLayout(jh)
        self.junk_bar = Bar(T.RED, 6)
        jl.addWidget(self.junk_bar)
        jl.addStretch(1)
        jb = QHBoxLayout()
        jb.setContentsMargins(0, 0, 0, 0)
        self.junk_val = label("--", "bigValue")
        self.junk_hint = label("扫描中…", "metric")
        col = QVBoxLayout()
        col.setSpacing(1)
        col.addWidget(self.junk_val)
        col.addWidget(self.junk_hint)
        jb.addLayout(col)
        jb.addStretch(1)
        self.clean_btn = QPushButton("一键清理")
        self.clean_btn.setObjectName("ghost")
        self.clean_btn.setCursor(Qt.PointingHandCursor)
        self.clean_btn.clicked.connect(self.request_clean.emit)
        jb.addWidget(self.clean_btn)
        jl.addLayout(jb)
        top.addWidget(junk, 1)

        # 内存
        mem = card()
        ml = QVBoxLayout(mem)
        ml.setContentsMargins(16, 14, 16, 14)
        ml.setSpacing(10)
        mh = QHBoxLayout()
        mh.setContentsMargins(0, 0, 0, 0)
        mh.addWidget(label("内存", "cardTitle"))
        mh.addStretch(1)
        mh.addWidget(label("自动", color=T.TEXT2, size="11px"))
        ml.addLayout(mh)
        self.mem_bar = Bar(T.ACCENT, 6)
        ml.addWidget(self.mem_bar)
        ml.addStretch(1)
        mb = QHBoxLayout()
        mb.setContentsMargins(0, 0, 0, 0)
        self.mem_used = label("--", "bigValue")
        self.mem_free = label("--", "bigValue")
        u1 = QVBoxLayout(); u1.setSpacing(1)
        u1.addWidget(self.mem_used); u1.addWidget(label("已使用", "metric"))
        u2 = QVBoxLayout(); u2.setSpacing(1)
        u2.addWidget(self.mem_free); u2.addWidget(label("空闲", "metric"))
        mb.addLayout(u1)
        mb.addSpacing(26)
        mb.addLayout(u2)
        mb.addStretch(1)
        self.mem_btn = BusyButton("一键优化", spin_color=T.BLUE_L)
        self.mem_btn.setObjectName("ghost")
        self.mem_btn.setCursor(Qt.PointingHandCursor)
        self.mem_btn.setToolTip("把长时间空闲进程的工作集换出到页面文件。\n"
                                "任务管理器里的占用数字会下降，但被换出的进程下次\n"
                                "访问内存时需要重新读盘，可能短暂变慢。")
        self.mem_btn.clicked.connect(self.request_memopt.emit)
        mb.addWidget(self.mem_btn)
        ml.addLayout(mb)
        top.addWidget(mem, 2)

        rl.addLayout(top, 0)

        # 系统 + 进程表
        sysc = card()
        sl = QVBoxLayout(sysc)
        sl.setContentsMargins(16, 12, 16, 12)
        sl.setSpacing(8)
        sl.addWidget(label("系统", "cardTitle"))
        self.sys_bar = Bar(T.ACCENT, 6)
        sl.addWidget(self.sys_bar)

        sh = QHBoxLayout()
        sh.setContentsMargins(0, 0, 0, 0)
        self.smooth_val = label("--", "bigValue")
        self.smooth_hint = label("流畅度", "metric")
        c1 = QVBoxLayout(); c1.setSpacing(1)
        c1.addWidget(self.smooth_val); c1.addWidget(self.smooth_hint)
        sh.addLayout(c1)
        sh.addSpacing(30)
        self.adjust_val = label("--", "bigValue")
        self.adjust_hint = label("调节中进程", "metric")
        c2 = QVBoxLayout(); c2.setSpacing(1)
        c2.addWidget(self.adjust_val); c2.addWidget(self.adjust_hint)
        sh.addLayout(c2)
        sh.addStretch(1)
        self.proc_btn = QPushButton("开启进程优化")
        self.proc_btn.setObjectName("ghost")
        self.proc_btn.setCursor(Qt.PointingHandCursor)
        self.proc_btn.clicked.connect(self.goto_process.emit)
        sh.addWidget(self.proc_btn)
        sl.addLayout(sh)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["进程名称", "CPU", "内存", "操作"])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.verticalHeader().setDefaultSectionSize(34)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in (1, 2, 3):
            hh.setSectionResizeMode(i, QHeaderView.Fixed)
        self.table.setColumnWidth(1, 90)
        self.table.setColumnWidth(2, 110)
        self.table.setColumnWidth(3, 70)
        for c in (1, 2):
            self.table.horizontalHeaderItem(c).setTextAlignment(
                Qt.AlignRight | Qt.AlignVCenter)
        sl.addWidget(self.table, 1)

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 2, 0, 0)
        foot.addStretch(1)
        self.foot_total = label("总进程数 -- 个", color=T.TEXT2, size="11px")
        self.foot_high = label("高占用进程数 -- 个", color=T.TEXT, size="11px", bold=True)
        foot.addWidget(self.foot_total)
        foot.addSpacing(16)
        foot.addWidget(self.foot_high)
        sl.addLayout(foot)

        rl.addWidget(sysc, 1)
        body.addWidget(right, 1)
        root.addLayout(body, 1)

    # ------------------------------------------------------------------
    def set_junk(self, items, scanning=False):
        total = sum(i["size"] for i in items)
        self._junk_bytes = total
        from core.util import fmt_bytes
        self.junk_val.setText(fmt_bytes(total) if total else "0 B")
        self.junk_hint.setText("扫描中…" if scanning else "可清理")
        self.junk_bar.set_value(min(1.0, total / (8 * 1024 ** 3)))

    def set_scanning(self, on):
        self.junk_hint.setText("扫描中…" if on else "可清理")
        self.clean_btn.setEnabled(not on)

    def set_optimizing(self, on):
        self.opt_btn.set_busy(on, "清理中…" if on else None)

    def set_mem_busy(self, on):
        self.mem_btn.set_busy(on, "整理中…" if on else None)

    def on_sample(self, d):
        cpu = d.get("cpu") or 0
        self.g_cpu.set_value(cpu / 100.0, f"{cpu:.0f}%")

        ct = d.get("cpu_temp")
        if ct is None:
            self.g_cpu_t.set_value(0, "--", empty=True)
        else:
            self.g_cpu_t.set_value(min(1, ct / 100), f"{ct:.0f}°C")
            self.g_cpu_t.set_color(temp_color(ct))

        self.cpu_freq.set(f"{d.get('cpu_clock') or 0:.0f} MHz")
        pw = d.get("cpu_power")
        self.cpu_power.set("-- W" if not pw else f"{pw:.1f} W")

        gpu = d.get("gpu")
        if gpu is None:
            self.g_gpu.set_value(0, "--", empty=True)
        else:
            self.g_gpu.set_value(gpu / 100.0, f"{gpu:.0f}%")

        gt = d.get("gpu_temp")
        if gt is None:
            self.g_gpu_t.set_value(0, "--", empty=True)
        else:
            self.g_gpu_t.set_value(min(1, gt / 100), f"{gt:.0f}°C")
            self.g_gpu_t.set_color(temp_color(gt))

        self.gpu_freq.set(f"{d.get('gpu_clock') or 0:.0f} MHz" if d.get("gpu_clock") else "-- MHz")
        gp = d.get("gpu_power")
        self.gpu_power.set(f"{gp:.0f} W" if gp else "-- W")
        gname = d.get("gpu_name") or ""
        if gname.startswith("NVIDIA GeForce "):
            gname = gname[len("NVIDIA GeForce "):]
        self.gpu_name.setText(gname[:16] if gname else "未检测到")
        cname = d.get("cpu_name") or ""
        if cname.startswith("Intel Core "):
            cname = cname[len("Intel Core "):]
        elif cname.startswith("Intel "):
            cname = cname[len("Intel "):]
        self.cpu_name.setText(cname[:16] if cname else "")

        mp = d.get("mem_percent", 0)
        self.mem_bar.set_value(mp / 100.0)
        from core.util import fmt_gb
        self.mem_used.setText(fmt_gb(d.get("mem_used", 0)))
        self.mem_free.setText(fmt_gb(d.get("mem_total", 0) - d.get("mem_used", 0)))

        score = d.get("smooth", 0)
        self.sys_bar.set_value(score / 100.0)
        self.smooth_val.setText(f"{score}%")
        high = d.get("high_procs", 0)
        self.adjust_val.setText(f"{high} 个" if high else "无")
        self.foot_total.setText(f"总进程数 {d.get('total_procs', 0)} 个")
        self.foot_high.setText(f"高占用进程数 {high} 个")
        if self._high_color != bool(high):
            self._high_color = bool(high)
            self.foot_high.setStyleSheet(
                f"color:{T.RED if high else T.TEXT};font-size:11px;font-weight:600;")

        if score >= 85:
            self.hero_title.setText("当前电脑性能：良好")
            self.hero_sub.setText("电脑运行平稳，数据每秒刷新")
        elif score >= 60:
            self.hero_title.setText("当前电脑性能：一般")
            self.hero_sub.setText("有进程占用偏高，建议查看进程列表")
        else:
            self.hero_title.setText("当前电脑性能：偏慢")
            self.hero_sub.setText("资源占用较高，建议清理并关闭高占用进程")

        self._fill_procs(d.get("procs") or [])

    def _fill_procs(self, procs):
        from core.util import fmt_bytes
        top = procs[:PROC_ROWS]
        if not self._proc_rows:
            self._build_proc_rows()

        for r in range(PROC_ROWS):
            n, c, m = self._proc_rows[r]
            if r < len(top):
                p = top[r]
                name = p["name"]
                self._row_pid[r] = (p["pid"], name)
                n.setText(name[:34])
                c.setText(f"{p['cpu']:.2f}%")
                c.setForeground(QColor(T.RED if p["cpu"] >= 25 else T.TEXT2))
                m.setText(fmt_bytes(p["mem"]))
            else:
                self._row_pid[r] = (None, "")
                n.setText("")
                c.setText("")
                m.setText("")

    def _build_proc_rows(self):
        self._proc_rows = []
        self._row_pid = {}
        self.table.setRowCount(PROC_ROWS)
        for r in range(PROC_ROWS):
            n = QTableWidgetItem("")
            n.setForeground(QColor(T.TEXT))
            c = QTableWidgetItem("")
            c.setForeground(QColor(T.TEXT2))
            c.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            m = QTableWidgetItem("")
            m.setForeground(QColor(T.TEXT2))
            m.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(r, 0, n)
            self.table.setItem(r, 1, c)
            self.table.setItem(r, 2, m)

            btn = QPushButton("结束")
            btn.setObjectName("rowAction")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, row=r: self._kill_row(row))
            self.table.setCellWidget(r, 3, btn)
            self._proc_rows.append((n, c, m))

    def _kill_row(self, row):
        pid, name = self._row_pid.get(row, (None, ""))
        if pid:
            self.kill_process.emit(pid, name)
