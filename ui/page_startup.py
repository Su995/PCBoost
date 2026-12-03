"""开机启动页"""
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel,
                               QMessageBox, QPushButton, QSizePolicy, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

import theme as T
from core import startupmgr
from core.tasks import Worker
from ui.widgets import BusyButton, Switch, card, hbox, icon_label, label


class StartupPage(QWidget):
    toast = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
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
        hl.addWidget(icon_label("power", T.ACCENT, 46))
        txt = QWidget()
        tl = QVBoxLayout(txt)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(3)
        self.title = label("正在读取开机启动项…", "heroTitle")
        self.sub = label("启动项过多会导致开机速度慢、电脑卡顿", "heroSub")
        tl.addWidget(self.title)
        tl.addWidget(self.sub)
        hl.addWidget(txt)
        hl.addStretch(1)

        self.opt_btn = BusyButton("禁用建议项")
        self.opt_btn.setObjectName("primary")
        self.opt_btn.setCursor(Qt.PointingHandCursor)
        self.opt_btn.setToolTip("把标记为「建议禁用」的启动项改成手动启动，不会删除")
        self.opt_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.opt_btn.setMinimumWidth(112)
        self.opt_btn.clicked.connect(self.disable_recommended)
        hl.addWidget(self.opt_btn)

        refresh = QPushButton("刷新")
        refresh.setObjectName("ghost")
        refresh.setCursor(Qt.PointingHandCursor)
        refresh.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        refresh.setMinimumWidth(64)
        refresh.clicked.connect(self.refresh)
        hl.addWidget(refresh)
        root.addWidget(hero)

        body = card()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["名称", "当前状态", "建议状态", "操作"])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.verticalHeader().setDefaultSectionSize(48)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in (1, 2, 3):
            hh.setSectionResizeMode(i, QHeaderView.Fixed)
        hh.setStretchLastSection(False)
        self.table.setColumnWidth(1, 112)
        self.table.setColumnWidth(2, 112)
        self.table.setColumnWidth(3, 104)
        bl.addWidget(self.table, 1)
        root.addWidget(body, 1)

    # ------------------------------------------------------------------
    def refresh(self):
        if self._worker and self._worker.isRunning():
            return
        self._worker = Worker(startupmgr.list_items)
        self._worker.done.connect(self._on_items)
        self._worker.failed.connect(lambda e: self.toast.emit(f"读取失败：{e}"))
        self._worker.start()

    def _on_items(self, items):
        self._items = items
        enabled = [i for i in items if i["enabled"]]
        suggest = [i for i in items if i["recommend"] == "建议禁用" and i["enabled"]]
        self.title.setText(f"{len(enabled)} 项已允许开机启动！")
        self.sub.setText(f"其中 {len(suggest)} 项建议禁用，启动项过多会拖慢开机速度"
                         if suggest else "当前启动项配置合理，暂无优化建议")
        self.opt_btn.setEnabled(bool(suggest))

        self.table.setRowCount(len(items))
        for r, it in enumerate(items):
            # 名称
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.setContentsMargins(14, 0, 0, 0)
            lay.setSpacing(10)
            lay.addWidget(icon_label("box", T.ACCENT if it["enabled"] else T.TEXT3, 18))
            col = QVBoxLayout()
            col.setSpacing(1)
            col.addWidget(label(it["name"][:30], color=T.TEXT, size="13px"))
            col.addWidget(label(it["source"], color=T.TEXT3, size="11px"))
            lay.addLayout(col)
            lay.addStretch(1)
            self.table.setCellWidget(r, 0, w)

            st = QTableWidgetItem("已允许" if it["enabled"] else "已禁用")
            st.setForeground(QColor(T.TEXT if it["enabled"] else T.TEXT3))
            self.table.setItem(r, 1, st)

            rec = QTableWidgetItem(it["recommend"])
            rec.setForeground(QColor(T.RED if it["recommend"] == "建议禁用" else T.TEXT2))
            self.table.setItem(r, 2, rec)

            sw = Switch(it["enabled"])
            sw.toggled.connect(lambda v, item=it: self._toggle(item, v))
            cell = QWidget()
            cel = QHBoxLayout(cell)
            cel.setContentsMargins(0, 0, 8, 0)
            cel.addStretch(1)
            cel.addWidget(sw, 0, Qt.AlignVCenter)
            cel.addStretch(1)
            self.table.setCellWidget(r, 3, cell)

    def _toggle(self, item, enabled):
        ok, msg = startupmgr.set_enabled(item, enabled)
        self.toast.emit(msg)
        if ok:
            self.refresh()
        else:
            self.refresh()

    def disable_recommended(self):
        targets = [i for i in self._items
                   if i["recommend"] == "建议禁用" and i["enabled"]]
        if not targets:
            self.toast.emit("没有需要禁用的启动项")
            return
        self.opt_btn.set_busy(True, "优化中…")
        # 先让按钮画出一帧进度圈，再做同步的注册表写入
        QTimer.singleShot(0, lambda: self._apply_disable(targets))

    def _apply_disable(self, targets):
        done = 0
        for it in targets:
            ok, _ = startupmgr.set_enabled(it, False)
            if ok:
                done += 1
        self.toast.emit(f"已禁用 {done} 项开机启动")
        self.refresh()
        QTimer.singleShot(450, lambda: self.opt_btn.set_busy(False))
