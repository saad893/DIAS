"""
DIAS UI - PySide6 Dashboard
Author  : Syed Saad
Version : 5.0.0
Theme   : Carbon Ember — charcoal blacks with amber/gold primary accent,
          warm slate surfaces, sage green for healthy states.
          Zero blue anywhere in the palette.
"""

import sys
from collections import deque
from datetime import datetime

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QScrollArea, QProgressBar, QSizePolicy,
    QTabWidget, QStatusBar, QAbstractItemView, QGroupBox,
)
from PySide6.QtCore import Qt, Signal, QObject, QTimer
from PySide6.QtGui import (
    QColor, QPainter, QPen, QBrush, QLinearGradient,
    QPainterPath, QPolygonF,
)
from PySide6.QtCore import QPointF

from core.event_bus import get_bus, Event

# ── Carbon Ember Palette ───────────────────────────────────────────────────────
# Primary  : Amber / Gold   — #D4A017 / #E8B84B
# Secondary: Sage Green     — #6B8F71 / #8BAF88   (healthy / ok states)
# Danger   : Warm Red       — #C0392B
# Warning  : Burnt Orange   — #CB6D2C
# Surfaces : Warm charcoal  — no cool-blue tints
# Text     : Warm off-white / warm grey

P = {
    # Backgrounds — warm charcoal family
    "base":       "#111010",   # window — near black with warm undertone
    "surface":    "#1a1918",   # card surface
    "surface2":   "#211f1e",   # alt rows / elevated
    "surface3":   "#2a2826",   # hover / selected

    # Borders — warm grey
    "border":     "#2e2c2a",
    "border_hi":  "#4a4540",   # slightly visible border on hover

    # Primary accent — Amber / Gold
    "amber":      "#D4A017",   # primary
    "amber_hi":   "#E8B84B",   # lighter amber — chart line, highlights
    "amber_dim":  "#8a6610",   # dark amber — muted

    # Secondary — Sage Green (healthy states only)
    "sage":       "#7aab80",   # healthy / running
    "sage_dim":   "#4d7252",

    # Tertiary — Warm Copper (charts, network)
    "copper":     "#b87333",
    "copper_hi":  "#d4894a",

    # Semantic
    "ok":         "#7aab80",   # sage green
    "warn":       "#CB6D2C",   # burnt orange
    "danger":     "#C0392B",   # warm red

    # Typography — warm off-whites and greys (no blue-grey)
    "t1":         "#f0ebe4",   # primary text — warm white
    "t2":         "#a09080",   # secondary
    "t3":         "#5a5048",   # tertiary / dim

    # Charts
    "chart_a":    "#E8B84B",   # CPU  — amber
    "chart_b":    "#7aab80",   # RAM  — sage
    "chart_c":    "#b87333",   # disk / net — copper
}

FONT_MONO = "Cascadia Code, Consolas, Courier New, monospace"
FONT_UI   = "Segoe UI, Inter, SF Pro Text, sans-serif"

CSS = f"""
* {{
    font-family: {FONT_UI};
    font-size: 13px;
}}
QMainWindow, QWidget {{
    background: {P['base']};
    color: {P['t1']};
}}
QFrame {{
    background: transparent;
    border: none;
}}
QLabel {{
    background: transparent;
    border: none;
    color: {P['t1']};
}}
QGroupBox {{
    background: {P['surface']};
    border: 1px solid {P['border']};
    border-radius: 8px;
    margin-top: 18px;
    padding: 12px 10px 10px 10px;
    color: {P['t1']};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    top: 4px;
    color: {P['t2']};
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}}
QTableWidget {{
    background: {P['surface']};
    border: 1px solid {P['border']};
    border-radius: 6px;
    gridline-color: {P['border']};
    color: {P['t1']};
    selection-background-color: {P['surface3']};
    selection-color: {P['t1']};
    alternate-background-color: {P['surface2']};
    outline: none;
}}
QTableWidget::item {{
    padding: 6px 12px;
    border: none;
    border-bottom: 1px solid {P['border']};
}}
QTableWidget::item:selected {{
    background: {P['surface3']};
}}
QHeaderView {{
    background: {P['surface']};
}}
QHeaderView::section {{
    background: {P['surface2']};
    color: {P['t3']};
    border: none;
    border-bottom: 1px solid {P['border_hi']};
    border-right: 1px solid {P['border']};
    padding: 8px 12px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}}
QScrollBar:vertical {{
    background: {P['base']};
    width: 4px;
    border-radius: 2px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {P['border_hi']};
    border-radius: 2px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: {P['base']};
    height: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {P['border_hi']};
    border-radius: 2px;
}}
QTabWidget::pane {{
    border: 1px solid {P['border']};
    border-radius: 8px;
    background: {P['surface']};
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {P['t3']};
    padding: 9px 22px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
}}
QTabBar::tab:selected {{
    color: {P['amber_hi']};
    border-bottom: 2px solid {P['amber']};
}}
QTabBar::tab:hover:!selected {{
    color: {P['t2']};
}}
QStatusBar {{
    background: {P['surface']};
    border-top: 1px solid {P['border']};
    color: {P['t3']};
    font-size: 11px;
    font-family: {FONT_MONO};
    padding: 0 14px;
}}
QSplitter::handle {{
    background: {P['border']};
}}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical   {{ height: 1px; }}
"""


# ── Line chart ─────────────────────────────────────────────────────────────────

class LineChart(QWidget):
    def __init__(self, color=P['chart_a'], maxpts=60, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._data: deque = deque([0.0] * maxpts, maxlen=maxpts)
        self.setMinimumHeight(72)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAttribute(Qt.WA_StyledBackground, False)

    def push(self, v: float):
        self._data.append(max(0.0, min(100.0, float(v))))
        self.update()

    def paintEvent(self, _):
        pts = list(self._data)
        n = len(pts)
        if n < 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        px, py = 2, 6

        def sx(i): return px + i * (w - 2*px) / (n - 1)
        def sy(v): return h - py - v * (h - 2*py) / 100.0

        # Grid
        gpen = QPen(QColor(P['border']), 1, Qt.DotLine)
        painter.setPen(gpen)
        for pct in (25, 50, 75):
            painter.drawLine(px, sy(pct), w - px, sy(pct))

        # Smooth path
        path = QPainterPath()
        path.moveTo(sx(0), sy(pts[0]))
        for i in range(1, n):
            cx = (sx(i-1) + sx(i)) / 2
            path.cubicTo(cx, sy(pts[i-1]), cx, sy(pts[i]), sx(i), sy(pts[i]))

        # Fill under
        fill = QPainterPath(path)
        fill.lineTo(sx(n-1), h)
        fill.lineTo(sx(0), h)
        fill.closeSubpath()
        grad = QLinearGradient(0, 0, 0, h)
        top_c = QColor(self._color); top_c.setAlpha(65)
        bot_c = QColor(self._color); bot_c.setAlpha(5)
        grad.setColorAt(0.0, top_c)
        grad.setColorAt(1.0, bot_c)
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawPath(fill)

        # Stroke
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(self._color, 1.8))
        painter.drawPath(path)

        # Terminal dot
        painter.setBrush(QBrush(self._color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(sx(n-1), sy(pts[-1])), 3, 3)
        painter.end()


# ── Metric card ────────────────────────────────────────────────────────────────

class MetricCard(QFrame):
    def __init__(self, label: str, color: str = P['amber'], parent=None):
        super().__init__(parent)
        self._base_color = color
        self.setMinimumWidth(155)
        self.setStyleSheet(f"""
            QFrame {{
                background: {P['surface']};
                border: 1px solid {P['border']};
                border-radius: 8px;
            }}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 12)
        root.setSpacing(5)

        self._lbl = QLabel(label.upper())
        self._lbl.setStyleSheet(
            f"color: {P['t3']}; font-size: 10px; font-weight: 700; letter-spacing: 2px;"
        )
        root.addWidget(self._lbl)

        self._val = QLabel("—")
        self._val.setStyleSheet(
            f"color: {color}; font-size: 26px; font-weight: 300; font-family: {FONT_MONO};"
        )
        root.addWidget(self._val)

        self._sub = QLabel("")
        self._sub.setStyleSheet(f"color: {P['t3']}; font-size: 11px;")
        root.addWidget(self._sub)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(2)
        self._bar.setStyleSheet(f"""
            QProgressBar {{ background: {P['border']}; border-radius: 1px; border: none; }}
            QProgressBar::chunk {{ background: {color}; border-radius: 1px; }}
        """)
        root.addWidget(self._bar)

        self._chart = LineChart(color=color)
        self._chart.setFixedHeight(60)
        root.addWidget(self._chart)

    def set_value(self, val: float, unit: str = "%", sub: str = ""):
        if val >= 85:   c = P['danger']
        elif val >= 65: c = P['warn']
        else:           c = self._base_color

        self._val.setText(f"{val:.1f}{unit}")
        self._val.setStyleSheet(
            f"color: {c}; font-size: 26px; font-weight: 300; font-family: {FONT_MONO};"
        )
        self._bar.setValue(int(val))
        self._bar.setStyleSheet(f"""
            QProgressBar {{ background: {P['border']}; border-radius: 1px; border: none; }}
            QProgressBar::chunk {{ background: {c}; border-radius: 1px; }}
        """)
        if sub:
            self._sub.setText(sub)
        self._chart.push(val)


# ── Usage row ──────────────────────────────────────────────────────────────────

class UsageRow(QWidget):
    def __init__(self, app: str, seconds: float, max_s: float, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 4, 2)
        row.setSpacing(10)

        name = QLabel(app[:28])
        name.setFixedWidth(148)
        name.setStyleSheet(f"color: {P['t2']}; font-size: 12px;")
        row.addWidget(name)

        bar = QProgressBar()
        bar.setRange(0, max(1, int(max_s)))
        bar.setValue(int(seconds))
        bar.setTextVisible(False)
        bar.setFixedHeight(3)
        bar.setStyleSheet(f"""
            QProgressBar {{ background: {P['border']}; border-radius: 1px; border: none; }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {P['amber_dim']}, stop:1 {P['amber']});
                border-radius: 1px;
            }}
        """)
        row.addWidget(bar, 1)

        m, s = int(seconds // 60), int(seconds % 60)
        t = QLabel(f"{m:02d}:{s:02d}")
        t.setFixedWidth(44)
        t.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        t.setStyleSheet(
            f"color: {P['amber_hi']}; font-size: 11px; font-family: {FONT_MONO};"
        )
        row.addWidget(t)


# ── Qt signal bridge ───────────────────────────────────────────────────────────

class Bridge(QObject):
    snapshot  = Signal(dict)
    procs     = Signal(list)
    app_chg   = Signal(dict)
    session   = Signal(dict)
    file_ev   = Signal(str, dict)
    alert     = Signal(str, str)
    rule_info = Signal(str)


# ── Small helpers ──────────────────────────────────────────────────────────────

def _divider():
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setFixedHeight(1)
    f.setStyleSheet(f"background: {P['border']}; border: none;")
    return f

def _state_pill(text: str, color: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setFixedHeight(22)
    lbl.setStyleSheet(f"""
        color: {color};
        border: 1px solid {color};
        border-radius: 3px;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.5px;
        padding: 0 10px;
    """)
    return lbl

def _section_lbl(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setStyleSheet(
        f"color: {P['t3']}; font-size: 10px; font-weight: 700; letter-spacing: 2px;"
    )
    return lbl

def _tbl(headers: list, stretch_col: int) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.horizontalHeader().setSectionResizeMode(stretch_col, QHeaderView.Stretch)
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(30)
    t.setShowGrid(False)
    return t


# ── Main window ────────────────────────────────────────────────────────────────

class DIASDashboard(QMainWindow):

    def __init__(self, orchestrator=None):
        super().__init__()
        self._orch = orchestrator
        self._bridge = Bridge()

        self.setWindowTitle("DIAS  —  Desktop Intelligence & Automation System")
        self.setMinimumSize(1300, 820)
        self.resize(1520, 940)
        self.setStyleSheet(CSS)

        self._build_ui()
        self._connect_signals()
        self._subscribe_bus()

        self._clk = QTimer(self)
        self._clk.timeout.connect(self._tick)
        self._clk.start(2000)
        self._tick()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(16, 12, 16, 10)
        v.setSpacing(10)

        v.addWidget(self._build_header())
        v.addWidget(self._build_cards())

        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(10)
        lv.addWidget(self._build_charts(), 2)
        lv.addWidget(self._build_procs(),  3)
        splitter.addWidget(left)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(10)
        rv.addWidget(self._build_activity(), 2)
        rv.addWidget(self._build_tabs(),     3)
        splitter.addWidget(right)

        splitter.setSizes([880, 600])
        v.addWidget(splitter, 1)

        sb = QStatusBar()
        sb.setFixedHeight(26)
        self.setStatusBar(sb)

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self) -> QFrame:
        frame = QFrame()
        frame.setFixedHeight(54)
        frame.setStyleSheet(f"""
            QFrame {{
                background: {P['surface']};
                border: 1px solid {P['border_hi']};
                border-radius: 8px;
            }}
        """)
        h = QHBoxLayout(frame)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(0)

        # Amber accent rule
        bar = QFrame()
        bar.setFixedSize(3, 30)
        bar.setStyleSheet(
            f"background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            f"stop:0 {P['amber_hi']}, stop:1 {P['amber_dim']}); "
            f"border-radius: 2px; border: none;"
        )
        h.addWidget(bar)
        h.addSpacing(14)

        title = QLabel("DIAS")
        title.setStyleSheet(
            f"color: {P['t1']}; font-size: 16px; font-weight: 700; letter-spacing: 3px;"
        )
        h.addWidget(title)

        h.addSpacing(14)
        sep = QFrame()
        sep.setFixedSize(1, 24)
        sep.setStyleSheet(f"background: {P['border_hi']}; border: none;")
        h.addWidget(sep)
        h.addSpacing(14)

        sub = QLabel("Desktop Intelligence  &  Automation System")
        sub.setStyleSheet(f"color: {P['t2']}; font-size: 13px;")
        h.addWidget(sub)

        h.addStretch()

        owner = QLabel("Syed Saad")
        owner.setStyleSheet(f"""
            color: {P['amber_hi']};
            background: {P['surface2']};
            border: 1px solid {P['amber_dim']};
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.5px;
            padding: 4px 14px;
        """)
        h.addWidget(owner)

        h.addSpacing(12)

        ver = QLabel("v1.0.0")
        ver.setStyleSheet(
            f"color: {P['t3']}; font-size: 11px; font-family: {FONT_MONO};"
        )
        h.addWidget(ver)

        return frame

    # ── Metric cards ──────────────────────────────────────────────────────────

    def _build_cards(self) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(10)
        self._c_cpu  = MetricCard("CPU",     P['amber'])
        self._c_ram  = MetricCard("Memory",  P['sage'])
        self._c_disk = MetricCard("Disk",    P['copper'])
        self._c_net  = MetricCard("Network", P['t2'])
        for c in [self._c_cpu, self._c_ram, self._c_disk, self._c_net]:
            h.addWidget(c)
        return w

    # ── Charts ────────────────────────────────────────────────────────────────

    def _build_charts(self) -> QGroupBox:
        box = QGroupBox("Performance Monitor  —  60-second rolling window")
        h = QHBoxLayout(box)
        h.setSpacing(10)

        def _panel(title, color):
            f = QFrame()
            f.setStyleSheet(f"""
                QFrame {{
                    background: {P['surface2']};
                    border: 1px solid {P['border']};
                    border-radius: 6px;
                }}
            """)
            fv = QVBoxLayout(f)
            fv.setContentsMargins(12, 10, 12, 10)
            fv.setSpacing(6)
            top = QHBoxLayout()
            lbl = QLabel(title.upper())
            lbl.setStyleSheet(
                f"color: {P['t3']}; font-size: 10px; font-weight: 700; letter-spacing: 2px;"
            )
            top.addWidget(lbl)
            top.addStretch()
            val_lbl = QLabel("0.0%")
            val_lbl.setStyleSheet(
                f"color: {color}; font-size: 13px; font-weight: 600; font-family: {FONT_MONO};"
            )
            top.addWidget(val_lbl)
            fv.addLayout(top)
            chart = LineChart(color=color)
            fv.addWidget(chart)
            return f, chart, val_lbl

        cpu_f, self._cpu_chart, self._cpu_val = _panel("CPU Usage",    P['chart_a'])
        ram_f, self._ram_chart, self._ram_val = _panel("Memory Usage", P['chart_b'])
        h.addWidget(cpu_f)
        h.addWidget(ram_f)
        return box

    # ── Process table ─────────────────────────────────────────────────────────

    def _build_procs(self) -> QGroupBox:
        box = QGroupBox("Running Processes")
        v = QVBoxLayout(box)
        v.setContentsMargins(8, 8, 8, 8)
        self._tbl_proc = _tbl(["PID", "Name", "CPU %", "MEM %", "State"], 1)
        self._tbl_proc.horizontalHeader().setDefaultSectionSize(90)
        v.addWidget(self._tbl_proc)
        return box

    # ── Activity ──────────────────────────────────────────────────────────────

    def _build_activity(self) -> QGroupBox:
        box = QGroupBox("Activity")
        v = QVBoxLayout(box)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(8)

        state_row = QHBoxLayout()
        self._pill_state = _state_pill("ACTIVE", P['ok'])
        self._pill_state.setFixedWidth(84)
        state_row.addWidget(self._pill_state)
        state_row.addStretch()
        v.addLayout(state_row)

        v.addWidget(_section_lbl("Active Application"))

        self._lbl_app = QLabel("Detecting…")
        self._lbl_app.setStyleSheet(
            f"color: {P['amber_hi']}; font-size: 14px; font-weight: 600;"
        )
        self._lbl_app.setWordWrap(True)
        v.addWidget(self._lbl_app)

        self._lbl_win = QLabel("")
        self._lbl_win.setStyleSheet(f"color: {P['t3']}; font-size: 11px;")
        self._lbl_win.setWordWrap(True)
        v.addWidget(self._lbl_win)

        v.addWidget(_divider())
        v.addWidget(_section_lbl("Session Usage"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._usage_w = QWidget()
        self._usage_w.setStyleSheet("background: transparent;")
        self._usage_vbox = QVBoxLayout(self._usage_w)
        self._usage_vbox.setContentsMargins(0, 0, 0, 0)
        self._usage_vbox.setSpacing(4)
        self._usage_vbox.addStretch()
        scroll.setWidget(self._usage_w)
        v.addWidget(scroll, 1)
        return box

    # ── Tabs ──────────────────────────────────────────────────────────────────

    def _build_tabs(self) -> QTabWidget:
        tabs = QTabWidget()

        fw = QWidget(); fl = QVBoxLayout(fw); fl.setContentsMargins(6, 6, 6, 6)
        self._tbl_files = _tbl(["Timestamp", "Event", "Filename", "Directory"], 2)
        fl.addWidget(self._tbl_files)
        tabs.addTab(fw, "File Events")

        lw = QWidget(); ll = QVBoxLayout(lw); ll.setContentsMargins(6, 6, 6, 6)
        self._tbl_log = _tbl(["Timestamp", "Level", "Message"], 2)
        ll.addWidget(self._tbl_log)
        tabs.addTab(lw, "System Log")

        return tabs

    # ── Wiring ────────────────────────────────────────────────────────────────

    def _connect_signals(self):
        self._bridge.snapshot.connect(self._on_snap)
        self._bridge.procs.connect(self._on_procs)
        self._bridge.app_chg.connect(self._on_app)
        self._bridge.session.connect(self._on_session)
        self._bridge.file_ev.connect(self._on_file)
        self._bridge.alert.connect(self._on_alert)
        self._bridge.rule_info.connect(self._on_rule)

    def _subscribe_bus(self):
        bus = get_bus()
        bus.subscribe("monitor.snapshot",        lambda e: self._bridge.snapshot.emit(e.payload))
        bus.subscribe("monitor.process_list",    lambda e: self._bridge.procs.emit(e.payload.get("processes", [])))
        bus.subscribe("activity.app_changed",    lambda e: self._bridge.app_chg.emit(e.payload))
        bus.subscribe("activity.session_update", lambda e: self._bridge.session.emit(e.payload))
        bus.subscribe("file.created",            lambda e: self._bridge.file_ev.emit("created",  e.payload))
        bus.subscribe("file.modified",           lambda e: self._bridge.file_ev.emit("modified", e.payload))
        bus.subscribe("file.deleted",            lambda e: self._bridge.file_ev.emit("deleted",  e.payload))
        bus.subscribe("file.moved",              lambda e: self._bridge.file_ev.emit("moved",    e.payload))
        bus.subscribe("monitor.cpu_high",        lambda e: self._bridge.alert.emit("CPU",    f"CPU spike  {e.payload.get('cpu_percent','?')}%"))
        bus.subscribe("monitor.ram_high",        lambda e: self._bridge.alert.emit("MEMORY", f"Memory pressure  {e.payload.get('ram_percent','?')}%"))
        bus.subscribe("rules.rule_added",        lambda e: self._bridge.rule_info.emit(f"Rule registered: {e.payload.get('rule_name')}"))

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_snap(self, p: dict):
        cpu  = p["cpu"]["percent"]
        ram  = p["ram"]["percent"]
        disk = p["disk"]["percent"]
        net  = p.get("network", {})
        recv = round(net.get("bytes_recv", 0) / 1e6, 1)
        sent = round(net.get("bytes_sent", 0) / 1e6, 1)
        self._c_cpu.set_value(cpu,  "%",   f"{p['cpu']['count_logical']} cores  /  {p['cpu']['freq_mhz']} MHz")
        self._c_ram.set_value(ram,  "%",   f"{p['ram']['used_gb']} GB  /  {p['ram']['total_gb']} GB")
        self._c_disk.set_value(disk,"%",   f"{p['disk']['free_gb']} GB free")
        self._c_net.set_value(recv, " MB", f"sent  {sent} MB")
        self._cpu_chart.push(cpu)
        self._ram_chart.push(ram)
        self._cpu_val.setText(f"{cpu:.1f}%")
        self._ram_val.setText(f"{ram:.1f}%")

    def _on_procs(self, procs: list):
        self._tbl_proc.setRowCount(0)
        for proc in procs[:14]:
            r = self._tbl_proc.rowCount()
            self._tbl_proc.insertRow(r)
            cpu = proc['cpu']
            cpu_c  = QColor(P['danger']) if cpu > 50 else QColor(P['warn']) if cpu > 20 else QColor(P['t2'])
            stat_c = QColor(P['sage'])   if proc['status'] == 'running'     else QColor(P['t3'])
            cells = [
                (str(proc['pid']),     None,   Qt.AlignCenter),
                (proc['name'][:40],    None,   Qt.AlignLeft | Qt.AlignVCenter),
                (f"{cpu:.1f}",         cpu_c,  Qt.AlignCenter),
                (f"{proc['mem']:.2f}", None,   Qt.AlignCenter),
                (proc['status'],       stat_c, Qt.AlignCenter),
            ]
            for col, (text, fg, align) in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setTextAlignment(align)
                if fg:
                    item.setForeground(fg)
                self._tbl_proc.setItem(r, col, item)

    def _on_app(self, p: dict):
        self._lbl_app.setText(p.get("current_app", "Unknown"))
        self._lbl_win.setText(p.get("window_title", "")[:90])
        self._log("INFO", f"Focus: {p.get('current_app', '?')}")

    def _on_session(self, p: dict):
        idle = p.get("is_idle", False)
        if idle:
            self._pill_state.setText("IDLE")
            self._pill_state.setStyleSheet(f"""
                color: {P['warn']}; border: 1px solid {P['warn']};
                border-radius: 3px; font-size: 10px; font-weight: 700;
                letter-spacing: 1.5px; padding: 0 10px;
            """)
        else:
            self._pill_state.setText("ACTIVE")
            self._pill_state.setStyleSheet(f"""
                color: {P['ok']}; border: 1px solid {P['ok']};
                border-radius: 3px; font-size: 10px; font-weight: 700;
                letter-spacing: 1.5px; padding: 0 10px;
            """)

        usage = p.get("usage", {})
        top = sorted(usage.items(), key=lambda x: x[1], reverse=True)[:10]
        mx = top[0][1] if top else 1

        for i in reversed(range(self._usage_vbox.count())):
            item = self._usage_vbox.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        for app, secs in top:
            self._usage_vbox.addWidget(UsageRow(app, secs, mx))
        self._usage_vbox.addStretch()

    def _on_file(self, etype: str, p: dict):
        ts = datetime.now().strftime("%H:%M:%S")
        cm = {
            "created":  P['sage'],
            "modified": P['warn'],
            "deleted":  P['danger'],
            "moved":    P['copper_hi'],
        }
        self._tbl_files.insertRow(0)
        for col, (text, fg) in enumerate([
            (ts,                            None),
            (etype.upper(),                 QColor(cm.get(etype, P['t2']))),
            (p.get("filename",  "")[:44],   None),
            (p.get("directory", "")[-38:],  None),
        ]):
            item = QTableWidgetItem(text)
            if fg:
                item.setForeground(fg)
            self._tbl_files.setItem(0, col, item)
        if self._tbl_files.rowCount() > 80:
            self._tbl_files.removeRow(80)

    def _on_alert(self, level: str, msg: str):
        self._log(level, msg)
        self.statusBar().showMessage(f"  {level}  {msg}", 6000)

    def _on_rule(self, msg: str):
        self._log("RULE", msg)

    def _log(self, level: str, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        lc = {
            "CPU":    P['danger'],
            "MEMORY": P['danger'],
            "RULE":   P['amber'],
            "INFO":   P['t3'],
        }
        self._tbl_log.insertRow(0)
        for col, (text, fg) in enumerate([
            (ts,    None),
            (level, QColor(lc.get(level, P['t3']))),
            (msg,   None),
        ]):
            item = QTableWidgetItem(text)
            if fg:
                item.setForeground(fg)
            self._tbl_log.setItem(0, col, item)
        if self._tbl_log.rowCount() > 300:
            self._tbl_log.removeRow(300)

    def _tick(self):
        ts = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        if self._orch:
            st  = self._orch.status()
            run = sum(1 for e in st["engines"] if e.get("running"))
            self.statusBar().showMessage(
                f"  DIAS  |  {run}/{st['engine_count']} engines  |  {ts}  |  Syed Saad"
            )
        else:
            self.statusBar().showMessage(f"  DIAS  |  {ts}  |  Syed Saad")

    def closeEvent(self, ev):
        if self._orch:
            self._orch.stop_all()
        ev.accept()


# ── Entry point ────────────────────────────────────────────────────────────────

def launch_dashboard(orchestrator=None):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("DIAS")
    app.setOrganizationName("Syed Saad")
    w = DIASDashboard(orchestrator=orchestrator)
    w.show()
    return app.exec()
