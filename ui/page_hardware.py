"""硬件监控页：温度 / 风扇 / 负载 实时面板"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QSizePolicy, QVBoxLayout, QWidget)

import theme as T
from ui.widgets import (Bar, Gauge, card, hbox, hr, icon_label, label, pill,
                        temp_color, vbox)


def _fmt_uptime(sec):
    sec = int(sec or 0)
    d, rem = divmod(sec, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    if d:
        return f"{d} 天 {h} 小时"
    if h:
        return f"{h} 小时 {m} 分"
    return f"{m} 分钟"


class MetricRow(QWidget):
    def __init__(self, name, kind, unit="", color=T.TEXT2, parent=None):
        super().__init__(parent)
        self._unit = unit
        self._color = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 9, 14, 9)
        lay.setSpacing(10)

        lay.addWidget(icon_label(kind, color, 16))
        lay.addWidget(label(name, color=T.TEXT, size="12px"))
        lay.addStretch(1)
        self.val = label("--", color=T.TEXT, size="13px", bold=True)
        self.val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self.val)
        self.setStyleSheet(f"border-bottom:1px solid {T.BORDER2};")

    def set(self, text, color=T.TEXT):
        # 每秒都调 setStyleSheet 会让 Qt 重新解析样式，只在颜色变化时更新
        if self.val.text() != text:
            self.val.setText(text)
        if color != self._color:
            self._color = color
            self.val.setStyleSheet(
                f"color:{color};font-size:13px;font-weight:600;")


class HardwarePage(QWidget):
    request_driver = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # ---------- hero ----------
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
        self.hero_title = label("硬件实时监控", "heroTitle")
        self.hero_sub = label("正在读取传感器…", "heroSub")
        tl.addWidget(self.hero_title)
        tl.addWidget(self.hero_sub)
        hl.addWidget(txt)
        hl.addStretch(1)

        self.driver_btn = QPushButton("安装传感器驱动")
        self.driver_btn.setObjectName("ghost")
        self.driver_btn.setCursor(Qt.PointingHandCursor)
        self.driver_btn.clicked.connect(self.request_driver.emit)
        self.driver_btn.hide()
        hl.addWidget(self.driver_btn)
        root.addWidget(hero)

        # ---------- 主体 ----------
        body = QHBoxLayout()
        body.setSpacing(14)

        # 左：指标列表
        left = card()
        left.setFixedWidth(360)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)

        head = QWidget()
        hhl = QHBoxLayout(head)
        hhl.setContentsMargins(14, 14, 14, 10)
        hhl.addWidget(label("实时指标", "cardTitle"))
        hhl.addStretch(1)
        self.live_dot = label("● 实时", color=T.GREEN, size="11px")
        hhl.addWidget(self.live_dot)
        ll.addWidget(head)

        self.rows = {}
        for key, name, kind, unit, color in [
            ("cpu_temp", "CPU 温度", "chip", "°C", T.ACCENT),
            ("gpu_temp", "显卡温度", "gpu", "°C", T.ACCENT),
            ("disk_temp", "硬盘温度", "disk", "°C", T.ACCENT),
            ("board_temp", "主板温度", "gear", "°C", T.ACCENT),
            ("fan", "风扇转速", "fan", " 转/分", T.TEXT2),
            ("cpu_load", "CPU 负载", "pulse", "%", T.GREEN),
            ("gpu_load", "GPU 负载", "gpu", "%", T.GREEN),
            ("mem", "内存使用", "memory", "%", T.GREEN),
            ("cpu_clock", "CPU 频率", "chip", " MHz", T.TEXT2),
            ("gpu_clock", "显卡频率", "gpu", " MHz", T.TEXT2),
            ("disk_busy", "磁盘活动", "disk", "%", T.TEXT2),
            ("uptime", "开机时长", "power", "", T.TEXT2),
        ]:
            row = MetricRow(name, kind, unit, color)
            self.rows[key] = row
            # 每行都带 stretch，多出来的高度均匀分给 12 行，
            # 而不是全部堆在卡片底部形成一块空白
            ll.addWidget(row, 1)


        self.protect = QWidget()
        pl = QHBoxLayout(self.protect)
        pl.setContentsMargins(14, 10, 14, 10)
        pl.setSpacing(8)
        pl.addWidget(icon_label("shield", T.GREEN, 16))
        pl.addWidget(label("硬件防护已开启", color=T.GREEN, size="12px"))
        pl.addStretch(1)
        self.protect.setStyleSheet(
            f"background:#16261c;border-top:1px solid {T.BORDER};"
            "border-bottom-left-radius:8px;border-bottom-right-radius:8px;")
        ll.addWidget(self.protect)
        body.addWidget(left)

        # 右：仪表 + 明细
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(14)

        gauges = QWidget()
        gl = QHBoxLayout(gauges)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setSpacing(14)
        self.g = {}
        for key, title in [("cpu", "CPU 温度"), ("gpu", "显卡温度"), ("board", "主板温度")]:
            c = card()
            cl = QVBoxLayout(c)
            cl.setContentsMargins(0, 12, 0, 14)
            cl.setSpacing(4)
            tl2 = QLabel(title)
            tl2.setAlignment(Qt.AlignCenter)
            tl2.setStyleSheet(f"color:{T.TEXT2};font-size:12px;")
            cl.addWidget(tl2)
            g = Gauge("°C", T.ACCENT, 104)
            cl.addWidget(g, 0, Qt.AlignHCenter)
            sub = QLabel("--")
            sub.setAlignment(Qt.AlignCenter)
            sub.setStyleSheet(f"color:{T.TEXT3};font-size:11px;")
            cl.addWidget(sub)
            self.g[key] = (g, sub)
            gl.addWidget(c)
        rl.addWidget(gauges)

        detail = card()
        dl = QVBoxLayout(detail)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(0)

        dh = QWidget()
        dhl = QHBoxLayout(dh)
        dhl.setContentsMargins(14, 12, 14, 10)
        dhl.addWidget(label("硬件明细", "cardTitle"))
        dhl.addStretch(1)
        self.chip_info = label("--", color=T.TEXT3, size="11px")
        dhl.addWidget(self.chip_info)
        dl.addWidget(dh)

        dl.addWidget(self._section("风扇转速"))
        self.fan_box = QVBoxLayout()
        self.fan_box.setContentsMargins(0, 0, 0, 0)
        self.fan_box.setSpacing(0)
        dl.addLayout(self.fan_box)

        self.fan_hint = label("未检测到风扇传感器（需传感器驱动）", color=T.TEXT3, size="12px")
        self.fan_hint.setContentsMargins(14, 4, 14, 10)
        dl.addWidget(self.fan_hint)

        dl.addWidget(self._section("磁盘温度"))
        self.disk_box = QVBoxLayout()
        self.disk_box.setContentsMargins(0, 0, 0, 0)
        self.disk_box.setSpacing(0)
        dl.addLayout(self.disk_box)

        dl.addWidget(self._section("设备信息"))
        self.info_box = QVBoxLayout()
        self.info_box.setContentsMargins(0, 0, 0, 0)
        self.info_box.setSpacing(0)
        dl.addLayout(self.info_box)
        self.info_rows = {}
        for key, name in (("cpu", "处理器"), ("gpu", "显卡"),
                          ("mem", "内存"), ("os", "系统")):
            self.info_rows[key] = self._info_row(name)

        dl.addStretch(1)

        rl.addWidget(detail, 1)
        body.addWidget(right, 1)
        root.addLayout(body, 1)

        self._fan_rows = []
        self._fan_sig = None
        self._disk_sig = None
        self._info_done = False

    def _section(self, text):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(14, 6, 14, 4)
        lb = QLabel(text)
        lb.setStyleSheet(f"color:{T.TEXT3};font-size:11px;")
        lay.addWidget(lb)
        lay.addStretch(1)
        return w

    def _info_row(self, name):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(14, 6, 14, 6)
        lay.setSpacing(12)
        lb = QLabel(name)
        lb.setFixedWidth(42)
        lb.setStyleSheet(f"color:{T.TEXT3};font-size:11px;")
        lay.addWidget(lb)
        val = QLabel("--")
        val.setStyleSheet(f"color:{T.TEXT2};font-size:12px;")
        lay.addWidget(val, 1)
        w.setStyleSheet(f"border-bottom:1px solid {T.BORDER2};")
        self.info_box.addWidget(w)
        return val

    # ---------- 数据更新 ----------
    def on_sample(self, d):
        cpu_t = d.get("cpu_temp")
        gpu_t = d.get("gpu_temp")
        board_t = d.get("board_temp")
        disks = d.get("disks") or []
        disk_t = max([x["temp"] for x in disks if x.get("temp")], default=None)

        # 显卡风扇：NVML 只给百分比，LHM 慢速 tick 才给转速
        gpu_fan = d.get("gpu_fan")
        gpu_fan_pct = d.get("gpu_fan_pct")
        case_fans = list(d.get("fans") or [])

        fan_rows = []
        if gpu_fan is not None:
            fan_rows.append(("显卡风扇", f"{gpu_fan:.0f} 转/分"))
        elif gpu_fan_pct is not None:
            fan_rows.append(("显卡风扇", "停转" if gpu_fan_pct <= 0
                             else f"{gpu_fan_pct:.0f}%"))
        for f in case_fans:
            fan_rows.append((f["name"], f"{f['rpm']:.0f} 转/分"))

        def t(v):
            return "--" if v is None else f"{v:.0f}"

        self.rows["cpu_temp"].set(f"{t(cpu_t)} °C", temp_color(cpu_t))
        self.rows["gpu_temp"].set(f"{t(gpu_t)} °C", temp_color(gpu_t))
        self.rows["disk_temp"].set(f"{t(disk_t)} °C", temp_color(disk_t))
        self.rows["board_temp"].set(f"{t(board_t)} °C", temp_color(board_t))

        if case_fans:
            total = sum(f["rpm"] for f in case_fans)
            self.rows["fan"].set(f"{total:.0f} 转/分")
        elif gpu_fan is not None:
            self.rows["fan"].set(f"{gpu_fan:.0f} 转/分")
        elif gpu_fan_pct is not None:
            self.rows["fan"].set("停转" if gpu_fan_pct <= 0 else f"{gpu_fan_pct:.0f}%")
        else:
            self.rows["fan"].set("-- 转/分", T.TEXT3)

        self.rows["cpu_load"].set(f"{(d.get('cpu') or 0):.0f}%")
        self.rows["gpu_load"].set(
            "--" if d.get("gpu") is None else f"{d['gpu']:.0f}%")
        self.rows["mem"].set(f"{d.get('mem_percent', 0):.0f}%")

        self.rows["cpu_clock"].set(f"{(d.get('cpu_clock') or 0) / 1000:.2f} GHz")
        gclk = d.get("gpu_clock")
        self.rows["gpu_clock"].set("--" if not gclk else f"{gclk / 1000:.2f} GHz")
        self.rows["disk_busy"].set(f"{(d.get('disk_busy') or 0):.0f}%")
        self.rows["uptime"].set(_fmt_uptime(d.get("uptime") or 0))

        for key, val in (("cpu", cpu_t), ("gpu", gpu_t), ("board", board_t)):
            g, sub = self.g[key]
            if val is None:
                g.set_value(0, "--", empty=True)
                sub.setText("需传感器驱动")
            else:
                g.set_value(min(1.0, val / 100.0), f"{val:.0f}°C")
                g.set_color(temp_color(val))
                sub.setText("正常" if val < 70 else ("偏高" if val < 85 else "过热"))

        gname = d.get("gpu_name") or "未检测到独显"
        self.chip_info.setText(f"{gname}")
        self._fill_info(d)

        fsig = tuple(fan_rows)
        if fsig != self._fan_sig:
            self._fan_sig = fsig
            self._render_fans(fan_rows)

        dsig = tuple((x["name"], x.get("temp"), x.get("life")) for x in disks)
        if dsig != self._disk_sig:
            self._disk_sig = dsig
            self._render_disks(disks)

        ok = d.get("driver_ok")
        self.driver_btn.setVisible(not ok)
        if ok:
            self.hero_sub.setText("全部传感器在线，数据每秒刷新一次")
        else:
            self.hero_sub.setText("CPU 温度与主板温度需要传感器驱动支持")
        self.hero_title.setText(
            "硬件实时监控" if ok else "硬件实时监控（部分受限）")

    def _fill_info(self, d):
        from core.util import fmt_gb, static_info
        if not self._info_done:
            si = static_info()
            self.info_rows["mem"].setText(fmt_gb(si["mem"]))
            self.info_rows["os"].setText(f"{si['os']}  {si['arch']}")
            self._info_done = True
        cpu = d.get("cpu_name")
        if cpu:
            self.info_rows["cpu"].setText(cpu)
        gpu = d.get("gpu_name")
        if gpu:
            self.info_rows["gpu"].setText(gpu)

    def _render_fans(self, fan_rows):
        while self.fan_box.count():
            item = self.fan_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._fan_rows = []
        for name, text in fan_rows[:6]:
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.setContentsMargins(14, 7, 14, 7)
            lay.addWidget(icon_label("fan", T.TEXT2, 15))
            lay.addWidget(label(name, color=T.TEXT, size="12px"))
            lay.addStretch(1)
            lay.addWidget(label(text, color=T.TEXT, size="12px", bold=True))
            w.setStyleSheet(f"border-bottom:1px solid {T.BORDER2};")
            self.fan_box.addWidget(w)
            self._fan_rows.append(w)
        self.fan_hint.setVisible(not fan_rows)

    def _render_disks(self, disks):
        for w in getattr(self, "_disk_rows", []):
            w.setParent(None)
            w.deleteLater()
        self._disk_rows = []
        for dk in disks[:5]:
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.setContentsMargins(14, 7, 14, 7)
            lay.addWidget(icon_label("disk", T.TEXT2, 15))
            nm = dk["name"]
            nm = nm[:26] + "…" if len(nm) > 26 else nm
            lay.addWidget(label(nm, color=T.TEXT, size="12px"))
            lay.addStretch(1)
            temp = dk.get("temp")
            lay.addWidget(label("--" if temp is None else f"{temp:.0f}°C",
                                color=temp_color(temp), size="12px", bold=True))
            w.setStyleSheet(f"border-bottom:1px solid {T.BORDER2};")
            self.disk_box.addWidget(w)
            self._disk_rows.append(w)
