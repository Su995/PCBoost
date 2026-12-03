"""服务管理页：按用途分组，批量开关"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QScrollArea,
                               QVBoxLayout, QWidget)

import theme as T
from core import svcmgr
from core.tasks import Worker
from ui.widgets import Switch, card, icon_label, label

GROUP_ICON = {
    "打印机、扫描仪和传真": "box",
    "蓝牙": "box",
    "VPN 和代理": "shield",
    "本地网络共享": "box",
    "远程控制": "box",
    "Windows 诊断与反馈": "gear",
    "虚拟化 Hyper-V": "chip",
}


class ServiceGroup(QFrame):
    changed = Signal(str)

    def __init__(self, group, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setStyleSheet(
            f"QFrame#card{{background:{T.CARD};border:1px solid {T.BORDER};"
            f"border-radius:8px;}}")
        self._group = group
        self._expanded = False
        self._busy = False
        self._worker = None
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        head = QWidget()
        head.setCursor(Qt.PointingHandCursor)
        hl = QHBoxLayout(head)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.setSpacing(10)

        hl.addWidget(icon_label(GROUP_ICON.get(self._group["title"], "gear"), T.TEXT2, 18))
        hl.addWidget(label(self._group["title"], color=T.TEXT, size="13px"))
        self.arrow = label("›", color=T.TEXT3, size="14px")
        self.arrow.setContentsMargins(4, 0, 0, 0)
        hl.addWidget(self.arrow)
        hl.addStretch(1)

        self.state = label("", color=T.GREEN, size="12px")
        hl.addWidget(self.state)
        hl.addSpacing(10)
        self.switch = Switch(True)
        self.switch.toggled.connect(self._toggle)
        hl.addWidget(self.switch)

        head.mousePressEvent = self._toggle_expand
        outer.addWidget(head)

        self.body = QWidget()
        bl = QVBoxLayout(self.body)
        bl.setContentsMargins(0, 0, 0, 8)
        bl.setSpacing(0)
        for m in self._group["members"]:
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(48, 6, 16, 6)
            rl.addWidget(label(m["display"][:40], color=T.TEXT2, size="12px"))
            rl.addStretch(1)
            mode = {"Auto": "自动", "Manual": "手动", "Disabled": "已禁用"}.get(m["mode"], m["mode"])
            st = "运行中" if m["state"] == "Running" else "已停止"
            rl.addWidget(label(f"{mode} · {st}", color=T.TEXT3, size="11px"))
            row.setStyleSheet(f"border-top:1px solid {T.BORDER2};")
            bl.addWidget(row)
        self.body.setVisible(False)
        outer.addWidget(self.body)

        self._sync()

    def _toggle_expand(self, _):
        self._expanded = not self._expanded
        self.body.setVisible(self._expanded)
        self.arrow.setText("⌄" if self._expanded else "›")

    def _sync(self):
        modes = [m["mode"] for m in self._group["members"]]
        off = sum(1 for m in modes if m == "Disabled")
        if off == 0:
            text, color = "已启用", T.GREEN
        elif off == len(modes):
            text, color = "已禁用", T.RED
        else:
            text, color = "部分禁用", T.ORANGE
        self.state.setText(text)
        self.state.setStyleSheet(f"color:{color};font-size:12px;")
        self.switch.blockSignals(True)
        self.switch.setChecked(off == 0)
        self.switch.blockSignals(False)

    def _toggle(self, on):
        if self._busy:
            return
        self._busy = True
        self.switch.setEnabled(False)
        self._worker = Worker(self._apply, on)
        self._worker.done.connect(lambda failed: self._done(on, failed))
        self._worker.failed.connect(lambda e: self._done(on, -1, str(e)))
        self._worker.start()

    def _apply(self, on):
        mode = "auto" if on else "disabled"
        failed = 0
        for m in self._group["members"]:
            ok, _ = svcmgr.set_start_type(m["name"], mode)
            if ok:
                m["mode"] = "Auto" if on else "Disabled"
            else:
                failed += 1
        return failed

    def _done(self, on, failed, err=None):
        self._busy = False
        self.switch.setEnabled(True)
        self._sync()
        if err:
            self.changed.emit(f"操作失败：{err}")
            return
        self.changed.emit(f"已{'启用' if on else '禁用'}「{self._group['title']}」"
                          + (f"，{failed} 项失败" if failed else "，重启后生效"))


class ServicesPage(QWidget):
    toast = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        hero = QWidget()
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(14)
        hl.addWidget(icon_label("gear", T.ACCENT, 46))
        txt = QWidget()
        tl = QVBoxLayout(txt)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(3)
        self.title = label("关掉不需要的后台服务，提升电脑运行速度！", "heroTitle")
        self.sub = label("修改服务启动类型后需重启电脑才完全生效", "heroSub")
        tl.addWidget(self.title)
        tl.addWidget(self.sub)
        hl.addWidget(txt)
        hl.addStretch(1)
        self.count = label("读取中…", color=T.TEXT3, size="11px")
        hl.addWidget(self.count)
        root.addWidget(hero)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet("background:transparent;border:none;")
        holder = QWidget()
        holder.setStyleSheet("background:transparent;")
        self.list = QVBoxLayout(holder)
        self.list.setContentsMargins(0, 0, 6, 0)
        self.list.setSpacing(10)
        self.list.addStretch(1)
        self.scroll.setWidget(holder)
        root.addWidget(self.scroll, 1)

        # 底部说明：分组列表通常只有七八行，下方留白太大会显得没做完，
        # 这里放一条状态图例 + 操作提示，既填满版面也解释清楚开关的后果
        foot = card()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(14, 10, 14, 10)
        fl.setSpacing(18)
        fl.addWidget(icon_label("shield", T.TEXT3, 16))
        fl.addWidget(label("关闭的服务只是改成「手动」启动，不会被删除，"
                           "随时可以在这里重新打开", color=T.TEXT3, size="11px"))
        fl.addStretch(1)
        for color, text in ((T.GREEN, "已启用"), (T.ORANGE, "部分禁用"),
                            (T.TEXT3, "已禁用")):
            dot = QLabel()
            dot.setFixedSize(6, 6)
            dot.setStyleSheet(f"background:{color};border-radius:3px;")
            fl.addWidget(dot)
            fl.addWidget(label(text, color=T.TEXT2, size="11px"))
        root.addWidget(foot, 0)

    def refresh(self):
        if self._worker and self._worker.isRunning():
            return
        self._worker = Worker(svcmgr.list_services)
        self._worker.done.connect(self._on_services)
        self._worker.failed.connect(lambda e: self.toast.emit(f"读取服务失败：{e}"))
        self._worker.start()

    def _on_services(self, services):
        groups, _ = svcmgr.build_groups(services)
        self.count.setText(f"共 {len(services)} 个服务，归入 {len(groups)} 组")

        while self.list.count() > 1:
            item = self.list.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for g in groups:
            w = ServiceGroup(g)
            w.changed.connect(self.toast.emit)
            self.list.insertWidget(self.list.count() - 1, w)
