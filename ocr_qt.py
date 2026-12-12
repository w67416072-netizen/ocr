"""PySide6 interface for the OCR data classification tool.

Run with: ``python ocr_qt.py``

OCR API calls and ``ocr_data.json`` persistence are provided by the standalone
``qt_backend.py`` module.
"""
#测试124004568
from __future__ import annotations

import os
import base64
import subprocess
import sys
import copy
import ctypes
import json
import shutil
import tempfile
import zipfile
import re
import time
from html import escape as html_escape
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from PySide6.QtCore import (
    Qt, Signal, QSize, QThreadPool, QUrl, QRect, QRectF, QPoint, QPointF, QTimer, QDate, QItemSelectionModel,
    QPropertyAnimation, QEvent, QObject,
)
from PySide6.QtGui import (
    QAction, QBrush, QColor, QDesktopServices, QFont, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QPolygonF, QIcon, QImageReader, QTextCharFormat,
    QKeySequence, QShortcut, QTextCursor, QTextLength, QTextTable, QCursor,
)
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QDialog, QFileDialog, QFormLayout, QFrame,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QAbstractItemView,
    QLineEdit, QDateEdit, QMainWindow, QMessageBox, QPushButton, QRadioButton, QScrollArea,
    QCheckBox,
    QSizePolicy, QSpinBox, QDoubleSpinBox, QStackedWidget, QTableWidget, QTableWidgetItem,
    QTextEdit, QVBoxLayout, QWidget, QInputDialog, QComboBox,
    QListWidget, QListWidgetItem, QSplitter, QMenu, QDialogButtonBox, QColorDialog,
    QTabWidget, QStyledItemDelegate, QToolButton, QProxyStyle, QStyle,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib import font_manager, rcParams

from qt_backend import (
    MODE_NAMES, OCRWorker, Repository, image_hash, key_available, parse_line,
)
import qt_backend


APP_DIR = qt_backend.APP_DIR
BLANK_LINE_MARKER = "~"
YELLOW = "#FFC400"
YELLOW_DARK = "#D49A00"
INK = "#17191C"
MUTED = "#6F747C"
SURFACE = "#FFFFFF"
BACKGROUND = "#F7F8FA"
BORDER = "#E8EAED"
GROUP_C_GREEN = "#16A269"
GROUP_D_LIGHT_BLUE = "#5AA9E6"
EXCEL_EXPORT_FORMAT_NAMES = {
    "standard": "标准格式（分类 | 名称 | 组值）",
    "grouped": "分组格式（辈分 | t1(A组) | t2(C组) | t3(B组) | d(D组)）",
}
EXCEL_EXPORT_FORMAT_SHORT_NAMES = {
    "standard": "标准格式",
    "grouped": "分组格式",
}
REPORT_FORMAT_NAMES = {
    "legacy": "仅名称",
    "columns": "三列",
    "grouped": "表格",
}

for _font_path in (Path(r"C:\Windows\Fonts\msyh.ttc"), Path(r"C:\Windows\Fonts\msyh.ttf")):
    if _font_path.exists():
        font_manager.fontManager.addfont(str(_font_path))
        rcParams["font.sans-serif"] = [font_manager.FontProperties(fname=str(_font_path)).get_name()]
        break
rcParams["axes.unicode_minus"] = False


STYLE = f"""
* {{
    font-family: "Microsoft YaHei UI";
    font-size: 12px;
    color: {INK};
}}
QMainWindow, QWidget#appRoot {{ background: {BACKGROUND}; }}
QFrame#header {{ background: #FFFFFF; border-bottom: 1px solid {BORDER}; }}
QFrame#sidebar {{ background: #FCFCFC; border-right: 1px solid {BORDER}; }}
QFrame#card {{ background: #FFFFFF; border: 1px solid #EEF0F2; border-radius: 8px; }}
QFrame#card[panelRole="parameters"] {{
    background: #FFFFFF; border: 1px solid #E7E9EC; border-radius: 12px;
}}
QFrame#collapsibleSection {{
    background: #FFFFFF; border: 1px solid #E7E9EC; border-radius: 8px;
}}
QFrame#collapsibleHeader {{
    background: #FFFFFF; border: 0; border-radius: 8px;
}}
QFrame#collapsibleHeader:hover {{ background: #FFF9E9; }}
QLabel#collapsibleTitle {{ font-size: 12px; font-weight: 700; }}
QLabel#collapsibleArrow {{ color: #6F747C; font-size: 12px; font-weight: 700; }}
QLabel#appTitle {{ font-size: 15px; font-weight: 700; }}
QLabel#sectionTitle {{ font-size: 12px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; font-size: 10px; }}
QPushButton {{
    min-height: 34px; padding: 0 14px; background: #F6F7F9;
    border: 1px solid #ECEEF1; border-radius: 8px;
}}
QPushButton:hover {{ background: #FFF8DF; border-color: #F4D66B; }}
QPushButton:pressed {{ background: #FFEDAD; }}
QPushButton:disabled {{ color: #A9ADB4; background: #F4F5F6; }}
QPushButton#primary {{ background: {YELLOW}; border-color: {YELLOW}; font-weight: 700; }}
QPushButton#primary:hover {{ background: #F2B900; border-color: #F2B900; }}
QPushButton#recognitionMode:checked {{
    background: {YELLOW}; border-color: {YELLOW}; color: {INK}; font-weight: 700;
}}
QPushButton#recognitionMode:checked:hover {{
    background: #F2B900; border-color: #F2B900;
}}
QPushButton#nav {{
    text-align: left; min-height: 52px; max-height: 52px; padding-left: 16px; border: 0;
    border-radius: 0; background: transparent; font-size: 13px;
}}
QPushButton#nav:hover {{ background: #FFF9E9; }}
QPushButton#nav:checked {{
    background: #FFF7E3; color: #30343A; border-left: 3px solid {YELLOW};
    padding-left: 13px;
}}
QToolButton {{
    min-height: 34px; padding: 0 14px; background: #F6F7F9;
    border: 1px solid #ECEEF1; border-radius: 8px;
}}
QToolButton:hover {{ background: #FFF8DF; border-color: #F4D66B; }}
QToolButton:pressed {{ background: #FFEDAD; }}
QToolButton:disabled {{ color: #A9ADB4; background: #F4F5F6; }}
QToolButton::menu-button {{
    border-left: 1px solid #ECEEF1; border-radius: 0 8px 8px 0; width: 16px;
}}
QToolButton::menu-button:hover {{ background: #FFF8DF; border-color: #F4D66B; }}
QLineEdit, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QTableWidget {{
    background: #FFFFFF; border: 1px solid #E2E5E9; border-radius: 7px;
    selection-background-color: #FFE58A;
}}
QLineEdit, QDateEdit, QSpinBox, QDoubleSpinBox {{ min-height: 34px; padding: 0 9px; }}
/* 数字框仅保留直接输入，彻底移除右侧的上下微调按钮。 */
QSpinBox, QDoubleSpinBox {{
    qproperty-buttonSymbols: NoButtons;
}}
QComboBox {{
    combobox-popup: 0;
}}
QTableWidget {{ border-radius: 0; gridline-color: #ECEEF1; }}
QHeaderView::section {{
    background: #F7F8FA; border: 0; border-bottom: 1px solid #E3E5E8;
    padding: 8px; font-weight: 600;
}}
QScrollArea {{ border: 0; background: transparent; }}
QScrollArea#paramsScroll,
QScrollArea#paramsScroll > QWidget > QWidget,
QWidget#paramsContent {{ background: transparent; }}
"""


class ButtonTextMinimumSizeFilter(QObject):
    """Keep every textual button large enough for its complete label."""

    _REFRESH_EVENTS = {
        QEvent.Type.Polish,
        QEvent.Type.Show,
        QEvent.Type.FontChange,
        QEvent.Type.StyleChange,
    }

    @staticmethod
    def apply(button: QPushButton) -> None:
        text = button.text()
        if not text:
            return
        metrics = button.fontMetrics()
        lines = text.splitlines() or [text]
        text_width = max(metrics.horizontalAdvance(line.replace("&", "")) for line in lines)
        icon_width = button.iconSize().width() + 6 if not button.icon().isNull() else 0

        # The shared button style uses 14 px padding on both sides.  Retain a
        # small inner margin for locally styled buttons that use less padding.
        required_width = max(36, text_width + icon_width + 28)
        required_height = max(24, metrics.height() * len(lines) + 12)
        if button.maximumWidth() < required_width:
            button.setMaximumWidth(required_width)
        if button.minimumWidth() < required_width:
            button.setMinimumWidth(required_width)
        if button.maximumHeight() < required_height:
            button.setMaximumHeight(required_height)
        if button.minimumHeight() < required_height:
            button.setMinimumHeight(required_height)

    def eventFilter(self, watched: QObject, event) -> bool:
        if isinstance(watched, QPushButton) and event.type() in self._REFRESH_EVENTS:
            self.apply(watched)
        return super().eventFilter(watched, event)


def ensure_button_text_minimums(root: QWidget) -> None:
    """Refresh text-safe button dimensions after a layout-scale change."""
    for button in root.findChildren(QPushButton):
        ButtonTextMinimumSizeFilter.apply(button)


class ComboBoxDropdownStyle(QProxyStyle):
    """Disable Fusion's centered combo popup so dropdowns open below by default."""

    def styleHint(self, hint, option=None, widget=None, returnData=None):  # noqa: N802
        if hint == QStyle.StyleHint.SH_ComboBox_Popup:
            return 0
        return super().styleHint(hint, option, widget, returnData)


def position_dropdown_popup(
    anchor: QWidget,
    popup: QWidget | None,
    min_width: int | None = None,
) -> None:
    """Align a dropdown popup's left edge with its anchor and open below unless space is insufficient."""
    if popup is None or popup is anchor.window():
        return
    if min_width is not None and popup.width() < min_width:
        popup.resize(min_width, popup.height())

    below_left = anchor.mapToGlobal(QPoint(0, anchor.height()))
    above_left = anchor.mapToGlobal(QPoint(0, 0))
    popup_width = popup.width() if popup.width() > 0 else popup.sizeHint().width()
    popup_height = popup.height() if popup.height() > 0 else popup.sizeHint().height()

    x = below_left.x()
    y = below_left.y()

    anchor_center = anchor.mapToGlobal(anchor.rect().center())
    screen = (
        QApplication.screenAt(anchor_center)
        or anchor.screen()
        or QApplication.primaryScreen()
    )
    if screen is not None:
        available = screen.availableGeometry()
        avail_left = available.x()
        avail_right = available.x() + available.width()
        avail_top = available.y()
        avail_bottom = available.y() + available.height()

        space_below = avail_bottom - below_left.y()
        space_above = above_left.y() - avail_top

        if space_below >= popup_height:
            y = below_left.y()
        elif space_above >= popup_height or space_above > space_below:
            y = max(avail_top, above_left.y() - popup_height)
        else:
            y = below_left.y()

        if x + popup_width > avail_right:
            x = max(avail_left, avail_right - popup_width)
        if x < avail_left:
            x = avail_left

    popup.move(x, y)


class ComboBoxPopupAlignmentFilter(QObject):
    """Keep every combo-box and date-edit popup aligned to its anchor's left edge."""

    @staticmethod
    def _reposition_if_visible(
        anchor: QWidget, popup: QWidget, min_width: int | None = None
    ) -> None:
        try:
            if anchor.isVisible() and popup.isVisible():
                position_dropdown_popup(anchor, popup, min_width=min_width)
        except RuntimeError:
            pass

    def eventFilter(self, watched: QObject, event) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Show and isinstance(watched, QWidget):
            parent = watched.parent()
            if isinstance(parent, QComboBox):
                view = parent.view()
                if view is not None and view.window() is watched:
                    min_width = parent.width()
                    position_dropdown_popup(parent, watched, min_width=min_width)
                    QTimer.singleShot(
                        0,
                        lambda combo=parent, popup=watched, width=min_width: (
                            self._reposition_if_visible(combo, popup, width)
                        ),
                    )
            elif isinstance(parent, QDateEdit) and bool(
                watched.windowFlags() & Qt.WindowType.Popup
            ):
                position_dropdown_popup(parent, watched)
                QTimer.singleShot(
                    0,
                    lambda editor=parent, popup=watched: (
                        self._reposition_if_visible(editor, popup)
                    ),
                )
        return super().eventFilter(watched, event)


def add_shadow(widget: QWidget, blur: int = 14, opacity: int = 14) -> None:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, 2)
    effect.setColor(QColor(20, 25, 35, opacity))
    widget.setGraphicsEffect(effect)


def show_bottom_right_toast(
    widget: QWidget | None,
    title: str,
    message: str = "",
    state: str = "success",
    duration: int = 3200,
    prefer_main_window: bool = False,
) -> None:
    """在当前窗口（或主窗口）右下角弹出非阻塞提示框，替代居中模态弹窗。"""
    text = f"{title}：{message}" if message else title
    text = text.replace("\n", " · ")
    host: QWidget | None = None
    if widget is not None:
        win = widget.window()
        if prefer_main_window and win is not None and win.parentWidget() is not None:
            host = win.parentWidget().window()
        else:
            host = win
    if host is None:
        host = QApplication.activeWindow()
    if host is None:
        return
    ocr_page = getattr(host, "ocr_page", None)
    if ocr_page is not None and hasattr(ocr_page, "_show_top_notice") and (
        host.isActiveWindow() or prefer_main_window or not isinstance(host, QDialog)
    ):
        ocr_page._show_top_notice(state, text, duration)
        return

    styles = {
        "success": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
        "done": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
        "warning": ("#FFF7E6", "#A35B00", "#F3D19C", "⚠"),
        "info": ("#EFF6FF", "#245FA8", "#BFDBFE", "ℹ"),
        "error": ("#FFF1F1", "#B42318", "#F4B8B5", "✕"),
    }
    background, foreground, border, icon = styles.get(state, styles["info"])
    previous = getattr(host, "_floating_toast", None)
    if previous is not None:
        try:
            previous.close()
            previous.deleteLater()
        except RuntimeError:
            pass
    toast = QFrame(host)
    toast.setObjectName("bottomRightToast")
    toast.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    toast.setFixedWidth(min(380, max(260, host.width() - 40)))
    toast.setStyleSheet(
        f"QFrame#bottomRightToast {{background:{background};border:1px solid {border};border-radius:8px;}}"
        f"QLabel {{background:transparent;color:{foreground};border:0;padding:8px 12px;font-weight:600;}}"
    )
    add_shadow(toast, blur=18, opacity=24)
    layout = QHBoxLayout(toast)
    layout.setContentsMargins(4, 2, 8, 2)
    label = QLabel(f"  {icon}  {text}")
    label.setWordWrap(True)
    layout.addWidget(label, 1)
    toast.adjustSize()
    margin = 20
    x = max(margin, host.width() - toast.width() - margin)
    y = max(margin, host.height() - toast.height() - margin)
    toast.move(x, y)
    toast.show()
    toast.raise_()
    timer = QTimer(toast)
    timer.setSingleShot(True)
    timer.timeout.connect(toast.close)
    timer.start(max(1000, int(duration)))
    toast._close_timer = timer
    host._floating_toast = toast


def card(parent: QWidget | None = None) -> QFrame:
    frame = QFrame(parent)
    frame.setObjectName("card")
    add_shadow(frame)
    return frame


def sidebar_icon(kind: str) -> QIcon:
    """Create a state-aware vector icon without relying on icon fonts."""
    icon = QIcon()
    normal_color = "#B2B6BC" if kind == "menu" else "#747980"
    states = (
        (normal_color, QIcon.Mode.Normal, QIcon.State.Off),
        ("#4F545B", QIcon.Mode.Active, QIcon.State.Off),
        ("#25282C", QIcon.Mode.Normal, QIcon.State.On),
        ("#25282C", QIcon.Mode.Active, QIcon.State.On),
        ("#B2B6BC", QIcon.Mode.Disabled, QIcon.State.Off),
    )
    for color, mode, state in states:
        pixmap = QPixmap(28, 28)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if kind == "menu":
            painter.drawLine(7, 9, 21, 9)
            painter.drawLine(7, 14, 21, 14)
            painter.drawLine(7, 19, 21, 19)
        elif kind == "home":
            painter.drawLine(5, 13, 14, 5)
            painter.drawLine(14, 5, 23, 13)
            painter.drawRoundedRect(QRect(7, 12, 14, 11), 1.5, 1.5)
            painter.drawRect(QRect(12, 17, 4, 6))
        elif kind == "ocr":
            painter.drawRoundedRect(QRect(6, 5, 16, 18), 2, 2)
            painter.drawRect(QRect(10, 9, 8, 10))
            painter.drawLine(8, 7, 11, 7)
        elif kind == "image":
            painter.drawRoundedRect(QRect(5, 6, 18, 16), 2, 2)
            painter.drawEllipse(QRect(16, 9, 3, 3))
            painter.drawLine(7, 19, 12, 14)
            painter.drawLine(12, 14, 16, 18)
            painter.drawLine(16, 18, 19, 15)
            painter.drawLine(19, 15, 22, 19)
        elif kind == "history":
            painter.drawEllipse(QRect(6, 6, 16, 16))
            painter.drawLine(14, 9, 14, 15)
            painter.drawLine(14, 15, 18, 17)
            painter.drawLine(8, 5, 10, 3)
            painter.drawLine(18, 3, 20, 5)
        elif kind == "key":
            painter.drawEllipse(QRect(5, 5, 9, 9))
            painter.drawLine(12, 12, 22, 22)
            painter.drawLine(18, 18, 21, 15)
            painter.drawLine(20, 20, 23, 17)
        elif kind == "stats":
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRect(5, 14, 4, 9), 1, 1)
            painter.drawRoundedRect(QRect(12, 9, 4, 14), 1, 1)
            painter.drawRoundedRect(QRect(19, 5, 4, 18), 1, 1)
        elif kind == "rules":
            painter.drawRoundedRect(QRect(6, 5, 16, 18), 2, 2)
            painter.drawLine(10, 9, 14, 9)
            painter.drawLine(10, 13, 17, 13)
            painter.drawLine(10, 17, 14, 17)
            painter.drawLine(18, 16, 18, 20)
            painter.drawLine(16, 18, 20, 18)
        painter.end()
        icon.addPixmap(pixmap, mode, state)
    return icon


def app_icon() -> QIcon:
    """Create the visible application icon used by the Windows taskbar."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#2F80ED"))
    painter.drawRoundedRect(QRect(6, 6, 52, 52), 12, 12)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawRoundedRect(QRect(18, 14, 28, 36), 5, 5)
    painter.setBrush(QColor("#2F80ED"))
    painter.drawRoundedRect(QRect(23, 23, 18, 4), 2, 2)
    painter.drawRoundedRect(QRect(23, 32, 18, 4), 2, 2)
    painter.drawRoundedRect(QRect(23, 41, 12, 4), 2, 2)
    painter.end()
    return QIcon(pixmap)


def _ensure_windows_icon_files() -> tuple[str, str]:
    icon_dir = Path(tempfile.gettempdir()) / "ocr_qt_icons"
    icon_dir.mkdir(parents=True, exist_ok=True)
    app_path = icon_dir / "ocr_app.ico"
    transparent_path = icon_dir / "ocr_transparent.ico"
    if not app_path.exists():
        image = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((24, 24, 232, 232), radius=48, fill=(47, 128, 237, 255))
        draw.rounded_rectangle((76, 56, 180, 200), radius=22, fill=(255, 255, 255, 255))
        draw.rounded_rectangle((96, 92, 160, 108), radius=8, fill=(47, 128, 237, 255))
        draw.rounded_rectangle((96, 128, 160, 144), radius=8, fill=(47, 128, 237, 255))
        draw.rounded_rectangle((96, 164, 140, 180), radius=8, fill=(47, 128, 237, 255))
        image.save(app_path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
    if not transparent_path.exists():
        Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(transparent_path, sizes=[(16, 16)])
    return str(app_path), str(transparent_path)


def apply_windows_taskbar_icon(window: QWidget) -> None:
    if sys.platform != "win32":
        return
    app_path, _transparent_path = _ensure_windows_icon_files()
    user32 = ctypes.windll.user32
    load_image = user32.LoadImageW
    load_image.restype = ctypes.c_void_p
    image_icon = 1
    lr_loadfromfile = 0x00000010
    small_icon = load_image(None, app_path, image_icon, 16, 16, lr_loadfromfile)
    big_icon = load_image(None, app_path, image_icon, 0, 0, lr_loadfromfile)
    if not small_icon or not big_icon:
        return
    hwnd = int(window.winId())
    wm_seticon = 0x0080
    icon_small = 0
    icon_big = 1
    icon_small2 = 2
    user32.SendMessageW(hwnd, wm_seticon, icon_small, small_icon)
    user32.SendMessageW(hwnd, wm_seticon, icon_small2, small_icon)
    user32.SendMessageW(hwnd, wm_seticon, icon_big, big_icon)
    window._windows_hicons = (small_icon, big_icon)


def section_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    return label


def muted_label(text: str, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    label.setObjectName("muted")
    label.setWordWrap(wrap)
    return label


def record_day(value: Any) -> str:
    """Return a stable calendar-day key for a stored timestamp."""
    match = re.match(r"(\d{4}-\d{2}-\d{2})", str(value or ""))
    return match.group(1) if match else "未标注日期"


def ordered_record_days(records: list[dict[str, Any]], timestamp_key: str) -> list[str]:
    """List record days newest first, putting legacy records without a date last."""
    days = {record_day(item.get(timestamp_key, "")) for item in records}
    dated_days = sorted((day for day in days if day != "未标注日期"), reverse=True)
    return dated_days + (["未标注日期"] if "未标注日期" in days else [])


def adjacent_record_day(day_keys: list[str], current_day: str, offset: int) -> str:
    """Return the nearest record day before or after a selected calendar day."""
    dated_days = sorted(day for day in day_keys if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day))
    if offset < 0:  # "较新一天": the nearest later date that has records.
        return next((day for day in dated_days if day > current_day), "")
    # "较早一天": the nearest earlier date that has records.
    return next((day for day in reversed(dated_days) if day < current_day), "")


def mark_calendar_record_days(calendar, previous_dates: list[QDate], day_keys: list[str]) -> list[QDate]:
    """Highlight days with records in a QDateEdit popup calendar."""
    empty_format = QTextCharFormat()
    for date in previous_dates:
        calendar.setDateTextFormat(date, empty_format)

    record_format = QTextCharFormat()
    record_format.setFontWeight(QFont.Weight.Bold)
    record_format.setForeground(QColor("#765000"))
    record_format.setBackground(QColor("#FFF1BF"))

    marked_dates: list[QDate] = []
    for day in day_keys:
        date = QDate.fromString(day, "yyyy-MM-dd")
        if date.isValid():
            calendar.setDateTextFormat(date, record_format)
            marked_dates.append(date)
    return marked_dates


class CollapsibleSection(QFrame):
    """A compact settings section whose full header toggles its contents."""

    def __init__(self, title: str, expanded: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("collapsibleSection")

        section_layout = QVBoxLayout(self)
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("collapsibleHeader")
        self.header.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.header.setMinimumHeight(34)
        self.header.mousePressEvent = self._toggle_from_event
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(14, 0, 14, 0)
        header_layout.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("collapsibleTitle")
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()

        self.arrow_label = QLabel()
        self.arrow_label.setObjectName("collapsibleArrow")
        self.arrow_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.arrow_label.setFixedWidth(18)
        self.arrow_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        header_layout.addWidget(self.arrow_label)
        section_layout.addWidget(self.header)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(14, 4, 14, 14)
        self.body_layout.setSpacing(8)
        section_layout.addWidget(self.body)
        self.set_expanded(expanded)

    def _toggle_from_event(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_expanded(not self.is_expanded())
        event.accept()

    def _update_state(self) -> None:
        expanded = self.is_expanded()
        self.body.setVisible(expanded)
        self.arrow_label.setText("▼" if expanded else "▶")

    def set_expanded(self, expanded: bool) -> None:
        self.body.setProperty("expanded", bool(expanded))
        self._update_state()

    def is_expanded(self) -> bool:
        return bool(self.body.property("expanded"))

    def add_widget(self, widget: QWidget) -> None:
        self.body_layout.addWidget(widget)

    def add_layout(self, child_layout) -> None:
        self.body_layout.addLayout(child_layout)


class StepButton(QPushButton):
    """Compact workflow step with an independently styled badge and labels."""

    def __init__(self, number: int, title: str, subtitle: str) -> None:
        super().__init__()
        self._x_scale = 1.0
        self._y_scale = 1.0
        self._ui_scale = 1.0
        self.setObjectName("step")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self.content_layout = QHBoxLayout(self)

        self.badge = QLabel(str(number))
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self.badge)

        labels = QVBoxLayout()
        labels.setContentsMargins(0, 0, 0, 0)
        labels.setSpacing(1)
        self.title_label = QLabel(title)
        self.subtitle_label = QLabel(subtitle)
        labels.addWidget(self.title_label)
        labels.addWidget(self.subtitle_label)
        self.content_layout.addLayout(labels, 1)

        for label in (self.badge, self.title_label, self.subtitle_label):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.toggled.connect(self._sync_style)
        self.apply_scale(1.0, 1.0, 1.0)

    def apply_scale(self, x_scale: float, y_scale: float, ui_scale: float) -> None:
        self._x_scale = x_scale
        self._y_scale = y_scale
        self._ui_scale = ui_scale
        badge_size = max(26, round(30 * ui_scale))
        self.setFixedHeight(max(50, round(56 * y_scale)))
        self.content_layout.setContentsMargins(
            round(10 * x_scale), round(4 * y_scale),
            round(10 * x_scale), round(4 * y_scale),
        )
        self.content_layout.setSpacing(max(8, round(10 * ui_scale)))
        self.badge.setFixedSize(badge_size, badge_size)
        self.title_label.setStyleSheet(
            "background:transparent;border:0;"
            f"font-size:{max(12, round(13 * ui_scale))}px;"
            "font-weight:600;color:#25282C;"
        )
        self.subtitle_label.setStyleSheet(
            "background:transparent;border:0;"
            f"font-size:{max(9, round(10 * ui_scale))}px;color:#777C84;"
        )
        self._sync_style(self.isChecked())

    def content_minimum_width(self) -> int:
        """Width required for the badge plus both visible step labels."""
        labels_width = max(
            self.title_label.fontMetrics().horizontalAdvance(self.title_label.text()),
            self.subtitle_label.fontMetrics().horizontalAdvance(self.subtitle_label.text()),
        )
        margins = self.content_layout.contentsMargins()
        return (
            margins.left() + self.badge.width() + self.content_layout.spacing()
            + labels_width + margins.right()
        )

    def _sync_style(self, checked: bool) -> None:
        background = "#FFF9E8" if checked else "transparent"
        hover = "#FFF5D8" if checked else "#FAFAFA"
        button_radius = max(6, round(7 * self._ui_scale))
        self.setStyleSheet(
            f"QPushButton#step {{background:{background};border:0;"
            f"border-radius:{button_radius}px;padding:0;}}"
            f"QPushButton#step:hover {{background:{hover};border:0;}}"
        )
        badge_background = YELLOW if checked else "#ECEDEF"
        badge_color = INK if checked else "#4F545B"
        badge_radius = self.badge.width() // 2
        badge_font_size = max(11, round(12 * self._ui_scale))
        self.badge.setStyleSheet(
            f"background:{badge_background};color:{badge_color};border:0;"
            f"border-radius:{badge_radius}px;font-size:{badge_font_size}px;font-weight:600;"
        )


class DropZone(QFrame):
    filesDropped = Signal(list)
    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(132)
        self._set_active(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(3)
        icon = QLabel("▧")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size:28px;color:#B8BDC5;")
        icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.label = QLabel("拖拽图片到此处\n或点击选择图片")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("color:#5F646C;border:0;")
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(icon)
        layout.addWidget(self.label)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            self._set_active(True)
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_active(False)
        event.accept()

    def dropEvent(self, event) -> None:  # noqa: N802
        self._set_active(False)
        extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
        paths: list[str] = []
        for url in event.mimeData().urls():
            source = Path(url.toLocalFile())
            if source.is_dir():
                paths.extend(str(path) for path in source.rglob("*") if path.is_file() and path.suffix.lower() in extensions)
            elif source.is_file() and source.suffix.lower() in extensions:
                paths.append(str(source))
        # Preserve drag order and remove duplicate paths without breaking
        # Chinese, spaces, or brace characters in Windows filenames.
        paths = list(dict.fromkeys(paths))
        if paths:
            self.filesDropped.emit(paths)
        event.acceptProposedAction()

    def _set_active(self, active: bool) -> None:
        background = "#FFF8DF" if active else "#FFFFFF"
        border = "#E0AD00" if active else "#CCD1D8"
        self.setStyleSheet(
            f"QFrame {{background:{background}; border:2px dashed {border}; border-radius:10px;}}"
            "QLabel {border:0; background:transparent;}"
        )


DEFAULT_CATEGORY_PALETTE = {
    "5": "#2563EB",
    "4": "#16A34A",
    "3": "#EA580C",
    "2": "#9333EA",
    "1": "#DB2777",
    "0": "#0891B2",
}
FALLBACK_CATEGORY_COLORS = (
    "#2563EB", "#16A34A", "#EA580C", "#9333EA", "#DB2777", "#0891B2", "#4F46E5",
)


def evaluate_curve_y(curve: list[tuple[float, float]], x: float) -> float:
    """Evaluate a sorted polyline curve y = f(x) with horizontal edge extension."""
    if not curve:
        return 0.0
    if len(curve) == 1 or x <= curve[0][0]:
        return float(curve[0][1])
    if x >= curve[-1][0]:
        return float(curve[-1][1])
    low, high = 0, len(curve) - 1
    while low + 1 < high:
        mid = (low + high) // 2
        if curve[mid][0] <= x:
            low = mid
        else:
            high = mid
    x0, y0 = curve[low]
    x1, y1 = curve[high]
    if abs(x1 - x0) <= 1e-9:
        return float(y0)
    ratio = (x - x0) / (x1 - x0)
    return float(y0 + (y1 - y0) * ratio)


def normalize_drawn_curve(
    raw_points: list[tuple[float, float]], x_span: float
) -> list[tuple[float, float]]:
    """Convert raw mouse-drag points into a clean, x-monotonic, lightly smoothed curve."""
    if len(raw_points) < 2:
        return []
    ordered = sorted(raw_points, key=lambda pt: pt[0])
    min_x, max_x = ordered[0][0], ordered[-1][0]
    min_span = max(1e-6, abs(x_span) * 0.015)
    if (max_x - min_x) < min_span:
        return []

    # Bucket points with nearly identical X so f(x) is strictly single-valued.
    bucket_eps = max(1e-6, abs(x_span) * 0.008)
    merged: list[tuple[float, float]] = []
    group_x: list[float] = [ordered[0][0]]
    group_y: list[float] = [ordered[0][1]]
    for px, py in ordered[1:]:
        if px - group_x[0] <= bucket_eps:
            group_x.append(px)
            group_y.append(py)
        else:
            merged.append((
                sum(group_x) / len(group_x),
                sum(group_y) / len(group_y),
            ))
            group_x = [px]
            group_y = [py]
    merged.append((sum(group_x) / len(group_x), sum(group_y) / len(group_y)))
    if len(merged) < 2:
        return []

    # Light 3-point moving average on interior points to reduce hand jitter.
    if len(merged) >= 3:
        smoothed = [merged[0]]
        for idx in range(1, len(merged) - 1):
            smoothed.append((
                merged[idx][0],
                (merged[idx - 1][1] + 2.0 * merged[idx][1] + merged[idx + 1][1]) / 4.0,
            ))
        smoothed.append(merged[-1])
        merged = smoothed

    # Cap total vertices to keep rendering and hit-testing snappy.
    max_vertices = 80
    if len(merged) > max_vertices:
        step = (len(merged) - 1) / (max_vertices - 1)
        merged = [merged[round(i * step)] for i in range(max_vertices)]

    return [(round(float(px), 1), round(float(py), 1)) for px, py in merged]


class PlotCanvas(FigureCanvasQTAgg):
    dividersChanged = Signal(list, list, list, list)
    statusRequested = Signal(str, str)

    def __init__(self) -> None:
        self.figure = Figure(figsize=(7, 7), dpi=100, facecolor="white")
        self.axes = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.rows: list[dict[str, Any]] = []
        self.thresholds: list[float] = []
        self.curves: list[list[tuple[float, float]]] = []
        self.curve_enabled = False
        self.category_colors: dict[str, str] = {}
        self.scatter_artist = None
        self.annotation_artists: list[tuple[dict[str, Any], Any]] = []
        self.divider_artists: list[Any] = []
        self._drawing_curve = False
        self._draft_points: list[tuple[float, float]] = []
        self._draft_widget_points: list[QPointF] = []
        self._pending_previous: tuple[list[float], list[list[tuple[float, float]]]] | None = None
        self._divider_change_timer = QTimer(self)
        self._divider_change_timer.setSingleShot(True)
        self._divider_change_timer.setInterval(0)
        self._divider_change_timer.timeout.connect(self._emit_divider_change)
        self.mpl_connect("button_press_event", self._plot_pressed)
        self.mpl_connect("motion_notify_event", self._plot_moved)
        self.mpl_connect("button_release_event", self._plot_released)
        self.mpl_connect("draw_event", self._plot_drawn)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.draw_rows([])

    def _color_for_row(self, row: dict[str, Any]) -> str:
        if row.get("marked", False):
            return "#D14343"
        category = str(row.get("category", ""))
        custom = self.category_colors.get(category)
        if custom:
            return custom
        if category in DEFAULT_CATEGORY_PALETTE:
            return DEFAULT_CATEGORY_PALETTE[category]
        try:
            idx = abs(int(category)) % len(FALLBACK_CATEGORY_COLORS)
            return FALLBACK_CATEGORY_COLORS[idx]
        except ValueError:
            return "#2B78C5"

    def draw_rows(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows
        self._cancel_draft_artist()
        ax = self.axes
        ax.clear()
        self.scatter_artist = None
        self.annotation_artists = []
        self.divider_artists = []
        ax.set_facecolor("white")
        if rows:
            xs = [row["x"] for row in rows]
            ys = [row["y"] for row in rows]
            colors = [self._color_for_row(row) for row in rows]
            sizes = [70 if row.get("marked", False) else 38 for row in rows]
            self.scatter_artist = ax.scatter(xs, ys, s=sizes, color=colors, zorder=4)
            for row in rows:
                annotation = ax.annotate(
                    row["label"], (row["x"], row["y"]), xytext=(0, 5),
                    textcoords="offset points", ha="center", fontsize=8,
                    color="#D14343" if row.get("marked", False) else "#17191C",
                    fontweight="bold" if row.get("marked", False) else "normal",
                )
                self.annotation_artists.append((row, annotation))
            ax.margins(0.08)
            spine_color = "#CBD0D6"
        else:
            ticks = [index / 10 for index in range(11)]
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_xticks(ticks)
            ax.set_yticks(ticks)
            ax.scatter([0, .5, 1, 0, 1, 0, .5, 1], [0, 0, 0, .5, .5, 1, 1, 1],
                       marker="s", s=28, color=YELLOW, zorder=5, clip_on=False)
            spine_color = YELLOW
        ax.grid(True, color="#EAECF0", linewidth=.8)
        ax.autoscale_view()
        ax.set_autoscale_on(False)
        self._add_divider_artists()
        ax.tick_params(colors="#6F747C", labelsize=9)
        for spine in ax.spines.values():
            spine.set_color(spine_color)
            spine.set_linewidth(1.1)
        self.figure.tight_layout(pad=2.2)
        self.draw_idle()

    def _add_divider_artists(self) -> None:
        self.divider_artists = []
        x_min, x_max = self.axes.get_xlim()
        for threshold in self.thresholds:
            self.divider_artists.append(
                self.axes.axhline(
                    threshold, color="#D49A00", linestyle="--", linewidth=1.3, alpha=.82, zorder=3
                )
            )
        for curve in self.curves:
            if len(curve) < 2:
                continue
            xs = [pt[0] for pt in curve]
            ys = [pt[1] for pt in curve]
            (main_line,) = self.axes.plot(
                xs, ys, color="#E06C00", linestyle="--", linewidth=1.5, alpha=.88, zorder=3,
                scalex=False, scaley=False,
            )
            self.divider_artists.append(main_line)
            if x_min < xs[0]:
                (left_ext,) = self.axes.plot(
                    [x_min, xs[0]], [ys[0], ys[0]],
                    color="#E06C00", linestyle=":", linewidth=1.1, alpha=.45, zorder=2,
                    scalex=False, scaley=False,
                )
                self.divider_artists.append(left_ext)
            if xs[-1] < x_max:
                (right_ext,) = self.axes.plot(
                    [xs[-1], x_max], [ys[-1], ys[-1]],
                    color="#E06C00", linestyle=":", linewidth=1.1, alpha=.45, zorder=2,
                    scalex=False, scaley=False,
                )
                self.divider_artists.append(right_ext)

    def _refresh_divider_artists(self) -> None:
        for artist in self.divider_artists:
            try:
                artist.remove()
            except ValueError:
                pass
        self._add_divider_artists()
        self.draw()
        self.repaint()

    def _show_added_threshold_immediately(self, threshold: float) -> None:
        artist = self.axes.axhline(
            threshold, color="#D49A00", linestyle="--", linewidth=1.3, alpha=.82, zorder=3
        )
        self.divider_artists.append(artist)
        self.axes.draw_artist(artist)
        self.blit(self.axes.bbox)
        self.repaint()
        self._divider_change_timer.start()

    def sync_row_styles(self, rows: list[dict[str, Any]],
                        category_colors: dict[str, str]) -> None:
        """Update classification colors without rebuilding the whole plot."""
        self.rows = rows
        self.category_colors = dict(category_colors)
        if self.scatter_artist is not None and self.annotation_artists:
            plotted_rows = [row for row, _annotation in self.annotation_artists]
            colors = [self._color_for_row(row) for row in plotted_rows]
            sizes = [70 if row.get("marked", False) else 38 for row in plotted_rows]
            self.scatter_artist.set_facecolors(colors)
            self.scatter_artist.set_sizes(sizes)
            for row, annotation in self.annotation_artists:
                marked = bool(row.get("marked", False))
                annotation.set_color("#D14343" if marked else "#17191C")
                annotation.set_fontweight("bold" if marked else "normal")
        self.draw_idle()

    def set_curve_mode(self, enabled: bool) -> None:
        self.curve_enabled = bool(enabled)
        if not self.curve_enabled:
            self._cancel_draft_artist()
            self.draw_idle()

    def _cancel_draft_artist(self) -> None:
        self._drawing_curve = False
        self._draft_points.clear()
        self._draft_widget_points.clear()

    def _event_widget_point(self, event) -> QPointF:
        gui_event = getattr(event, "guiEvent", None)
        if gui_event is not None and hasattr(gui_event, "position"):
            return QPointF(gui_event.position())
        return QPointF(self.mapFromGlobal(QCursor.pos()))

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        if not self._drawing_curve or len(self._draft_widget_points) < 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#E04B3F"), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        curve_path = QPainterPath(self._draft_widget_points[0])
        for pt in self._draft_widget_points[1:]:
            curve_path.lineTo(pt)
        painter.drawPath(curve_path)
        painter.end()

    def cancel_curve_drawing(self) -> bool:
        if not self._drawing_curve:
            return False
        self._cancel_draft_artist()
        self.update()
        return True

    def _remove_nearest_divider(self, xdata: float, ydata: float) -> bool:
        if not self.thresholds and not self.curves:
            return False
        span = max(1.0, abs(self.axes.get_ylim()[1] - self.axes.get_ylim()[0]))
        tolerance = span * 0.05
        best_kind = ""
        best_index = -1
        best_dist = tolerance + 1.0

        for idx, threshold in enumerate(self.thresholds):
            dist = abs(threshold - ydata)
            if dist <= tolerance and dist < best_dist:
                best_dist = dist
                best_kind = "line"
                best_index = idx

        for idx, curve in enumerate(self.curves):
            curve_y = evaluate_curve_y(curve, xdata)
            dist = abs(curve_y - ydata)
            if dist <= tolerance and dist < best_dist:
                best_dist = dist
                best_kind = "curve"
                best_index = idx

        if not best_kind:
            return False

        if self._pending_previous is None:
            self._pending_previous = (list(self.thresholds), copy.deepcopy(self.curves))
        if best_kind == "line":
            removed = self.thresholds.pop(best_index)
            self._refresh_divider_artists()
            self.statusRequested.emit("done", f"直线已删除 · Y={removed:g}")
        else:
            self.curves.pop(best_index)
            self._refresh_divider_artists()
            self.statusRequested.emit("done", "曲线已删除")
        if not self._divider_change_timer.isActive():
            self._divider_change_timer.start()
        return True

    def _plot_pressed(self, event) -> None:
        if event.inaxes != self.axes or event.xdata is None or event.ydata is None:
            return
        if event.button == 3:
            if self._drawing_curve:
                self.cancel_curve_drawing()
                return
            self._remove_nearest_divider(float(event.xdata), float(event.ydata))
            return
        if event.button != 1:
            return

        if self.curve_enabled:
            self._cancel_draft_artist()
            self._drawing_curve = True
            self._draft_points = [(float(event.xdata), float(event.ydata))]
            self._draft_widget_points = [self._event_widget_point(event)]
            self.update()
            return

        value = round(float(event.ydata), 1)
        if value in self.thresholds:
            return
        if self._pending_previous is None:
            self._pending_previous = (list(self.thresholds), copy.deepcopy(self.curves))
        self.thresholds.append(value)
        self.thresholds.sort()
        self._show_added_threshold_immediately(value)
        self.statusRequested.emit("done", f"直线添加成功 · Y={value:g}")

    def _plot_moved(self, event) -> None:
        if not self._drawing_curve or event.inaxes != self.axes:
            return
        if event.xdata is None or event.ydata is None:
            return
        widget_pt = self._event_widget_point(event)
        if self._draft_widget_points:
            last = self._draft_widget_points[-1]
            if abs(widget_pt.x() - last.x()) < 1.5 and abs(widget_pt.y() - last.y()) < 1.5:
                return
        self._draft_points.append((float(event.xdata), float(event.ydata)))
        self._draft_widget_points.append(widget_pt)
        self.update()

    def _plot_released(self, event) -> None:
        if not self._drawing_curve or event.button != 1:
            return
        if event.inaxes == self.axes and event.xdata is not None and event.ydata is not None:
            self._draft_points.append((float(event.xdata), float(event.ydata)))
        raw_points = list(self._draft_points)
        self._cancel_draft_artist()
        x_span = abs(self.axes.get_xlim()[1] - self.axes.get_xlim()[0])
        curve = normalize_drawn_curve(raw_points, x_span)
        if not curve:
            self.update()
            self.statusRequested.emit("warning", "请按住鼠标左键横向拖动绘制曲线")
            return
        if self._pending_previous is None:
            self._pending_previous = (list(self.thresholds), copy.deepcopy(self.curves))
        self.curves.append(curve)
        self._refresh_divider_artists()
        self.statusRequested.emit("done", f"曲线添加成功 · 当前共 {len(self.curves)} 条曲线")
        if not self._divider_change_timer.isActive():
            self._divider_change_timer.start()

    def _plot_drawn(self, _event) -> None:
        if (
            self._pending_previous is not None
            and not self._divider_change_timer.isActive()
        ):
            self._divider_change_timer.start()

    def _emit_divider_change(self) -> None:
        previous = self._pending_previous
        self._pending_previous = None
        if previous is None:
            return
        prev_thresholds, prev_curves = previous
        if prev_thresholds != self.thresholds or prev_curves != self.curves:
            self.dividersChanged.emit(
                list(self.thresholds),
                copy.deepcopy(self.curves),
                prev_thresholds,
                prev_curves,
            )

class CropCanvas(QWidget):
    """Crop viewer with zoom, pan, and draggable corner handles."""

    def __init__(self, pixmap: QPixmap) -> None:
        super().__init__()
        self.pixmap = pixmap
        self.image_rect = QRect()
        self.selection = QRect()
        self.origin: QPoint | None = None
        self.zoom = 1.0
        self.pan = QPoint(0, 0)
        self.pan_origin: QPoint | None = None
        self.pan_start = QPoint(0, 0)
        self.resize_handle = ""
        self.handle_size = 9
        self.setMinimumSize(760, 520)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def _target_rect(self) -> QRect:
        size = self.pixmap.size()
        size.scale(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        size.setWidth(max(1, round(size.width() * self.zoom)))
        size.setHeight(max(1, round(size.height() * self.zoom)))
        return QRect((self.width() - size.width()) // 2 + self.pan.x(),
                     (self.height() - size.height()) // 2 + self.pan.y(),
                     size.width(), size.height())

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#202226"))
        self.image_rect = self._target_rect()
        painter.drawPixmap(self.image_rect, self.pixmap)
        if not self.selection.isNull():
            painter.setPen(QPen(QColor(YELLOW), 2))
            painter.drawRect(self.selection)
            painter.setBrush(QColor(YELLOW))
            for point in self._handle_points().values():
                painter.drawRect(QRect(point.x() - self.handle_size // 2,
                                       point.y() - self.handle_size // 2,
                                       self.handle_size, self.handle_size))

    def _handle_points(self) -> dict[str, QPoint]:
        return {
            "tl": self.selection.topLeft(), "tr": self.selection.topRight(),
            "bl": self.selection.bottomLeft(), "br": self.selection.bottomRight(),
        }

    def _hit_handle(self, point: QPoint) -> str:
        if self.selection.isNull():
            return ""
        tolerance = self.handle_size + 3
        for name, handle in self._handle_points().items():
            if abs(point.x() - handle.x()) <= tolerance and abs(point.y() - handle.y()) <= tolerance:
                return name
        return ""

    def mousePressEvent(self, event) -> None:  # noqa: N802
        point = event.position().toPoint()
        if event.button() in {Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton}:
            self.pan_origin = point
            self.pan_start = QPoint(self.pan)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if event.button() == Qt.MouseButton.LeftButton and self.image_rect.contains(point):
            self.resize_handle = self._hit_handle(point)
            if self.resize_handle:
                return
            self.origin = point
            self.selection = QRect(self.origin, self.origin)
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        point = event.position().toPoint()
        if self.pan_origin is not None:
            self.pan = self.pan_start + point - self.pan_origin
            self.update()
            return
        point.setX(max(self.image_rect.left(), min(point.x(), self.image_rect.right())))
        point.setY(max(self.image_rect.top(), min(point.y(), self.image_rect.bottom())))
        if self.resize_handle:
            opposite = {
                "tl": self.selection.bottomRight(), "tr": self.selection.bottomLeft(),
                "bl": self.selection.topRight(), "br": self.selection.topLeft(),
            }[self.resize_handle]
            self.selection = QRect(opposite, point).normalized().intersected(self.image_rect)
        elif self.origin is not None:
            self.selection = QRect(self.origin, point).normalized().intersected(self.image_rect)
        self.update()

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802
        self.origin = None
        self.resize_handle = ""
        self.pan_origin = None
        self.setCursor(Qt.CursorShape.CrossCursor)

    def wheelEvent(self, event) -> None:  # noqa: N802
        old_zoom = self.zoom
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.zoom = max(.25, min(6.0, self.zoom * factor))
        if abs(self.zoom - old_zoom) > .001:
            self.selection = QRect()
            self.update()
        event.accept()

    def reset_view(self) -> None:
        self.zoom = 1.0
        self.pan = QPoint(0, 0)
        self.selection = QRect()
        self.update()

    def cropped(self) -> QPixmap:
        if self.selection.width() < 2 or self.selection.height() < 2:
            return QPixmap()
        sx = self.pixmap.width() / self.image_rect.width()
        sy = self.pixmap.height() / self.image_rect.height()
        source = QRect(
            round((self.selection.left() - self.image_rect.left()) * sx),
            round((self.selection.top() - self.image_rect.top()) * sy),
            round(self.selection.width() * sx),
            round(self.selection.height() * sy),
        ).intersected(self.pixmap.rect())
        return self.pixmap.copy(source)


class CropDialog(QDialog):
    def __init__(self, pixmap: QPixmap, default_name: str, parent: QWidget | None = None,
                 direct: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle("裁剪图片")
        self.resize(980, 720)
        self.output_path = ""
        self.result_pixmap = QPixmap()
        self.default_name = default_name
        self.direct = direct
        layout = QVBoxLayout(self)
        hint_row = QHBoxLayout()
        hint_row.addWidget(muted_label("左键框选/拖动黄色角点 · 滚轮缩放 · 中键或右键平移"))
        reset = QPushButton("重置视图")
        reset.clicked.connect(lambda: self.canvas.reset_view())
        hint_row.addStretch()
        hint_row.addWidget(reset)
        layout.addLayout(hint_row)
        self.canvas = CropCanvas(pixmap)
        layout.addWidget(self.canvas, 1)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("使用选区" if direct else "保存裁剪结果")
        save.setObjectName("primary")
        save.clicked.connect(self.save_crop)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def save_crop(self) -> None:
        cropped = self.canvas.cropped()
        if cropped.isNull():
            QMessageBox.warning(self, "提示", "请先框选裁剪区域")
            return
        self.result_pixmap = cropped
        if self.direct:
            self.accept()
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存裁剪图片", self.default_name, "PNG (*.png);;JPEG (*.jpg)"
        )
        if path and cropped.save(path):
            self.output_path = path
            self.accept()


class _HighlightPixmapLabel(QLabel):
    """Label that draws the highlight box directly in paintEvent without re-scaling the image."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.highlight_rect = QRect()
        self.source_size = QSize()

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        pixmap = self.pixmap()
        if (
            pixmap.isNull()
            or not self.source_size.isValid()
            or self.source_size.width() <= 0
            or self.source_size.height() <= 0
            or not self.highlight_rect.isValid()
            or self.highlight_rect.isNull()
        ):
            return
        sx = pixmap.width() / self.source_size.width()
        sy = pixmap.height() / self.source_size.height()
        highlight = QRect(
            round(self.highlight_rect.x() * sx),
            round(self.highlight_rect.y() * sy),
            max(2, round(self.highlight_rect.width() * sx)),
            max(2, round(self.highlight_rect.height() * sy)),
        ).intersected(pixmap.rect())
        if highlight.isValid():
            painter = QPainter(self)
            painter.fillRect(highlight, QColor(255, 196, 0, 70))
            painter.setPen(QPen(QColor("#E53935"), 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(highlight.adjusted(1, 1, -1, -1))
            painter.end()


class PixmapScrollViewer(QScrollArea):
    """Small reusable fit/zoom image preview used by all merge workflows."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.source = QPixmap()
        self._scaled_base = QPixmap()
        self._scaled_size = QSize()
        self.highlight_rect = QRect()
        self.zoom = 1.0
        self.fit = True
        self._dragging = False
        self._drag_global_position = QPoint()
        self.label = _HighlightPixmapLabel("暂无预览")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("background:#F3F4F6;color:#8A9099;")
        self.label.setCursor(Qt.CursorShape.OpenHandCursor)
        self.label.installEventFilter(self)
        self.setWidget(self.label)
        self.setWidgetResizable(False)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("QScrollArea{background:#F3F4F6;border:1px solid #E3E6EA;border-radius:8px;}")
        self.setToolTip("滚轮缩放；放大后按住鼠标左键拖动画面")

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.label:
            if (
                event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
            ):
                self._dragging = True
                self._drag_global_position = event.globalPosition().toPoint()
                self.label.setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
                return True
            if event.type() == QEvent.Type.MouseMove and self._dragging:
                current = event.globalPosition().toPoint()
                delta = current - self._drag_global_position
                self._drag_global_position = current
                self.horizontalScrollBar().setValue(
                    self.horizontalScrollBar().value() - delta.x()
                )
                self.verticalScrollBar().setValue(
                    self.verticalScrollBar().value() - delta.y()
                )
                event.accept()
                return True
            if (
                event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.LeftButton
            ):
                self._dragging = False
                self.label.setCursor(Qt.CursorShape.OpenHandCursor)
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def set_pixmap(self, pixmap: QPixmap) -> None:
        self.source = QPixmap(pixmap)
        self._scaled_base = QPixmap()
        self._scaled_size = QSize()
        self.highlight_rect = QRect()
        self.label.highlight_rect = QRect()
        self.label.source_size = self.source.size()
        self.fit = True
        self.zoom = 1.0
        self._render()

    def load_base64_image(self, encoded: str) -> tuple[bool, str]:
        pixmap = GalleryImageView.pixmap_from_base64(encoded)
        if pixmap.isNull():
            self.set_pixmap(QPixmap())
            return False, "缓存的 Base64 图片数据无效或已损坏"
        self.set_pixmap(pixmap)
        return True, ""

    def set_highlight(self, rect: QRect | None) -> None:
        new_rect = QRect(rect) if rect is not None else QRect()
        if self.highlight_rect != new_rect:
            self.highlight_rect = new_rect
            self.label.highlight_rect = new_rect
            self.label.update()
        if self.highlight_rect.isValid() and not self.fit and not self.source.isNull():
            scale = self.zoom
            center_x = round(self.highlight_rect.center().x() * scale)
            center_y = round(self.highlight_rect.center().y() * scale)
            QTimer.singleShot(
                0,
                lambda: self.ensureVisible(center_x, center_y, 80, 80),
            )

    def show_actual(self) -> None:
        self.fit = False
        self.zoom = 1.0
        self._render()

    def show_fit(self) -> None:
        self.fit = True
        self._render()

    def zoom_by(self, factor: float) -> None:
        if self.source.isNull():
            return
        if self.fit:
            available = QSize(max(1, self.viewport().width() - 18), max(1, self.viewport().height() - 18))
            self.zoom = min(available.width() / self.source.width(), available.height() / self.source.height())
        self.fit = False
        self.zoom = max(.05, min(8.0, self.zoom * factor))
        self._render()

    def _render(self) -> None:
        if self.source.isNull():
            self._scaled_base = QPixmap()
            self._scaled_size = QSize()
            self.label.source_size = QSize()
            self.label.highlight_rect = QRect()
            self.label.setPixmap(QPixmap())
            self.label.setText("暂无预览")
            self.label.resize(max(320, self.viewport().width()), max(220, self.viewport().height()))
            return
        if self.fit:
            available = QSize(max(1, self.viewport().width() - 18), max(1, self.viewport().height() - 18))
            scale = min(available.width() / self.source.width(), available.height() / self.source.height(), 1.0)
        else:
            scale = self.zoom
        size = QSize(max(1, round(self.source.width() * scale)), max(1, round(self.source.height() * scale)))
        if self._scaled_base.isNull() or self._scaled_size != size:
            self._scaled_base = self.source.scaled(
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._scaled_size = QSize(size)
        self.label.source_size = self.source.size()
        self.label.highlight_rect = self.highlight_rect
        self.label.setText("")
        self.label.resize(self._scaled_base.size())
        self.label.setPixmap(self._scaled_base)
        self.label.update()
        if self.highlight_rect.isValid() and not self.fit:
            center_x = round(self.highlight_rect.center().x() * scale)
            center_y = round(self.highlight_rect.center().y() * scale)
            QTimer.singleShot(
                0,
                lambda: self.ensureVisible(center_x, center_y, 80, 80),
            )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.fit:
            self._render()

    def wheelEvent(self, event) -> None:
        self.zoom_by(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
        event.accept()


def merge_pixmaps(images: list[QPixmap], reverse: bool = True, vertical: bool = False) -> QPixmap:
    images = [image for image in images if not image.isNull()]
    if not images:
        return QPixmap()
    ordered = list(reversed(images)) if reverse else list(images)
    if vertical:
        width = max(image.width() for image in ordered)
        height = sum(image.height() for image in ordered)
    else:
        width = sum(image.width() for image in ordered)
        height = max(image.height() for image in ordered)
    output = QPixmap(width, height)
    output.fill(QColor("white"))
    painter = QPainter(output)
    x = y = 0
    for image in ordered:
        if vertical:
            x = (width - image.width()) // 2
            painter.drawPixmap(x, y, image)
            y += image.height()
        else:
            y = (height - image.height()) // 2
            painter.drawPixmap(x, y, image)
            x += image.width()
    painter.end()
    return output


def stable_merged_path(repository: Repository, source_type: str, pixmap: QPixmap) -> str:
    configured = str(repository.get("merge_save_path", "") or "")
    directory = Path(configured) if configured else APP_DIR / "merged_images"
    directory.mkdir(parents=True, exist_ok=True)
    labels = {"file": "图片拼接", "screenshot": "截图拼接", "crop": "裁剪拼接"}
    suffix = ".png" if source_type == "screenshot" else ".jpg"
    stem = f"{labels.get(source_type, '图片拼接')}_{datetime.now():%Y%m%d_%H%M%S}"
    path = directory / f"{stem}{suffix}"
    counter = 1
    while path.exists():
        path = directory / f"{stem}_{counter}{suffix}"
        counter += 1
    image_format = "PNG" if suffix == ".png" else "JPG"
    if not pixmap.save(str(path), image_format, 95):
        raise OSError(f"无法保存拼接图片：{path}")
    return str(path)


def add_merge_history(repository: Repository, source_type: str, output_path: str,
                      source_paths: list[str] | None = None) -> None:
    if not output_path or not Path(output_path).exists():
        return
    history = list(repository.get("merge_history", []) or [])
    labels = {"file": "文件拼接", "screenshot": "截图拼接", "crop": "裁剪拼接"}
    entry = {
        "type": source_type,
        "source_paths": list(source_paths or []),
        "output_path": output_path,
        "label": labels.get(source_type, source_type),
        "desc": Path(output_path).name,
        "time": datetime.now().strftime("%H:%M:%S"),
        "recognized": False,
        "recognized_type": "",
        "recognized_at": "",
    }
    history = [entry] + [item for item in history if item.get("output_path") != output_path]
    repository.set("merge_history", history[:20])
    repository.save_image_from_file(repository.merge_image_key(output_path), output_path)


def mark_merge_recognized(repository: Repository, output_path: str, mode: str) -> None:
    if not output_path:
        return
    target = os.path.normcase(os.path.abspath(output_path))
    history = list(repository.get("merge_history", []) or [])
    changed = False
    for item in history:
        path = str(item.get("output_path", ""))
        if path and os.path.normcase(os.path.abspath(path)) == target:
            item["recognized"] = True
            item["recognized_type"] = mode
            item["recognized_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            changed = True
    if changed:
        repository.set("merge_history", history)


class MergePreviewDialog(QDialog):
    """Shared native preview for file, screenshot, and crop merge outputs."""

    def __init__(self, repository: Repository, images: list[QPixmap], source_type: str,
                 source_paths: list[str] | None = None, initial_mode: str = "accurate",
                 allow_vertical: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.images = [QPixmap(image) for image in images if not image.isNull()]
        self.source_type = source_type
        self.preview_key = {"file": "merge", "crop": "crop", "screenshot": "screenshot"}.get(
            source_type, source_type
        )
        self.source_paths = list(source_paths or [])
        self.reverse = True
        self.output_path = ""
        defaults = self.repository.get("preview_ocr_defaults", {}) or {}
        remembered_mode = str(defaults.get(self.preview_key, initial_mode))
        self.selected_mode = remembered_mode
        self.setWindowTitle({"file": "拼接预览", "screenshot": "截图拼接预览", "crop": "裁剪拼接预览"}.get(source_type, "拼接预览"))
        self.resize(1100, 780)
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(section_label(self.windowTitle()))
        header.addStretch()
        header.addWidget(QLabel("识别模式"))
        self.mode = QComboBox()
        for key, name in MODE_NAMES.items():
            self.mode.addItem(name, key)
            item = self.mode.model().item(self.mode.count() - 1)
            if item is not None and not key_available(key):
                item.setEnabled(False)
                item.setToolTip("此模式的百度 OCR 密钥尚未配置")
        mode_index = self.mode.findData(remembered_mode)
        if mode_index < 0 or not key_available(remembered_mode):
            mode_index = self.mode.findData(initial_mode)
        if mode_index < 0 or not key_available(str(self.mode.itemData(mode_index))):
            mode_index = next(
                (index for index in range(self.mode.count()) if key_available(str(self.mode.itemData(index)))),
                0,
            )
        self.mode.setCurrentIndex(mode_index)
        self.mode.currentIndexChanged.connect(self.refresh_preview)
        header.addWidget(self.mode)
        self.direction = QComboBox()
        self.direction.addItem("横向拼接", False)
        if allow_vertical:
            self.direction.addItem("纵向拼接", True)
        self.direction.currentIndexChanged.connect(self.refresh_preview)
        header.addWidget(self.direction)
        self.order_button = QPushButton("切换为正向拼接")
        self.order_button.clicked.connect(self.toggle_order)
        header.addWidget(self.order_button)
        layout.addLayout(header)
        self.info = muted_label("")
        layout.addWidget(self.info)
        self.warning = QLabel("")
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet("background:#FFF6DE;color:#9A6500;padding:8px;border-radius:7px;")
        layout.addWidget(self.warning)
        self.viewer = PixmapScrollViewer()
        layout.addWidget(self.viewer, 1)
        zoom = QHBoxLayout()
        zoom.addWidget(muted_label("滚轮缩放；默认后选择的内容在左侧／上方"))
        zoom.addStretch()
        for text_value, handler in [
            ("－", lambda: self.viewer.zoom_by(1 / 1.2)), ("＋", lambda: self.viewer.zoom_by(1.2)),
            ("100%", self.viewer.show_actual), ("适应窗口", self.viewer.show_fit),
        ]:
            button = QPushButton(text_value)
            button.clicked.connect(handler)
            zoom.addWidget(button)
        layout.addLayout(zoom)
        footer = QHBoxLayout()
        footer.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("另存图片")
        save.clicked.connect(self.save_copy)
        self.use_button = QPushButton("导入识别")
        self.use_button.setObjectName("primary")
        self.use_button.clicked.connect(self.use_result)
        footer.addWidget(cancel)
        footer.addWidget(save)
        footer.addWidget(self.use_button)
        layout.addLayout(footer)
        self.merged = QPixmap()
        self.refresh_preview()

    def toggle_order(self) -> None:
        self.reverse = not self.reverse
        self.order_button.setText("切换为反向拼接" if not self.reverse else "切换为正向拼接")
        self.refresh_preview()

    def refresh_preview(self, *_args) -> None:
        vertical = bool(self.direction.currentData()) if self.direction.count() else False
        self.merged = merge_pixmaps(self.images, self.reverse, vertical)
        self.viewer.set_pixmap(self.merged)
        order_text = "反向：后选择内容在前" if self.reverse else "正向：先选择内容在前"
        self.info.setText(
            f"{len(self.images)} 张／区域 · {self.merged.width()} × {self.merged.height()} px · {order_text}"
        )
        self.selected_mode = str(self.mode.currentData() or "accurate")
        if self.merged.isNull():
            self.warning.setText("没有可拼接的图片")
            return
        limits = self.repository.limits()
        mode = self.selected_mode
        width, height = self.merged.width(), self.merged.height()
        allowed, reason = self.repository.mode_allowed_for_size(width, height, mode)
        available = []
        for candidate in ("accurate", "general", "basic"):
            candidate_ok, _ = self.repository.mode_allowed_for_size(width, height, candidate)
            if key_available(candidate) and candidate_ok:
                available.append(candidate)
        recommended = available[0] if available else ""
        self.warning.setText(
            f"尺寸符合{MODE_NAMES.get(mode, mode)}规则；推荐：{MODE_NAMES.get(recommended, recommended)}"
            if allowed and key_available(mode) else
            f"⚠ {reason if key_available(mode) else '当前模式密钥未配置'}；"
            f"可用：{'、'.join(MODE_NAMES[item] for item in available) if available else '无，请调整方向或区域'}"
        )
        self.warning.setStyleSheet(
            "background:#ECFDF5;color:#137A4A;padding:8px;border-radius:7px;" if allowed and key_available(mode) else
            "background:#FFF3E0;color:#B45309;padding:8px;border-radius:7px;"
        )
        self.use_button.setEnabled(bool(allowed and key_available(mode)))

    def save_copy(self) -> None:
        if self.merged.isNull():
            return
        default = f"{self.windowTitle()}_{datetime.now():%Y%m%d_%H%M%S}.png"
        path, _ = QFileDialog.getSaveFileName(self, "保存拼接图片", default, "PNG (*.png);;JPEG (*.jpg)")
        if path:
            if not self.merged.save(path):
                QMessageBox.warning(self, "保存失败", "无法写入所选文件")
            else:
                show_bottom_right_toast(self, "保存成功", f"已保存至 {Path(path).name}")

    def use_result(self) -> None:
        if self.merged.isNull():
            QMessageBox.warning(self, "提示", "没有可导入的拼接结果")
            return
        self.selected_mode = str(self.mode.currentData() or "accurate")
        allowed, reason = self.repository.mode_allowed_for_size(
            self.merged.width(), self.merged.height(), self.selected_mode
        )
        if not key_available(self.selected_mode) or not allowed:
            QMessageBox.warning(self, "识别模式不可用", reason)
            return
        try:
            self.output_path = stable_merged_path(self.repository, self.source_type, self.merged)
            add_merge_history(self.repository, self.source_type, self.output_path, self.source_paths)
            defaults = dict(self.repository.get("preview_ocr_defaults", {}) or {})
            defaults[self.preview_key] = self.selected_mode
            self.repository.set("preview_ocr_defaults", defaults)
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "导入失败", str(exc))


class MultiCropCanvas(QWidget):
    """One-image-at-a-time editor retaining multiple source-space regions per image."""

    regionsChanged = Signal()

    def __init__(self, images: list[QPixmap]) -> None:
        super().__init__()
        self.images = images
        self.regions: list[list[QRect]] = [[] for _ in images]
        self.current_index = 0
        self.image_rect = QRect()
        self.zoom = 1.0
        self.pan = QPoint()
        self.origin: QPoint | None = None
        self.drag_rect = QRect()
        self.pan_origin: QPoint | None = None
        self.pan_start = QPoint()
        self.setMinimumSize(720, 500)
        self.setCursor(Qt.CursorShape.CrossCursor)

    @property
    def pixmap(self) -> QPixmap:
        return self.images[self.current_index] if self.images else QPixmap()

    def set_current_index(self, index: int) -> None:
        if not 0 <= index < len(self.images):
            return
        self.current_index = index
        self.reset_view()

    def _target_rect(self) -> QRect:
        if self.pixmap.isNull():
            return QRect()
        size = self.pixmap.size()
        size.scale(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        size = QSize(max(1, round(size.width() * self.zoom)), max(1, round(size.height() * self.zoom)))
        return QRect((self.width() - size.width()) // 2 + self.pan.x(),
                     (self.height() - size.height()) // 2 + self.pan.y(), size.width(), size.height())

    def _to_display(self, source: QRect) -> QRect:
        if self.image_rect.isNull() or self.pixmap.isNull():
            return QRect()
        sx = self.image_rect.width() / self.pixmap.width()
        sy = self.image_rect.height() / self.pixmap.height()
        return QRect(
            round(self.image_rect.left() + source.left() * sx),
            round(self.image_rect.top() + source.top() * sy),
            max(1, round(source.width() * sx)), max(1, round(source.height() * sy)),
        )

    def _to_source(self, display: QRect) -> QRect:
        sx = self.pixmap.width() / self.image_rect.width()
        sy = self.pixmap.height() / self.image_rect.height()
        return QRect(
            round((display.left() - self.image_rect.left()) * sx),
            round((display.top() - self.image_rect.top()) * sy),
            max(1, round(display.width() * sx)), max(1, round(display.height() * sy)),
        ).intersected(self.pixmap.rect())

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#202226"))
        if self.pixmap.isNull():
            return
        self.image_rect = self._target_rect()
        painter.drawPixmap(self.image_rect, self.pixmap)
        global_number = sum(len(items) for items in self.regions[:self.current_index])
        for offset, source_rect in enumerate(self.regions[self.current_index], start=1):
            rect = self._to_display(source_rect)
            painter.setPen(QPen(QColor("#F44336"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)
            badge = QRect(rect.left(), rect.top(), 30, 26)
            painter.fillRect(badge, QColor("#F44336"))
            painter.setPen(QColor("white"))
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(global_number + offset))
        if not self.drag_rect.isNull():
            painter.setPen(QPen(QColor(YELLOW), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(self.drag_rect)

    def mousePressEvent(self, event) -> None:
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.RightButton:
            for index, source_rect in enumerate(self.regions[self.current_index]):
                if self._to_display(source_rect).contains(point):
                    self.regions[self.current_index].pop(index)
                    self.regionsChanged.emit()
                    self.update()
                    return
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.pan_origin = point
            self.pan_start = QPoint(self.pan)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif event.button() == Qt.MouseButton.LeftButton and self.image_rect.contains(point):
            self.origin = point
            self.drag_rect = QRect(point, point)

    def mouseMoveEvent(self, event) -> None:
        point = event.position().toPoint()
        if self.pan_origin is not None:
            self.pan = self.pan_start + point - self.pan_origin
            self.update()
            return
        if self.origin is not None:
            point.setX(max(self.image_rect.left(), min(point.x(), self.image_rect.right())))
            point.setY(max(self.image_rect.top(), min(point.y(), self.image_rect.bottom())))
            self.drag_rect = QRect(self.origin, point).normalized().intersected(self.image_rect)
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.origin is not None:
            if self.drag_rect.width() >= 10 and self.drag_rect.height() >= 10:
                self.regions[self.current_index].append(self._to_source(self.drag_rect))
                self.regionsChanged.emit()
            self.origin = None
            self.drag_rect = QRect()
            self.update()
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.pan_origin = None
            self.setCursor(Qt.CursorShape.CrossCursor)

    def wheelEvent(self, event) -> None:
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.zoom = max(.1, min(10.0, self.zoom * factor))
        self.update()
        event.accept()

    def zoom_by(self, factor: float) -> None:
        self.zoom = max(.1, min(10.0, self.zoom * factor))
        self.update()

    def reset_view(self) -> None:
        self.zoom = 1.0
        self.pan = QPoint()
        self.drag_rect = QRect()
        self.update()

    def clear_current(self) -> None:
        if self.images:
            self.regions[self.current_index].clear()
            self.regionsChanged.emit()
            self.update()

    def cropped_images(self) -> list[QPixmap]:
        output = []
        for image, regions in zip(self.images, self.regions):
            for rect in regions:
                cropped = image.copy(rect.intersected(image.rect()))
                if not cropped.isNull():
                    output.append(cropped)
        return output


class MultiCropDialog(QDialog):
    def __init__(self, paths: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.paths = paths
        self.images: list[QPixmap] = []
        self.names: list[str] = []
        for path in paths:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()
            if not image.isNull():
                self.images.append(QPixmap.fromImage(image))
                self.names.append(Path(path).name)
        self.result_images: list[QPixmap] = []
        self.setWindowTitle("裁剪并拼接 - 多图多区域")
        self.resize(1180, 820)
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(section_label("裁剪并拼接"))
        header.addWidget(muted_label("左键框选多个区域 · 右键删除区域 · 中键平移 · 滚轮缩放"))
        header.addStretch()
        self.image_info = QLabel("")
        header.addWidget(self.image_info)
        layout.addLayout(header)
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(230)
        self.list.setIconSize(QSize(80, 60))
        self.list.currentRowChanged.connect(self.change_image)
        body.addWidget(self.list)
        self.canvas = MultiCropCanvas(self.images)
        self.canvas.regionsChanged.connect(self.refresh_list)
        body.addWidget(self.canvas, 1)
        layout.addLayout(body, 1)
        tools = QHBoxLayout()
        previous = QPushButton("◀ 上一张")
        previous.clicked.connect(lambda: self.change_image(self.canvas.current_index - 1))
        next_image = QPushButton("下一张 ▶")
        next_image.clicked.connect(lambda: self.change_image(self.canvas.current_index + 1))
        zoom_out = QPushButton("缩小")
        zoom_out.clicked.connect(lambda: self.canvas.zoom_by(1 / 1.2))
        zoom_in = QPushButton("放大")
        zoom_in.clicked.connect(lambda: self.canvas.zoom_by(1.2))
        reset = QPushButton("适应屏幕")
        reset.clicked.connect(self.canvas.reset_view)
        clear = QPushButton("清空本图区域")
        clear.clicked.connect(self.canvas.clear_current)
        for button in (previous, next_image, zoom_out, zoom_in, reset, clear):
            tools.addWidget(button)
        tools.addStretch()
        self.total = muted_label("")
        tools.addWidget(self.total)
        layout.addLayout(tools)
        footer = QHBoxLayout()
        footer.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        confirm = QPushButton("确认裁剪并进入拼接预览")
        confirm.setObjectName("primary")
        confirm.clicked.connect(self.confirm_crop)
        footer.addWidget(cancel)
        footer.addWidget(confirm)
        layout.addLayout(footer)
        QShortcut(QKeySequence("Left"), self, activated=lambda: self.change_image(self.canvas.current_index - 1))
        QShortcut(QKeySequence("Right"), self, activated=lambda: self.change_image(self.canvas.current_index + 1))
        QShortcut(QKeySequence("+"), self, activated=lambda: self.canvas.zoom_by(1.2))
        QShortcut(QKeySequence("-"), self, activated=lambda: self.canvas.zoom_by(1 / 1.2))
        QShortcut(QKeySequence("Ctrl+0"), self, activated=self.canvas.reset_view)
        self.refresh_list()
        if self.images:
            self.list.setCurrentRow(0)

    def refresh_list(self) -> None:
        current = self.list.currentRow()
        self.list.blockSignals(True)
        self.list.clear()
        for index, (name, image) in enumerate(zip(self.names, self.images)):
            preview = image.scaled(80, 60, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            count = len(self.canvas.regions[index]) if hasattr(self, "canvas") else 0
            item = QListWidgetItem(QIcon(preview), f"{index + 1}. {name}\n已选 {count} 个区域")
            item.setSizeHint(QSize(210, 78))
            self.list.addItem(item)
        self.list.setCurrentRow(max(0, min(current, self.list.count() - 1)))
        self.list.blockSignals(False)
        count = sum(len(regions) for regions in self.canvas.regions) if hasattr(self, "canvas") else 0
        self.total.setText(f"共 {count} 个裁剪区域")
        self._update_info()

    def change_image(self, index: int) -> None:
        if not 0 <= index < len(self.images):
            return
        self.list.blockSignals(True)
        self.list.setCurrentRow(index)
        self.list.blockSignals(False)
        self.canvas.set_current_index(index)
        self._update_info()

    def _update_info(self) -> None:
        if not self.images:
            self.image_info.setText("没有可读取的图片")
            return
        index = self.canvas.current_index
        image = self.images[index]
        self.image_info.setText(
            f"图片 {index + 1}/{len(self.images)} · {self.names[index]} · {image.width()}×{image.height()} px"
        )

    def confirm_crop(self) -> None:
        self.result_images = self.canvas.cropped_images()
        if not self.result_images:
            QMessageBox.warning(self, "提示", "请至少框选一个裁剪区域")
            return
        self.accept()


def grab_virtual_desktop() -> QPixmap:
    """Capture every Qt screen into one logical-pixel virtual desktop image."""
    screens = QApplication.screens()
    if not screens:
        return QPixmap()
    virtual = screens[0].geometry()
    for screen in screens[1:]:
        virtual = virtual.united(screen.geometry())
    result = QPixmap(virtual.size())
    result.fill(QColor("black"))
    painter = QPainter(result)
    for screen in screens:
        shot = screen.grabWindow(0)
        geometry = screen.geometry()
        target = QRect(geometry.x() - virtual.x(), geometry.y() - virtual.y(),
                       geometry.width(), geometry.height())
        painter.drawPixmap(target, shot)
    painter.end()
    return result


def virtual_desktop_geometry() -> QRect:
    screens = QApplication.screens()
    if not screens:
        return QRect()
    geometry = screens[0].geometry()
    for screen in screens[1:]:
        geometry = geometry.united(screen.geometry())
    return geometry


class ContinuousScreenshotOverlay(QDialog):
    """Native repeated region capture overlay spanning the virtual desktop."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
        )
        self.setModal(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.desktop = grab_virtual_desktop()
        self.captures: list[QPixmap] = []
        self.capture_rects: list[QRect] = []
        self.origin: QPoint | None = None
        self.current = QRect()
        self.middle_origin: QPoint | None = None
        geometry = virtual_desktop_geometry()
        if geometry.isValid():
            self.setGeometry(geometry)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.desktop)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 85))
        for index, rect in enumerate(self.capture_rects, start=1):
            painter.drawPixmap(rect, self.desktop, rect)
            painter.setPen(QPen(QColor("#36C275"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)
            painter.setBrush(QColor("#36C275"))
            painter.drawRect(QRect(rect.left(), rect.top(), 28, 24))
            painter.setPen(QColor("white"))
            painter.drawText(QRect(rect.left(), rect.top(), 28, 24), Qt.AlignmentFlag.AlignCenter, str(index))
        if not self.current.isNull():
            painter.drawPixmap(self.current, self.desktop, self.current)
            painter.setPen(QPen(QColor(YELLOW), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(self.current)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#1976D2"))
        painter.drawRoundedRect(QRect(12, 12, 650, 42), 7, 7)
        painter.setPen(QColor("white"))
        total_width = sum(image.width() for image in self.captures)
        max_height = max((image.height() for image in self.captures), default=0)
        text_value = (
            f"已截 {len(self.captures)} 张 · 累计 {total_width}×{max_height}px   "
            "左键框选 | 中键拖动滚屏 | Space暂停 | Enter完成 | Backspace撤销 | Esc取消"
        )
        painter.drawText(QRect(24, 12, 630, 42), Qt.AlignmentFlag.AlignVCenter, text_value)

    def mousePressEvent(self, event) -> None:
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = point
            self.current = QRect(point, point)
            self.update()
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.middle_origin = point
            self.setCursor(Qt.CursorShape.SizeAllCursor)

    def mouseMoveEvent(self, event) -> None:
        if self.origin is not None:
            point = event.position().toPoint()
            self.current = QRect(self.origin, point).normalized().intersected(self.rect())
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.origin is not None:
            rect = self.current.normalized().intersected(self.desktop.rect())
            self.origin = None
            self.current = QRect()
            if rect.width() >= 5 and rect.height() >= 5:
                self.capture_rects.append(rect)
                self.captures.append(self.desktop.copy(rect))
            self.update()
        elif event.button() == Qt.MouseButton.MiddleButton and self.middle_origin is not None:
            delta = event.position().toPoint() - self.middle_origin
            self.middle_origin = None
            self.setCursor(Qt.CursorShape.CrossCursor)
            self._scroll_underlay(delta, event.globalPosition().toPoint())

    def _scroll_underlay(self, delta: QPoint, global_point: QPoint) -> None:
        if abs(delta.y()) < 15 and abs(delta.x()) < 15:
            return
        try:
            import pyautogui
            self.hide()
            QApplication.processEvents()
            if abs(delta.y()) >= 15:
                pyautogui.scroll(-int(delta.y() / 20), x=global_point.x(), y=global_point.y())
            if abs(delta.x()) >= 15 and hasattr(pyautogui, "hscroll"):
                pyautogui.hscroll(-int(delta.x() / 20), x=global_point.x(), y=global_point.y())
            time.sleep(.15)
            self.desktop = grab_virtual_desktop()
            self.show()
            self.raise_()
            self.activateWindow()
            self.update()
        except Exception:
            self.show()
            self.raise_()

    def keyPressEvent(self, event) -> None:
        if event.key() in {Qt.Key.Key_Return, Qt.Key.Key_Enter}:
            if self.captures:
                self.accept()
            return
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        if event.key() in {Qt.Key.Key_Backspace, Qt.Key.Key_Delete}:
            if self.captures:
                self.captures.pop()
                self.capture_rects.pop()
                self.update()
            return
        if event.key() == Qt.Key.Key_Space:
            self.pause_capture()
            return
        super().keyPressEvent(event)

    def pause_capture(self) -> None:
        self.hide()
        dialog = QDialog(None)
        dialog.setWindowTitle("截图已暂停")
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("截图覆盖层已隐藏，现在可以操作或滚动底层窗口。"))
        resume = QPushButton("继续截图（Space）")
        resume.setObjectName("primary")
        resume.clicked.connect(dialog.accept)
        layout.addWidget(resume)
        shortcut = QShortcut(QKeySequence("Space"), dialog)
        shortcut.activated.connect(dialog.accept)
        dialog.exec()
        time.sleep(.12)
        self.desktop = grab_virtual_desktop()
        self.show()
        self.raise_()
        self.activateWindow()
        self.update()


class ScreenshotSessionDialog(QDialog):
    """Review the regions collected by the continuous screenshot overlay."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("多区域截图")
        self.resize(760, 560)
        self.captures: list[QPixmap] = []
        self.output_path = ""
        layout = QVBoxLayout(self)
        layout.addWidget(section_label("截图列表"))
        layout.addWidget(muted_label("可跨显示器多次框选；确认后进入拼接预览。"))
        self.list = QListWidget()
        self.list.setIconSize(QSize(150, 100))
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setSpacing(8)
        layout.addWidget(self.list, 1)
        footer = QHBoxLayout()
        footer.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        finish = QPushButton("进入拼接预览")
        finish.setObjectName("primary")
        finish.clicked.connect(self.finish)
        footer.addWidget(cancel)
        footer.addWidget(finish)
        layout.addLayout(footer)

    def load_captures(self, captures: list[QPixmap]) -> None:
        self.captures = [QPixmap(image) for image in captures if not image.isNull()]
        self.refresh()

    def refresh(self) -> None:
        self.list.clear()
        for index, pixmap in enumerate(self.captures, start=1):
            preview = pixmap.scaled(150, 100, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
            item = QListWidgetItem(QIcon(preview), f"截图 {index}\n{pixmap.width()}×{pixmap.height()}")
            item.setSizeHint(QSize(175, 135))
            self.list.addItem(item)

    def finish(self) -> None:
        if not self.captures:
            QMessageBox.warning(self, "提示", "请至少完成一次截图")
            return
        self.accept()


class TableFontDelegate(QStyledItemDelegate):
    """Keep the native cell editor visually identical to the displayed item."""

    def createEditor(self, parent, option, index):  # noqa: N802
        editor = super().createEditor(parent, option, index)
        if editor is not None:
            table = self.parent()
            configured_size = table.property("classifierFontSize") if table is not None else None
            font_size = int(configured_size or option.font.pointSize() or 11)
            editor_font = QFont(option.font)
            editor_font.setPointSize(font_size)
            editor.setFont(editor_font)
            editor.setStyleSheet(
                "padding: 0 5px; min-height: 0; border: 2px solid #F4C400; "
                "border-radius: 2px; background: #FFFFFF; "
                f"font-size: {font_size}pt;"
            )
        return editor


class DownwardComboBox(QComboBox):
    """Combo box whose popup always starts below the current cell."""

    groupShortcutPressed = Signal(str)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        # +/- should trigger group shortcuts, not scroll through ABCD options.
        modifiers = event.modifiers()
        blocked = (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        )
        if not (modifiers & blocked) and not event.isAutoRepeat():
            nk = int(event.nativeVirtualKey())
            ns = int(event.nativeScanCode())
            key = event.key()
            text = event.text()
            keypad_group = ClassifierTable._keypad_digit_group(event)
            if keypad_group is not None:
                self.groupShortcutPressed.emit(keypad_group)
                event.accept()
                return
            if key in {Qt.Key.Key_Plus, Qt.Key.Key_Equal} or text in {"+", "＋", "="} or nk in {0x6B, 0xBB} or ns == 0x4E:
                self.groupShortcutPressed.emit("D")
                event.accept()
                return
            if key in {Qt.Key.Key_Minus, Qt.Key.Key_Underscore} or text in {"-", "－", "_"} or nk in {0x6D, 0xBD} or ns == 0x4A:
                self.groupShortcutPressed.emit("C")
                event.accept()
                return
        super().keyPressEvent(event)

    def showPopup(self) -> None:  # noqa: N802
        row_height = max(self.view().sizeHintForRow(0), self.fontMetrics().height() + 10)
        self.view().setMinimumHeight(row_height * self.count() + 2)
        self.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        super().showPopup()
        QTimer.singleShot(0, self._position_popup_below)

    def _position_popup_below(self) -> None:
        popup = self.view().window()
        position_dropdown_popup(self, popup, min_width=self.width())
        self.view().scrollToTop()


class GroupCellButton(QComboBox):
    """Native combo-style group cell whose arrow is the only popup trigger."""

    groupChanged = Signal(int, str)  # row_index, group
    rowClicked = Signal(int, object)  # row_index, keyboard modifiers

    def __init__(self, group: str, row_index: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._row = row_index
        self.setObjectName("groupCell")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.addItems(list("ABCD"))
        self.setCurrentText(group if group in "ABCD" else "B")
        self.textActivated.connect(self._on_group_picked)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.rowClicked.emit(self._row, event.modifiers())
            # Keep the value area passive.  Only the 24 px drop-down section
            # behaves like a combo-box button.
            if event.position().x() < self.width() - 24:
                event.accept()
                return
        super().mousePressEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        # Scrolling the table must not accidentally change the group value.
        event.ignore()

    def showPopup(self) -> None:  # noqa: N802
        row_height = 24
        for row in range(self.count()):
            self.model().setData(
                self.model().index(row, 0),
                QSize(self.width(), row_height),
                Qt.ItemDataRole.SizeHintRole,
            )
        actual_row_height = max(row_height, self.view().sizeHintForRow(0))
        self.view().setFixedHeight(actual_row_height * self.count() + 2)
        self.view().setMinimumWidth(self.width())
        self.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        super().showPopup()
        QTimer.singleShot(0, self._position_popup_below)

    def _position_popup_below(self) -> None:
        popup = self.view().window()
        # The popup frame has its own margins.  Fixing its total height to the
        # raw item height clips rows, so constrain only the width and let the
        # popup layout include its frame around the four fixed-height items.
        popup.setMinimumHeight(0)
        popup.setMaximumHeight(16777215)
        popup.setFixedWidth(self.width())
        if popup.layout() is not None:
            popup.layout().activate()
        popup.adjustSize()
        position_dropdown_popup(self, popup, min_width=self.width())
        current = self.model().index(self.currentIndex(), 0)
        self.view().setCurrentIndex(current)
        selection = self.view().selectionModel()
        if selection is not None:
            selection.select(
                current,
                QItemSelectionModel.SelectionFlag.ClearAndSelect,
            )
        self.view().scrollTo(current)
        self.view().setFocus(Qt.FocusReason.PopupFocusReason)

    def _on_group_picked(self, group: str) -> None:
        if group in "ABCD":
            self.groupChanged.emit(self._row, group)


class ClassifierTable(QTableWidget):
    """Classification table that delegates native drag reordering to its data model."""

    rowsReordered = Signal(list, int)
    moveRequested = Signal(int)
    selectionMoveRequested = Signal(int)
    groupRequested = Signal(str)

    def __init__(self, rows: int, columns: int, parent: QWidget | None = None) -> None:
        super().__init__(rows, columns, parent)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @staticmethod
    def _keypad_digit_group(event) -> str | None:
        """Map Numpad 1/2/3/0 (or main row 1/2/3/0 when not in an input field) to C/A/B/D."""
        key = event.key()
        text_value = event.text()
        nk = int(event.nativeVirtualKey())
        ns = int(event.nativeScanCode())
        is_keypad = bool(event.modifiers() & Qt.KeyboardModifier.KeypadModifier)
        # Numpad 1, 2, 3, 0 virtual keys (0x61, 0x62, 0x63, 0x60), hardware scan codes (0x4F, 0x50, 0x51, 0x52),
        # or main/keypad digit keys 1, 2, 3, 0 when in browse mode.
        if nk == 0x61 or ns == 0x4F or key == Qt.Key.Key_1 or text_value == "1" or (is_keypad and key == Qt.Key.Key_End):
            return "C"
        if nk == 0x62 or ns == 0x50 or key == Qt.Key.Key_2 or text_value == "2" or (is_keypad and key == Qt.Key.Key_Down):
            return "A"
        if nk == 0x63 or ns == 0x51 or key == Qt.Key.Key_3 or text_value == "3" or (is_keypad and key == Qt.Key.Key_PageDown):
            return "B"
        if nk == 0x60 or (ns == 0x52 and (is_keypad or key != Qt.Key.Key_Insert)) or key == Qt.Key.Key_0 or text_value == "0" or (is_keypad and key == Qt.Key.Key_Insert):
            return "D"
        return None

    @staticmethod
    def _classification_key(event) -> tuple[str, Any] | None:
        modifiers = event.modifiers()
        key = event.key()
        blocked = (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
            | Qt.KeyboardModifier.ShiftModifier
        )
        active_modifiers = modifiers & blocked
        if (
            active_modifiers == Qt.KeyboardModifier.ControlModifier
            and key in {Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right}
        ):
            return "cursor", -1 if key in {Qt.Key.Key_Up, Qt.Key.Key_Left} else 1
        if active_modifiers:
            return None
        keypad_group = ClassifierTable._keypad_digit_group(event)
        if keypad_group is not None:
            return "group", keypad_group
        if key == Qt.Key.Key_Left:
            return "cursor", -1
        if key == Qt.Key.Key_Right:
            return "cursor", 1
        text_value = event.text()
        nk = int(event.nativeVirtualKey())
        ns = int(event.nativeScanCode())
        if key == Qt.Key.Key_Up:
            return "move", -1
        if key == Qt.Key.Key_Down:
            return "move", 1
        if key in {Qt.Key.Key_Plus, Qt.Key.Key_Equal} or text_value in {"+", "＋", "="} or nk in {0x6B, 0xBB} or ns == 0x4E:
            return "group", "D"
        if key in {Qt.Key.Key_Minus, Qt.Key.Key_Underscore} or text_value in {"-", "－", "_"} or nk in {0x6D, 0xBD} or ns == 0x4A:
            return "group", "C"
        return None

    def keyPressEvent(self, event) -> None:  # noqa: N802
        action = self._classification_key(event)
        if action:
            if event.isAutoRepeat():
                event.accept()
                return
            kind, value = action
            if kind == "move":
                self.moveRequested.emit(int(value))
            elif kind == "cursor":
                self.selectionMoveRequested.emit(int(value))
            else:
                self.groupRequested.emit(str(value))
            event.accept()
            return
        super().keyPressEvent(event)

    def dropEvent(self, event) -> None:
        selected = sorted({index.row() for index in self.selectionModel().selectedRows()})
        if not selected:
            event.ignore()
            return
        position = event.position().toPoint()
        target = self.rowAt(position.y())
        if target < 0:
            target = self.rowCount()
        else:
            rect = self.visualItemRect(self.item(target, 0))
            if position.y() > rect.center().y():
                target += 1
        self.rowsReordered.emit(selected, target)
        event.acceptProposedAction()


class ClassifierHistoryDialog(QDialog):
    """Browse editable classification-table snapshots without mixing OCR history."""

    def __init__(self, repository: Repository, restore_callback, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.restore_callback = restore_callback
        self.items: list[dict[str, Any]] = []
        self.setWindowTitle("分类表历史")
        self.resize(760, 480)
        layout = QVBoxLayout(self)
        layout.addWidget(section_label("已保存的分类表"))
        layout.addWidget(muted_label("恢复后可继续修改名称、分组和分类，再导出 Excel。", True))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["保存时间", "书名", "页码", "条目数"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(self.restore_selected)
        layout.addWidget(self.table, 1)
        buttons = QHBoxLayout()
        refresh = QPushButton("刷新")
        refresh.clicked.connect(self.refresh)
        delete = QPushButton("删除")
        delete.clicked.connect(self.delete_selected)
        clear = QPushButton("清空全部")
        clear.clicked.connect(self.clear_all)
        restore = QPushButton("恢复到分类表")
        restore.setObjectName("primary")
        restore.clicked.connect(self.restore_selected)
        close = QPushButton("关闭")
        close.clicked.connect(self.reject)
        buttons.addWidget(refresh)
        buttons.addWidget(delete)
        buttons.addWidget(clear)
        buttons.addStretch()
        buttons.addWidget(restore)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        self.repository.reload()
        self.items = [
            item for item in (self.repository.get("classifier_history", []) or [])
            if isinstance(item, dict) and isinstance(item.get("snapshot"), dict)
        ]
        self.table.setRowCount(len(self.items))
        for row, item in enumerate(self.items):
            values = (
                item.get("timestamp", ""), item.get("book_name", ""),
                item.get("page_no", ""), item.get("row_count", 0),
            )
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, column, cell)

    def _selected_item(self) -> dict[str, Any] | None:
        row = self.table.currentRow()
        return self.items[row] if 0 <= row < len(self.items) else None

    def restore_selected(self, *_args) -> None:
        item = self._selected_item()
        if item is None:
            QMessageBox.information(self, "提示", "请先选择一条分类表历史记录")
            return
        if QMessageBox.question(
            self, "恢复分类表",
            "恢复会替换当前分类表中的内容，是否继续？",
        ) != QMessageBox.StandardButton.Yes:
            return
        self.restore_callback(item)
        self.accept()

    def delete_selected(self) -> None:
        item = self._selected_item()
        if item is None:
            QMessageBox.information(self, "提示", "请先选择一条分类表历史记录")
            return
        if QMessageBox.question(
            self, "删除分类表历史", "确定删除选中的分类表历史记录吗？",
        ) != QMessageBox.StandardButton.Yes:
            return
        target_id = str(item.get("id", ""))
        history = list(self.repository.get("classifier_history", []) or [])
        if target_id:
            history = [entry for entry in history if str(entry.get("id", "")) != target_id]
        else:
            history = [entry for entry in history if entry is not item]
        self.repository.set("classifier_history", history)
        self.refresh()
        show_bottom_right_toast(self, "删除成功", "已删除选中的分类表历史记录")

    def clear_all(self) -> None:
        history = list(self.repository.get("classifier_history", []) or [])
        if not history:
            QMessageBox.information(self, "提示", "分类表历史记录已经为空")
            return
        if QMessageBox.question(
            self, "确认清空分类表历史",
            f"确定清空全部 {len(history)} 条分类表历史记录吗？",
        ) != QMessageBox.StandardButton.Yes:
            return
        self.repository.set("classifier_history", [])
        self.refresh()
        show_bottom_right_toast(self, "清空完成", "分类表历史记录已全部清空")


class ResizableTableTextEdit(QTextEdit):
    """QTextEdit allowing direct mouse-drag resizing of 5-column grouped tables."""

    columnWidthsChanged = Signal(list)
    moveBGroupRequested = Signal(int, int, str, str)
    DEFAULT_COL_WIDTHS = [10.0, 15.0, 25.0, 25.0, 25.0]
    MIN_COL_PCT = 5.0
    HIT_MARGIN = 6.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._col_widths: list[float] = list(self.DEFAULT_COL_WIDTHS)
        self._drag_col: int = -1
        self._drag_start_x: float = 0.0
        self._drag_start_widths: list[float] = []
        self._drag_table_width: float = 0.0
        self.viewport().setMouseTracking(True)

    def set_column_widths(self, widths: list[float]) -> None:
        if len(widths) == len(self.DEFAULT_COL_WIDTHS) and all(w > 0 for w in widths):
            total = sum(widths)
            self._col_widths = [round(w * 100.0 / total, 1) for w in widths]
            self._col_widths[-1] = round(100.0 - sum(self._col_widths[:-1]), 1)

    def _find_table(self) -> QTextTable | None:
        for frame in self.document().rootFrame().childFrames():
            if isinstance(frame, QTextTable) and frame.columns() == len(self._col_widths):
                return frame
        return None

    def apply_table_widths(self) -> None:
        table = self._find_table()
        if table is None:
            return
        constraints = [
            QTextLength(QTextLength.Type.PercentageLength, pct)
            for pct in self._col_widths
        ]
        fmt = table.format()
        fmt.setWidth(QTextLength(QTextLength.Type.PercentageLength, 100.0))
        fmt.setColumnWidthConstraints(constraints)
        table.setFormat(fmt)

    def _table_viewport_rect(self, table: QTextTable) -> QRectF:
        rect = self.document().documentLayout().frameBoundingRect(table)
        dx = float(self.horizontalScrollBar().value())
        dy = float(self.verticalScrollBar().value())
        return rect.translated(-dx, -dy)

    def _hit_border(self, pos: QPointF) -> tuple[int, float]:
        table = self._find_table()
        if table is None:
            return -1, 0.0
        rect = self._table_viewport_rect(table)
        if rect.width() <= 0 or not (rect.top() - 4.0 <= pos.y() <= rect.bottom() + 4.0):
            return -1, 0.0
        cumulative = 0.0
        for index in range(len(self._col_widths) - 1):
            cumulative += self._col_widths[index]
            border_x = rect.left() + rect.width() * (cumulative / 100.0)
            if abs(pos.x() - border_x) <= self.HIT_MARGIN:
                return index, rect.width()
        return -1, 0.0

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            col, table_width = self._hit_border(pos)
            if col >= 0 and table_width > 0:
                self._drag_col = col
                self._drag_start_x = pos.x()
                self._drag_start_widths = list(self._col_widths)
                self._drag_table_width = table_width
                self.viewport().setCursor(Qt.CursorShape.SplitHCursor)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pos = event.position()
        if self._drag_col >= 0 and self._drag_table_width > 0:
            delta_pct = (pos.x() - self._drag_start_x) / self._drag_table_width * 100.0
            i = self._drag_col
            pair_sum = self._drag_start_widths[i] + self._drag_start_widths[i + 1]
            new_left = max(
                self.MIN_COL_PCT,
                min(pair_sum - self.MIN_COL_PCT, self._drag_start_widths[i] + delta_pct),
            )
            new_left = round(new_left, 1)
            new_right = round(pair_sum - new_left, 1)
            updated = list(self._drag_start_widths)
            updated[i] = new_left
            updated[i + 1] = new_right
            if updated != self._col_widths:
                self._col_widths = updated
                self.apply_table_widths()
            event.accept()
            return
        col, _width = self._hit_border(pos)
        self.viewport().setCursor(
            Qt.CursorShape.SplitHCursor if col >= 0 else Qt.CursorShape.IBeamCursor
        )
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag_col >= 0 and event.button() == Qt.MouseButton.LeftButton:
            self._drag_col = -1
            col, _width = self._hit_border(event.position())
            self.viewport().setCursor(
                Qt.CursorShape.SplitHCursor if col >= 0 else Qt.CursorShape.IBeamCursor
            )
            self.columnWidthsChanged.emit(list(self._col_widths))
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _b_group_cell_for_cursor(
        self, cursor: QTextCursor
    ) -> tuple[int, int, str, int] | None:
        """Return (record_index, line_index, line_text, total_lines) if cursor is in a B-group cell."""
        table = cursor.currentTable()
        if table is None or table.columns() != 5:
            return None
        cell = table.cellAt(cursor)
        if not cell.isValid() or cell.row() < 1 or cell.column() != 3:
            return None
        start = cell.firstCursorPosition().position()
        end = cell.lastCursorPosition().position()
        if start >= end:
            return None
        full_cursor = QTextCursor(self.document())
        full_cursor.setPosition(start)
        full_cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        raw_lines = re.split(r"[\u2028\u2029\n]", full_cursor.selectedText())
        non_empty = [
            (idx, line.strip())
            for idx, line in enumerate(raw_lines)
            if line.strip()
        ]
        if not non_empty:
            return None
        before_cursor = QTextCursor(self.document())
        before_cursor.setPosition(start)
        before_cursor.setPosition(
            max(start, min(cursor.position(), end)), QTextCursor.MoveMode.KeepAnchor
        )
        clicked_raw = len(re.split(r"[\u2028\u2029\n]", before_cursor.selectedText())) - 1
        chosen_pos = len(non_empty) - 1
        for pos_idx, (raw_idx, _text) in enumerate(non_empty):
            if raw_idx >= clicked_raw:
                chosen_pos = pos_idx
                break
        return cell.row() - 1, chosen_pos, non_empty[chosen_pos][1], len(non_empty)

    def _b_group_cell_at(self, pos: QPoint) -> tuple[int, int, str, int] | None:
        return self._b_group_cell_for_cursor(self.cursorForPosition(pos))

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if not event.modifiers() and event.key() in (Qt.Key.Key_F5, Qt.Key.Key_F6):
            if not event.isAutoRepeat():
                target_group = "C" if event.key() == Qt.Key.Key_F5 else "D"
                info = self._b_group_cell_for_cursor(self.textCursor())
                if info is None:
                    viewport_pos = self.viewport().mapFromGlobal(QCursor.pos())
                    if self.viewport().rect().contains(viewport_pos):
                        info = self._b_group_cell_at(viewport_pos)
                if info is not None:
                    record_index, line_index, line_text, _total_lines = info
                    self.moveBGroupRequested.emit(
                        record_index, line_index, line_text, target_group
                    )
            event.accept()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = self.createStandardContextMenu()
        info = self._b_group_cell_at(event.pos())
        if info is not None:
            record_index, line_index, line_text, _total_lines = info
            first_action = menu.actions()[0] if menu.actions() else None
            display = line_text if len(line_text) <= 16 else line_text[:15] + "…"
            for target_group, shortcut_label in (("C", "F5"), ("D", "F6")):
                action = QAction(f"将「{display}」移至 {target_group} 组	{shortcut_label}", menu)
                action.triggered.connect(
                    lambda _checked=False, r=record_index, li=line_index, t=line_text, g=target_group:
                    self.moveBGroupRequested.emit(r, li, t, g)
                )
                menu.insertAction(first_action, action)
            menu.insertSeparator(first_action)
        menu.exec(event.globalPos())


class OCRPage(QWidget):
    # Keep table-column meanings explicit: the display order intentionally
    # starts with category, ahead of the recognised text.
    CATEGORY_COLUMN = 0
    LABEL_COLUMN = 1
    Y_COLUMN = 2
    X_COLUMN = 3
    HEIGHT_COLUMN = 4
    CONFIDENCE_COLUMN = 5
    GROUP_COLUMN = 6

    statusChanged = Signal(str, str)
    dataChanged = Signal()

    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        self.thread_pool = QThreadPool.globalInstance()
        self.paths: list[str] = []
        self.results: list[dict[str, Any]] = []
        self.rows: list[dict[str, Any]] = []
        self.verification_path = ""
        self._selection_anchor_row: int | None = None
        self._table_dirty = False
        self.undo_stack: list[dict[str, Any]] = []
        self.redo_stack: list[dict[str, Any]] = []
        self.parsed_snapshot: dict[str, Any] = {}

        self.mode = "accurate"
        self.category_colors = dict(self.repository.get("qt_category_colors", {}) or {})
        self.notice_timer = QTimer(self)
        self.notice_timer.setSingleShot(True)
        self.notice_timer.timeout.connect(self._fade_top_notice)
        self._build()
        application = QApplication.instance()
        if application is not None:
            application.installEventFilter(self)
        self._refresh_key_states()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if (
            hasattr(self, "verification_viewer")
            and watched is self.verification_viewer.label
            and event.type() == QEvent.Type.MouseButtonDblClick
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._verification_image_double_clicked(event.position().toPoint())
            event.accept()
            return True
        if (
            event.type() == QEvent.Type.KeyPress
            and hasattr(self, "verification_line")
            and watched is self.verification_line
            and event.key() == Qt.Key.Key_Escape
        ):
            self._finish_verification_line_edit()
            event.accept()
            return True
        if (
            event.type() == QEvent.Type.KeyPress
            and hasattr(self, "result_stack")
            and self.result_stack.currentIndex() == 1
            and self.isVisible()
            and (
                self._classifier_table_has_focus()
                or (
                    hasattr(self, "verification_dialog")
                    and self.verification_dialog.isVisible()
                    and self.verification_dialog.isActiveWindow()
                )
            )
        ):
            if not self._classifier_cell_editor_has_focus():
                action = ClassifierTable._classification_key(event)
                if action and action[0] == "cursor":
                    if not event.isAutoRepeat():
                        self.move_selection_cursor(int(action[1]))
                    event.accept()
                    return True
                if action and action[0] == "move":
                    if not event.isAutoRepeat():
                        self.move_row(int(action[1]))
                    event.accept()
                    return True
                if event.key() == Qt.Key.Key_Insert and not event.modifiers():
                    if not event.isAutoRepeat():
                        self.add_row()
                    event.accept()
                    return True
                if event.key() == Qt.Key.Key_Delete and not event.modifiers():
                    if not event.isAutoRepeat():
                        self.delete_rows()
                    event.accept()
                    return True
                native_key = int(event.nativeVirtualKey())
                native_scan = int(event.nativeScanCode())
                group = None
                if action and action[0] == "group":
                    group = str(action[1])
                elif native_key in {0x6B, 0xBB} or native_scan == 0x4E:
                    # Windows VK_ADD / VK_OEM_PLUS / keypad-add scan code.
                    group = "D"
                elif native_key in {0x6D, 0xBD} or native_scan == 0x4A:
                    # Windows VK_SUBTRACT / VK_OEM_MINUS / keypad-minus scan code.
                    group = "C"
                if group is not None:
                    if not event.isAutoRepeat():
                        self.set_selected_group(group)
                    event.accept()
                    return True
        return super().eventFilter(watched, event)

    def _classifier_table_has_focus(self) -> bool:
        """Return whether keyboard input currently belongs to the classifier table."""
        if not hasattr(self, "table"):
            return False
        focus = QApplication.focusWidget()
        return bool(
            focus is not None
            and (focus is self.table or self.table.isAncestorOf(focus))
        )

    def _classifier_cell_editor_has_focus(self) -> bool:
        """Detect a real in-cell editor or any active text/number input field."""
        focus = QApplication.focusWidget()
        if focus is None:
            return False
        if isinstance(focus, (QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit)):
            return True
        if isinstance(focus, QComboBox) and focus.isEditable():
            return True
        if (
            not hasattr(self, "table")
            or self.table.state() != QAbstractItemView.State.EditingState
        ):
            return False
        if focus in {self.table, self.table.viewport()}:
            return False
        if isinstance(focus, GroupCellButton):
            return False
        return self.table.isAncestorOf(focus)

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        self.outer_layout = outer
        outer.setContentsMargins(16, 12, 16, 14)
        outer.setSpacing(10)

        step_card = card()
        self.step_card = step_card
        step_layout = QHBoxLayout(step_card)
        self.step_layout = step_layout
        step_layout.setContentsMargins(12, 7, 12, 7)
        step_layout.setSpacing(8)
        self.step_group = QButtonGroup(self)
        self.step_group.setExclusive(True)
        self.step_buttons: list[QPushButton] = []
        self.step_widths = (210, 170, 180, 180)
        self.step_arrows: list[QLabel] = []
        for index, (title, subtitle) in enumerate([
            ("交互绘图", "标注与区域选择"),
            ("分类表格", "生成结构化数据"),
            ("文本报告", "生成识别报告"),
            ("Excel 预览", "查看分组导出效果"),
        ], start=1):
            button = StepButton(index, title, subtitle)
            button.setFixedWidth(self.step_widths[index - 1])
            button.setProperty("pageIndex", index - 1)
            button.clicked.connect(lambda _checked=False, i=index - 1: self._switch_step(i))
            self.step_group.addButton(button)
            self.step_buttons.append(button)
            step_layout.addWidget(button)
            if index < 4:
                arrow = QLabel("›")
                arrow.setFixedWidth(12)
                arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
                arrow.setStyleSheet("font-size:18px;font-weight:300;color:#B8BDC4;")
                step_layout.addWidget(arrow)
                self.step_arrows.append(arrow)
        step_layout.addStretch(1)
        self.step_buttons[0].setChecked(True)
        outer.addWidget(step_card)

        self.top_notice_bar = QFrame()
        self.top_notice_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        notice_layout = QHBoxLayout(self.top_notice_bar)
        notice_layout.setContentsMargins(0, 0, 8, 0)
        notice_layout.setSpacing(8)
        self.top_notice = QLabel("")
        self.top_notice.setWordWrap(True)
        self.top_notice.setMinimumHeight(38)
        self.top_notice.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        notice_layout.addWidget(self.top_notice, 1)
        self.notice_undo_button = QPushButton("撤销")
        self.notice_undo_button.setMinimumHeight(28)
        self.notice_undo_button.clicked.connect(self.undo)
        self.notice_undo_button.hide()
        notice_layout.addWidget(self.notice_undo_button)
        self.top_notice_bar.hide()
        self.notice_opacity = QGraphicsOpacityEffect(self.top_notice_bar)
        self.notice_opacity.setOpacity(1.0)
        self.top_notice_bar.setGraphicsEffect(self.notice_opacity)
        self.notice_animation = QPropertyAnimation(self.notice_opacity, b"opacity", self)
        self.notice_animation.setDuration(320)
        self.notice_animation.finished.connect(self.top_notice_bar.hide)

        workspace = QHBoxLayout()
        self.workspace_layout = workspace
        workspace.setSpacing(10)
        outer.addLayout(workspace, 1)

        params = card()
        self.params_card = params
        params.setProperty("panelRole", "parameters")
        params.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        add_shadow(params, blur=24, opacity=26)
        params.setFixedWidth(210)
        params_layout = QVBoxLayout(params)
        self.params_layout = params_layout
        params_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        self.params_scroll = scroll
        scroll.setObjectName("paramsScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.viewport().setStyleSheet("background:transparent;")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_content = QWidget()
        scroll_content.setObjectName("paramsContent")
        scroll_content.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        scroll_layout = QVBoxLayout(scroll_content)
        self.params_content_layout = scroll_layout
        scroll_layout.setContentsMargins(14, 14, 14, 10)
        scroll_layout.setSpacing(9)

        scroll_layout.addWidget(section_label("1. 导入图片"))
        self.drop_zone = DropZone()
        self.drop_zone.clicked.connect(self.choose_files)
        self.drop_zone.filesDropped.connect(self.import_files)
        scroll_layout.addWidget(self.drop_zone)
        support = QHBoxLayout()
        support.addWidget(muted_label("支持 JPG / PNG / BMP / TIFF"))
        clear = QPushButton("清空")
        clear.setStyleSheet("border:0;background:transparent;color:#92979E;padding:0;min-height:24px;")
        clear.clicked.connect(self.clear_files)
        support.addWidget(clear)
        scroll_layout.addLayout(support)
        self.hint = muted_label("请选择图片后开始识别", True)
        self.hint.setStyleSheet("background:#FFF9E8;color:#8A6A00;padding:8px;border-radius:7px;")
        scroll_layout.addWidget(self.hint)

        scroll_layout.addWidget(section_label("2. 识别质量"))
        mode_row = QHBoxLayout()
        mode_row.setSpacing(5)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_buttons: dict[str, QPushButton] = {}
        for mode, name in MODE_NAMES.items():
            button = QPushButton(name)
            button.setObjectName("recognitionMode")
            button.setProperty("compactParam", "true")
            button.setCheckable(True)
            button.setMinimumWidth(0)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            button.clicked.connect(lambda _checked=False, value=mode: self.select_mode(value))
            self.mode_group.addButton(button)
            self.mode_buttons[mode] = button
            mode_row.addWidget(button, 1)
        self.mode_buttons["accurate"].setChecked(True)
        scroll_layout.addLayout(mode_row)

        scroll_layout.addWidget(section_label("3. 图片处理"))
        process_row = QHBoxLayout()
        self.process_buttons: list[QPushButton] = []
        for title, handler in [
            ("拼接", self.merge_images),
            ("截图", self.capture_screen),
            ("裁剪", self.crop_image),
        ]:
            button = QPushButton(title)
            button.setProperty("compactParam", "true")
            button.setMinimumWidth(0)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            button.clicked.connect(handler)
            process_row.addWidget(button, 1)
            self.process_buttons.append(button)
        scroll_layout.addLayout(process_row)

        scroll_layout.addWidget(section_label("4. 坐标模式"))
        self.coordinate_layout = QVBoxLayout()
        self.coordinate_layout.setContentsMargins(0, 0, 0, 0)
        self.coordinate_layout.setSpacing(3)
        self.line_radio = QRadioButton("直线模式")
        self.curve_radio = QRadioButton("曲线模式")
        self.line_radio.setChecked(True)
        self.line_radio.toggled.connect(lambda checked: self.plot.set_curve_mode(not checked) if hasattr(self, "plot") else None)
        self.curve_radio.toggled.connect(self._curve_mode_changed)
        self.coordinate_layout.addWidget(self.line_radio)
        self.coordinate_layout.addWidget(self.curve_radio)
        self.clear_classification_button = QPushButton("清理分割线分类")
        self.clear_classification_button.setFixedHeight(30)
        self.clear_classification_button.clicked.connect(
            self.clear_divider_classification
        )
        self.coordinate_layout.addWidget(self.clear_classification_button)
        scroll_layout.addLayout(self.coordinate_layout)

        scroll_layout.addWidget(section_label("5. 书籍信息"))
        form = QFormLayout()
        self.book_name = QLineEdit(str(self.repository.get("book_name", "")))
        self.book_name.setProperty("compactParamInput", "true")
        self.book_name.setMinimumWidth(0)
        self.book_name.editingFinished.connect(
            lambda: self.repository.set("book_name", self.book_name.text().strip())
        )
        self.book_page = QSpinBox()
        self.book_page.setProperty("compactParamInput", "true")
        self.book_page.setMinimumWidth(0)
        self.book_page.setRange(1, 999999)
        self.book_page.setValue(int(self.repository.get("book_page", 1) or 1))
        self.book_page.valueChanged.connect(
            lambda page: self.repository.set("book_page", int(page))
        )
        form.addRow("书名", self.book_name)
        form.addRow("当前页", self.book_page)
        scroll_layout.addLayout(form)
        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_content)
        params_layout.addWidget(scroll, 1)
        self.start_button = QPushButton("开始识别")
        self.start_button.setObjectName("primary")
        self.start_button.setFixedHeight(48)
        self.start_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.start_button.setStyleSheet(
            f"QPushButton#primary {{background:{YELLOW};border:0;border-radius:0;"
            "border-bottom-left-radius:7px;border-bottom-right-radius:7px;"
            "font-weight:700;padding:0;}"
            "QPushButton#primary:hover {background:#F2B900;border:0;}"
            "QPushButton#primary:pressed {background:#E8AE00;border:0;}"
        )
        self.start_button.clicked.connect(self.start_ocr)
        params_layout.addWidget(self.start_button)
        params_layout.setContentsMargins(1, 1, 1, 1)
        params_layout.setSpacing(0)
        workspace.addWidget(params)

        result_card = card()
        self.result_card = result_card
        result_layout = QVBoxLayout(result_card)
        self.result_layout = result_layout
        result_layout.setContentsMargins(10, 10, 10, 10)
        self.result_stack = QStackedWidget()
        self.plot = PlotCanvas()
        self.plot.dividersChanged.connect(self.classify_dividers)
        self.plot.statusRequested.connect(self._plot_status_requested)
        self.result_stack.addWidget(self.plot)
        self.table_page, self.table = self._build_table_page()
        self.result_stack.addWidget(self.table_page)
        self.report_page, self.report = self._build_report_page()
        self.result_stack.addWidget(self.report_page)
        self.excel_preview_page, self.excel_preview_table = self._build_excel_preview_page()
        self.result_stack.addWidget(self.excel_preview_page)
        result_layout.addWidget(self.result_stack)
        workspace.addWidget(result_card, 1)
        self.page_undo_shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.page_undo_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.page_undo_shortcut.activated.connect(self.undo)
        self.cancel_curve_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.cancel_curve_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.cancel_curve_shortcut.activated.connect(self.cancel_curve_drawing)
        self.apply_layout_scale(1.0, 1.0, 1.0)

    def apply_layout_scale(self, x_scale: float, y_scale: float,
                           ui_scale: float) -> None:
        """Keep the OCR workspace proportional to the 1050 x 730 design."""
        self.outer_layout.setContentsMargins(
            round(16 * x_scale), round(12 * y_scale),
            round(16 * x_scale), round(14 * y_scale),
        )
        self.outer_layout.setSpacing(max(8, round(10 * ui_scale)))
        self.step_layout.setContentsMargins(
            round(12 * x_scale), round(7 * y_scale),
            round(12 * x_scale), round(7 * y_scale),
        )
        self.step_layout.setSpacing(max(6, round(8 * ui_scale)))
        step_button_height = max(50, round(56 * y_scale))
        step_vertical_margin = round(7 * y_scale)
        self.step_card.setFixedHeight(
            step_button_height + step_vertical_margin * 2 + 2
        )
        for width, button in zip(self.step_widths, self.step_buttons):
            if isinstance(button, StepButton):
                button.apply_scale(x_scale, y_scale, ui_scale)
                button.setFixedWidth(max(round(width * x_scale), button.content_minimum_width()))
            else:
                button.setFixedWidth(round(width * x_scale))
        for arrow in self.step_arrows:
            arrow.setFixedWidth(max(10, round(12 * x_scale)))
            arrow.setStyleSheet(
                f"font-size:{max(16, round(18 * ui_scale))}px;"
                "font-weight:300;color:#B8BDC4;"
            )
        self.workspace_layout.setSpacing(max(8, round(10 * x_scale)))
        self.params_card.setFixedWidth(round(210 * x_scale))
        self.params_content_layout.setContentsMargins(
            round(14 * x_scale), round(12 * y_scale),
            round(14 * x_scale), round(8 * y_scale),
        )
        self.params_content_layout.setSpacing(max(6, round(7 * ui_scale)))
        self.coordinate_layout.setSpacing(max(2, round(3 * ui_scale)))
        compact_button_height = max(27, round(28 * y_scale))
        compact_padding = max(6, round(8 * x_scale))
        for button in self.mode_buttons.values():
            button.setStyleSheet(
                f"QPushButton#recognitionMode {{min-height:0;"
                f"max-height:{compact_button_height}px;padding:0 {compact_padding}px;"
                "background:#F6F7F9;border:1px solid #ECEEF1;border-radius:6px;}"
                f"QPushButton#recognitionMode:checked {{background:{YELLOW};"
                f"border-color:{YELLOW};color:{INK};font-weight:700;}}"
                "QPushButton#recognitionMode:hover {background:#FFF8DF;"
                "border-color:#F4D66B;}"
            )
            button.setFixedHeight(compact_button_height)
        for button in self.process_buttons:
            button.setStyleSheet(
                f"min-height:0;max-height:{compact_button_height}px;"
                f"padding:0 {compact_padding}px;background:#F6F7F9;"
                "border:1px solid #ECEEF1;border-radius:6px;"
            )
            button.setFixedHeight(compact_button_height)
        compact_input_height = max(29, round(30 * y_scale))
        for field in (self.book_name, self.book_page):
            field.setStyleSheet(
                f"min-height:0;max-height:{compact_input_height}px;"
                f"padding:0 {max(6, round(8 * x_scale))}px;"
            )
            field.setFixedHeight(compact_input_height)
        clear_height = max(27, round(28 * y_scale))
        self.clear_classification_button.setStyleSheet(
            f"min-height:0;max-height:{clear_height}px;"
            f"padding:0 {max(7, round(9 * x_scale))}px;"
            f"font-size:{max(10, round(11 * ui_scale))}px;"
            "background:#F8F9FA;border:1px solid #E9EBEE;border-radius:6px;"
        )
        self.clear_classification_button.setFixedHeight(clear_height)
        self.drop_zone.setMinimumHeight(max(104, round(112 * y_scale)))
        self.start_button.setFixedHeight(max(40, round(48 * y_scale)))
        params_radius = max(10, round(12 * ui_scale))
        self.start_button.setStyleSheet(
            f"QPushButton#primary {{background:{YELLOW};border:0;border-radius:0;"
            f"border-bottom-left-radius:{params_radius - 1}px;"
            f"border-bottom-right-radius:{params_radius - 1}px;"
            "font-weight:700;padding:0;}"
            "QPushButton#primary:hover {background:#F2B900;border:0;}"
            "QPushButton#primary:pressed {background:#E8AE00;border:0;}"
        )
        self.result_layout.setContentsMargins(
            round(10 * x_scale), round(10 * y_scale),
            round(10 * x_scale), round(10 * y_scale),
        )

    def _build_table_page(self) -> tuple[QWidget, QTableWidget]:
        page = QWidget()
        layout = QVBoxLayout(page)
        toolbar = QHBoxLayout()
        toolbar.addWidget(section_label("分类结果"))
        font_config = self.repository.get("font_config", {}) or {}
        verify = QPushButton("原图")
        verify.clicked.connect(self.open_verification_dialog)
        advanced = QPushButton("其他")
        advanced.setMenu(self._build_advanced_menu())
        layout.addLayout(toolbar)
        undo = QPushButton("撤销")
        undo.clicked.connect(self.undo)
        add = QPushButton("添加")
        add.clicked.connect(self.add_row)
        delete = QPushButton("删除")
        delete.clicked.connect(self.delete_rows)
        up = QPushButton("上移")
        up.clicked.connect(lambda: self.move_row(-1))
        down = QPushButton("下移")
        down.clicked.connect(lambda: self.move_row(1))
        merge = QPushButton("合并")
        merge.clicked.connect(self.merge_rows)
        organize = QToolButton()
        organize.setText("规整")
        organize.setToolTip("执行规则整理并拆分 A 组；点击右侧箭头可单独执行更多整理操作")
        organize.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        organize_menu = QMenu(self)
        organize_menu.addAction("仅整理（替换/空格/清理）", self.batch_cleanup)
        organize_menu.addAction("仅拆分 A 组", self.split_group_a)
        organize_menu.addAction("仅按 Y 调换 A 上方 B/C", self.swap_b_before_a_to_c)
        organize_menu.addAction("仅 C 下 B→C（按下一条开头字）", self.convert_b_below_c_by_prefix)
        organize_menu.addAction("仅按 A 底边划分 B/C（y+height）", self.classify_bc_by_a_bottom)
        organize.setMenu(organize_menu)
        organize.clicked.connect(self.organize_rows)
        assign_c = QToolButton()
        assign_c.setText("归C")
        assign_c.setToolTip("依次执行：按 X 从大到小重排（A 组 +k×height）→ A 后两条短 B→C；点击右侧箭头可单独执行")
        assign_c.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        assign_c_menu = QMenu(self)
        assign_c_menu.addAction("仅按 X 从大到小重排（A 组 +k×height）", self.sort_rows_by_x_desc_with_a_offset)
        assign_c_menu.addAction("仅 A 后两条短 B→C（按字数上限）", self.convert_short_b_after_a_to_c)
        assign_c.setMenu(assign_c_menu)
        assign_c.clicked.connect(self.organize_c_group)
        classifier_history = QPushButton("历史")
        classifier_history.clicked.connect(self.show_classifier_history)
        toolbar.addWidget(undo)
        toolbar.addWidget(add)
        toolbar.addWidget(delete)
        toolbar.addWidget(up)
        toolbar.addWidget(down)
        toolbar.addWidget(merge)
        toolbar.addWidget(organize)
        toolbar.addWidget(assign_c)
        toolbar.addWidget(classifier_history)
        toolbar.addStretch()
        toolbar.addWidget(verify)
        toolbar.addWidget(advanced)
        table = ClassifierTable(0, 7)
        self.table_font_delegate = TableFontDelegate(table)
        table.setItemDelegate(self.table_font_delegate)
        table.setHorizontalHeaderLabels(["分类", "名称", "Y", "X", "高度", "置信度", "分组"])
        table.horizontalHeader().setSectionResizeMode(self.LABEL_COLUMN, QHeaderView.ResizeMode.Stretch)
        for column in (self.CATEGORY_COLUMN, self.CONFIDENCE_COLUMN):
            table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        # The group cell is a styled QComboBox rather than plain item text.
        # ResizeToContents only measures the underlying A/B/C/D item, which
        # becomes too narrow after a style refresh (for example, maximising
        # the main window) and leaves the combo with no text painting area.
        table.horizontalHeader().setSectionResizeMode(self.GROUP_COLUMN, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(self.GROUP_COLUMN, 96)
        for column in (self.Y_COLUMN, self.X_COLUMN, self.HEIGHT_COLUMN):
            table.setColumnHidden(column, True)
        initial_size = int(font_config.get("font_size", 11) or 11)
        self._applied_font_size = initial_size
        table.setProperty("classifierFontSize", initial_size)
        table.setFont(QFont("Microsoft YaHei UI", initial_size, QFont.Weight.Bold))
        table.setStyleSheet(self._classifier_table_font_style(initial_size))
        header_font = table.horizontalHeader().font()
        header_font.setPointSize(max(8, initial_size - 1))
        header_font.setBold(True)
        table.horizontalHeader().setFont(header_font)
        table.verticalHeader().setDefaultSectionSize(max(initial_size * 2 + 12, 34))
        table.itemChanged.connect(self._table_changed)
        table.clicked.connect(self._activate_group_cell_for_record)
        table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        table.customContextMenuRequested.connect(self.show_table_context_menu)
        table.rowsReordered.connect(self.reorder_rows)
        table.moveRequested.connect(self.move_row)
        table.selectionMoveRequested.connect(self.move_selection_cursor)
        table.groupRequested.connect(self.set_selected_group)
        table.itemSelectionChanged.connect(self._sync_verification_from_table)
        for sequence, handler in [
            ("Insert", self.add_row), ("Delete", self.delete_rows),
            ("Ctrl+Y", self.redo),
            ("Alt+Up", lambda: self.move_row(-1)), ("Alt+Down", lambda: self.move_row(1)),
            ("Space", self.toggle_mark_selected),
        ]:
            shortcut = QShortcut(QKeySequence(sequence), table)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(handler)
        self.keypad_group_shortcuts = []
        for sequence, group in (
            ("Num+1", "C"), ("Num+2", "A"), ("Num+3", "B"), ("Num+0", "D"),
            ("Num++", "D"), ("Num+-", "C"),
        ):
            shortcut = QShortcut(QKeySequence(sequence), table)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(
                lambda value=group: self._activate_group_shortcut(value)
            )
            self.keypad_group_shortcuts.append(shortcut)
        layout.addWidget(table, 1)
        return page, table

    def open_verification_dialog(self) -> None:
        if not hasattr(self, "verification_dialog"):
            dialog = QDialog(self)
            dialog.setWindowTitle("原图核对")
            dialog.resize(920, 680)
            dialog.setModal(False)
            self.verification_dialog = dialog
            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(12, 12, 12, 12)
            layout.setSpacing(8)

            header = QHBoxLayout()
            self.verification_position = QLabel("暂无原图")
            self.verification_position.setAlignment(Qt.AlignmentFlag.AlignCenter)
            header.addWidget(self.verification_position, 1)
            layout.addLayout(header)

            self.verification_viewer = PixmapScrollViewer()
            self.verification_viewer.setMinimumSize(600, 420)
            layout.addWidget(self.verification_viewer, 1)

            tools = QHBoxLayout()
            self.verification_source_name = muted_label("尚未选择表格内容")
            self.verification_source_name.setWordWrap(True)
            tools.addWidget(self.verification_source_name, 1)
            for text_value, handler in (
                ("－", lambda: self.verification_viewer.zoom_by(1 / 1.2)),
                ("＋", lambda: self.verification_viewer.zoom_by(1.2)),
                ("100%", self.verification_viewer.show_actual),
                ("适应窗口", self.verification_viewer.show_fit),
            ):
                button = QPushButton(text_value)
                button.clicked.connect(handler)
                tools.addWidget(button)
            layout.addLayout(tools)

            line_row = QHBoxLayout()
            line_row.setSpacing(10)
            font_config = self.repository.get("font_config", {}) or {}
            shared_size = int(font_config.get("font_size", 11) or 11)
            line_size = max(18, shared_size + 6)

            line_box = QFrame()
            line_box.setStyleSheet(
                "QFrame {background:#FFFFFF;border:1px solid #D1D5DB;border-radius:8px;}"
                "QLabel {border:0;background:transparent;font-weight:700;color:#374151;}"
            )
            line_box_layout = QHBoxLayout(line_box)
            line_box_layout.setContentsMargins(12, 6, 12, 6)
            line_box_layout.setSpacing(6)
            self.verification_line_prefix = QLabel("当前行：")
            self.verification_line_prefix.setStyleSheet(
                f"border:0;background:transparent;font-size:{max(14, shared_size + 2)}px;font-weight:700;color:#374151;"
            )
            line_box_layout.addWidget(self.verification_line_prefix)

            self.verification_line = QLineEdit()
            self.verification_line.setPlaceholderText("—")
            self.verification_line.setEnabled(False)
            self.verification_line.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
            self.verification_line.setToolTip("点击可直接修改当前行名称；按 Enter 或点击画面完成编辑")
            self.verification_line.setStyleSheet(
                "QLineEdit {border:1px solid transparent;border-radius:6px;background:transparent;"
                f"padding:4px 8px;color:#111827;font-size:{line_size}px;font-weight:700;}}"
                "QLineEdit:focus {border:1px solid #F4C400;background:#FFFDF5;}"
            )
            self.verification_line.textEdited.connect(self._verification_label_edited)
            self.verification_line.returnPressed.connect(self._finish_verification_line_edit)
            line_box_layout.addWidget(self.verification_line, 1)
            line_row.addWidget(line_box, 1)

            group_box = QFrame()
            group_box.setStyleSheet(
                "QFrame {background:#FFFFFF;border:1px solid #D1D5DB;border-radius:8px;}"
                "QLabel {border:0;background:transparent;font-weight:700;color:#374151;}"
            )
            group_box_layout = QHBoxLayout(group_box)
            group_box_layout.setContentsMargins(12, 6, 12, 6)
            group_box_layout.setSpacing(8)
            self.verification_group_label = QLabel("分组：")
            self.verification_group_label.setStyleSheet(
                f"border:0;background:transparent;font-size:{max(14, shared_size + 2)}px;font-weight:700;color:#374151;"
            )
            group_box_layout.addWidget(self.verification_group_label)
            self.verification_group_combo = QComboBox()
            self.verification_group_combo.addItems(list("ABCD"))
            self.verification_group_combo.setToolTip("快捷键：1/-→C组  2→A组  3→B组  0/+→D组")
            self.verification_group_combo.setMinimumWidth(84)
            self.verification_group_combo.setMinimumHeight(36)
            self.verification_group_combo.setEnabled(False)
            self.verification_group_combo.setStyleSheet(
                f"QComboBox {{font-size:{max(14, shared_size + 2)}px;font-weight:700;padding:0 10px;}}"
            )
            self.verification_group_combo.currentTextChanged.connect(
                self._verification_group_changed
            )
            group_box_layout.addWidget(self.verification_group_combo)
            line_row.addWidget(group_box)
            layout.addLayout(line_row)
            footer = QHBoxLayout()
            self.verification_add_button = QPushButton("添加条目")
            self.verification_add_button.setToolTip("在当前条目附近新增一条记录（快捷键：Insert）")
            self.verification_add_button.clicked.connect(self.add_row)
            self.verification_delete_button = QPushButton("删除当前条目")
            self.verification_delete_button.setToolTip("删除当前选中的记录（快捷键：Delete）")
            self.verification_delete_button.setStyleSheet(
                "QPushButton {color:#B42318;background:#FFF5F5;border:1px solid #F4B8B5;border-radius:8px;padding:0 14px;min-height:34px;font-weight:600;}"
                "QPushButton:hover {background:#FFE8E8;border-color:#E89893;}"
                "QPushButton:disabled {color:#A9ADB4;background:#F4F5F6;border-color:#ECEEF1;}"
            )
            self.verification_delete_button.clicked.connect(self.delete_rows)
            footer.addWidget(self.verification_add_button)
            footer.addWidget(self.verification_delete_button)

            self.verification_notice_label = QLabel("")
            self.verification_notice_label.setVisible(False)
            self.verification_notice_timer = QTimer(dialog)
            self.verification_notice_timer.setSingleShot(True)
            self.verification_notice_timer.timeout.connect(
                lambda: self.verification_notice_label.setVisible(False)
            )
            footer.addWidget(self.verification_notice_label, 1)
            footer.addStretch()
            close = QPushButton("关闭")
            close.clicked.connect(dialog.close)
            footer.addWidget(close)
            layout.addLayout(footer)

        self.verification_dialog.show()
        self.verification_dialog.raise_()
        self.verification_dialog.activateWindow()
        if self.rows and not 0 <= self.table.currentRow() < len(self.rows):
            self.table.selectRow(0)
            self.table.setCurrentCell(0, self.LABEL_COLUMN)
        self._sync_verification_from_table()
        if not self.rows:
            paths = self._verification_paths()
            if paths:
                self._show_verification_path(paths[0])

    def _verification_paths(self) -> list[str]:
        candidates = [str(result.get("path", "") or "") for result in self.results]
        candidates.extend(str(row.get("_source_path", "") or "") for row in self.rows)
        candidates.extend(self.paths)
        paths: list[str] = []
        seen: set[str] = set()
        for path in candidates:
            if not path:
                continue
            key = os.path.normcase(os.path.abspath(path))
            if key in seen:
                continue
            seen.add(key)
            if not Path(path).is_file() and not self._find_verification_base64(path):
                continue
            paths.append(path)
        return paths

    def _show_verification_path(self, path: str, row: dict[str, Any] | None = None) -> None:
        if not path or not Path(path).is_file():
            fallback_id = path or str(
                (row or {}).get("_source_hash", "")
                or (row or {}).get("_source_file", "")
                or "cached"
            )
            normalized = (
                os.path.normcase(os.path.abspath(path))
                if path else fallback_id
            )
            current_normalized = (
                os.path.normcase(os.path.abspath(self.verification_path))
                if self.verification_path and path
                else self.verification_path
            )
            ok = True
            if current_normalized != normalized or self.verification_viewer.source.isNull():
                # 仅在当前未加载该缓存图时才查找并解码 base64
                encoded = self._find_verification_base64(path, row)
                if encoded:
                    ok, _err = self.verification_viewer.load_base64_image(encoded)
                else:
                    ok = False
            if ok and not self.verification_viewer.source.isNull():
                self.verification_path = path or fallback_id
                self.verification_position.setText("缓存图（原图已移动）")
                source_name = (
                    Path(path).name
                    if path else str((row or {}).get("_source_file", "") or "未知文件")
                )
                self.verification_source_name.setText(source_name)
                self._sync_verification_row_widgets(row)
                rect = row.get("_source_rect") if row is not None else None
                if not isinstance(rect, QRect) and row is not None:
                    rect = self._estimated_text_rect(row, self.verification_viewer.source.width())
                    row["_source_rect"] = rect
                self.verification_viewer.set_highlight(rect if isinstance(rect, QRect) else None)
                return
            self.verification_path = ""
            self.verification_viewer.set_pixmap(QPixmap())
            self.verification_position.setText("无可用原图")
            self.verification_source_name.setText("该内容没有关联的本地图片")
            self._sync_verification_row_widgets(row)
            return

        normalized = os.path.normcase(os.path.abspath(path))
        current_normalized = (
            os.path.normcase(os.path.abspath(self.verification_path))
            if self.verification_path and Path(self.verification_path).is_file() else ""
        )
        if current_normalized != normalized or self.verification_viewer.source.isNull():
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()
            pixmap = QPixmap.fromImage(image) if not image.isNull() else QPixmap()
            self.verification_viewer.set_pixmap(pixmap)
            self.verification_path = path if not pixmap.isNull() else ""
            paths = self._verification_paths()
            index = next(
                (i for i, item in enumerate(paths)
                 if os.path.normcase(os.path.abspath(item)) == normalized),
                0,
            )
            self.verification_position.setText(f"第 {index + 1}/{max(1, len(paths))} 张")
            self.verification_source_name.setText(Path(path).name)
        rect = row.get("_source_rect") if row is not None else None
        if not isinstance(rect, QRect) and row is not None:
            rect = self._estimated_text_rect(row, self.verification_viewer.source.width())
            row["_source_rect"] = rect
        self.verification_viewer.set_highlight(rect if isinstance(rect, QRect) else None)
        self._sync_verification_row_widgets(row)

    def _find_verification_base64(
        self, path: str, row: dict[str, Any] | None = None
    ) -> str:
        """通过路径、image_hash 或文件名在 OCR 缓存与拼接缓存中查找对应的 base64 图片数据。"""
        if not getattr(self.repository.image_store, "images", None):
            self.repository.image_store.load()
        cache = self.repository.get("ocr_cache", {}) or {}
        target = os.path.normcase(os.path.abspath(path)) if path else ""

        # 收集候选 image_hash 和文件名
        digest = str((row or {}).get("_source_hash", "") or "")
        source_file = str((row or {}).get("_source_file", "") or "")
        if not source_file and path:
            source_file = Path(path).name
        source_index = int((row or {}).get("_source_index", -1))
        if not digest and 0 <= source_index < len(self.results):
            digest = str(self.results[source_index].get("image_hash", "") or "")
        if not digest and target:
            for result in self.results:
                result_path = str(result.get("path", "") or "")
                if result_path and os.path.normcase(os.path.abspath(result_path)) == target:
                    digest = str(result.get("image_hash", "") or "")
                    if digest:
                        break

        # 1. 优先通过路径或 image_hash 精确匹配 OCR 缓存
        for cache_key, value in cache.items():
            if not isinstance(value, dict):
                continue
            cached_path = str(value.get("path", "") or "")
            path_match = bool(
                target and cached_path
                and os.path.normcase(os.path.abspath(cached_path)) == target
            )
            hash_match = bool(digest and str(value.get("hash", "") or "") == digest)
            if path_match or hash_match:
                image_key = self.repository.ocr_image_key(str(cache_key))
                encoded = self.repository.image_data(image_key)
                if encoded:
                    return encoded

        # 2. 检查拼接/裁剪/截图缓存
        if path:
            merge_key = self.repository.merge_image_key(path)
            encoded = self.repository.image_data(merge_key)
            if encoded:
                return encoded

        # 3. 兜底按文件名匹配 OCR 缓存
        if source_file:
            for cache_key, value in cache.items():
                if not isinstance(value, dict):
                    continue
                if str(value.get("file", "") or "") == source_file:
                    image_key = self.repository.ocr_image_key(str(cache_key))
                    encoded = self.repository.image_data(image_key)
                    if encoded:
                        return encoded
        return ""

    def _current_verification_row_index(self) -> int:
        row_index = self.table.currentRow()
        selected = self._selected_rows()
        if selected and row_index not in selected:
            row_index = selected[-1]
        return row_index if 0 <= row_index < len(self.rows) else -1

    def _sync_verification_row_widgets(self, row: dict[str, Any] | None) -> None:
        if hasattr(self, "verification_line"):
            self._verification_edit_snapshot_row_id = None
            self.verification_line.blockSignals(True)
            if row is not None:
                label_text = str(row.get("label", ""))
                if self.verification_line.text() != label_text:
                    self.verification_line.setText(label_text)
                self.verification_line.setEnabled(True)
            else:
                self.verification_line.clear()
                self.verification_line.setEnabled(False)
            self.verification_line.blockSignals(False)
        if hasattr(self, "verification_group_combo"):
            self.verification_group_combo.blockSignals(True)
            if row is not None:
                group = str(row.get("group", "B"))
                self.verification_group_combo.setCurrentText(
                    group if group in "ABCD" else "B"
                )
                self.verification_group_combo.setEnabled(True)
            else:
                self.verification_group_combo.setCurrentText("B")
                self.verification_group_combo.setEnabled(False)
            self.verification_group_combo.blockSignals(False)
        if hasattr(self, "verification_delete_button"):
            self.verification_delete_button.setEnabled(row is not None)

    def _verification_label_edited(self, new_label: str) -> None:
        row_index = self._current_verification_row_index()
        if not 0 <= row_index < len(self.rows):
            return
        row = self.rows[row_index]
        if str(row.get("label", "")) == new_label:
            return
        if getattr(self, "_verification_edit_snapshot_row_id", None) != id(row):
            self._snapshot(redraw_plot=False)
            self._verification_edit_snapshot_row_id = id(row)
        row["label"] = new_label
        self.table.blockSignals(True)
        self._update_table_row(row_index, row)
        self.table.blockSignals(False)
        self.table.viewport().update()
        if row.get("_source_path") and not row.get("_source_box_exact", False):
            source_path = str(row["_source_path"])
            image_width = (
                QImageReader(source_path).size().width()
                if Path(source_path).is_file()
                else self.verification_viewer.source.width()
            )
            row["_source_rect"] = self._estimated_text_rect(row, image_width)
            self.verification_viewer.set_highlight(row["_source_rect"])
        self._update_report()

    def _finish_verification_line_edit(self) -> None:
        if hasattr(self, "verification_line"):
            self.verification_line.clearFocus()
        if hasattr(self, "verification_viewer"):
            self.verification_viewer.setFocus()

    def _show_verification_notice(
        self, state: str, text: str, duration: int = 2200
    ) -> None:
        if not hasattr(self, "verification_notice_label"):
            return
        styles = {
            "success": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
            "done": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
            "warning": ("#FFF7E6", "#A35B00", "#F3D19C", "⚠"),
            "info": ("#EFF6FF", "#245FA8", "#BFDBFE", "ℹ"),
            "error": ("#FFF1F1", "#B42318", "#F4B8B5", "✕"),
        }
        background, foreground, border, icon = styles.get(state, styles["info"])
        self.verification_notice_timer.stop()
        self.verification_notice_label.setText(f" {icon}  {text} ")
        self.verification_notice_label.setStyleSheet(
            f"background:{background};color:{foreground};border:1px solid {border};"
            "border-radius:6px;padding:4px 10px;font-weight:700;"
        )
        self.verification_notice_label.setVisible(True)
        self.verification_notice_timer.start(max(1000, int(duration)))

    def _verification_group_changed(self, group: str) -> None:
        if group not in "ABCD":
            return
        row_index = self._current_verification_row_index()
        if row_index < 0:
            return
        self._group_combo_changed(row_index, group)

    def _sync_verification_from_table(self) -> None:
        if (
            not hasattr(self, "verification_dialog")
            or not self.verification_dialog.isVisible()
        ):
            return
        row_index = self._current_verification_row_index()
        if row_index < 0:
            self._sync_verification_row_widgets(None)
            return
        row = self.rows[row_index]
        self._show_verification_path(str(row.get("_source_path", "") or ""), row)

    def _verification_image_double_clicked(self, display_point: QPoint) -> None:
        source = self.verification_viewer.source
        label_pixmap = self.verification_viewer.label.pixmap()
        if source.isNull() or label_pixmap.isNull() or not self.verification_path:
            return
        source_point = QPoint(
            round(display_point.x() * source.width() / max(1, label_pixmap.width())),
            round(display_point.y() * source.height() / max(1, label_pixmap.height())),
        )
        target_path = os.path.normcase(os.path.abspath(self.verification_path))
        candidates: list[tuple[int, QRect]] = []
        for index, row in enumerate(self.rows):
            path = str(row.get("_source_path", "") or "")
            if not path or os.path.normcase(os.path.abspath(path)) != target_path:
                continue
            rect = row.get("_source_rect")
            if not isinstance(rect, QRect):
                rect = self._estimated_text_rect(row, source.width())
            candidates.append((index, rect))
        if not candidates:
            return
        containing = [item for item in candidates if item[1].contains(source_point)]
        pool = containing or candidates
        row_index, _rect = min(
            pool,
            key=lambda item: (
                item[1].center().x() - source_point.x()
            ) ** 2 + (
                item[1].center().y() - source_point.y()
            ) ** 2,
        )
        self.table.selectRow(row_index)
        self.table.setCurrentCell(row_index, self.LABEL_COLUMN)
        item = self.table.item(row_index, self.LABEL_COLUMN)
        if item is not None:
            self.table.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)

    def _build_report_page(self) -> tuple[QWidget, QTextEdit]:
        page = QWidget()
        layout = QVBoxLayout(page)
        first_row = QHBoxLayout()
        first_row.setAlignment(Qt.AlignmentFlag.AlignTop)
        first_row.addWidget(section_label("文本报告"))
        first_row.addStretch()
        replace = QPushButton("执行替换")
        replace.clicked.connect(self.apply_report_replacements)
        replace_settings = QPushButton("替换设置")
        replace_settings.clicked.connect(self.edit_report_replacements)
        convert = QToolButton()
        convert.setText("繁→简")
        convert.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        convert_menu = QMenu(self)
        convert_menu.addAction("简→繁", lambda: self.convert_report("s2t"))
        convert.setMenu(convert_menu)
        convert.clicked.connect(lambda: self.convert_report("t2s"))
        export = QToolButton()
        export.setText("导出 Excel")
        export.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        export_menu = QMenu(self)
        export_menu.addAction("导出 TXT", self.export_txt)
        export.setMenu(export_menu)
        export.clicked.connect(self.export_report_excel)
        history = QPushButton("导出历史")
        history.clicked.connect(self.show_export_history)
        self.separator_button = QPushButton("")
        self.separator_button.clicked.connect(self.toggle_report_separator)
        self.report_format_button = QPushButton("")
        self.report_format_button.clicked.connect(self.toggle_report_format)
        first_row.addWidget(replace)
        first_row.addWidget(replace_settings)
        first_row.addWidget(convert)
        first_row.addWidget(export)
        first_row.addWidget(history)
        first_row.addWidget(self.separator_button)
        first_row.addWidget(self.report_format_button)
        layout.addLayout(first_row)

        font_config = self.repository.get("font_config", {}) or {}
        initial_size = max(8, min(30, int(font_config.get("font_size", 11) or 11)))
        report_font = QFont("Microsoft YaHei UI", initial_size, QFont.Weight.Bold)
        editor = ResizableTableTextEdit()
        editor.set_column_widths(self._grouped_report_col_widths())
        editor.columnWidthsChanged.connect(self._save_grouped_report_col_widths)
        editor.moveBGroupRequested.connect(self.move_b_group_from_report)
        editor.setPlaceholderText("识别完成后将在这里生成报告")
        editor.setUndoRedoEnabled(True)
        editor.document().setDocumentMargin(4)
        editor.setFont(report_font)
        editor.document().setDefaultFont(report_font)
        editor.setStyleSheet(
            f"QTextEdit {{font-size:{initial_size}pt;font-weight:bold;}}"
        )
        layout.addWidget(editor)
        self._report_config_state: tuple[str, str] | None = None
        self._sync_report_controls()
        return page, editor

    def _build_excel_preview_page(self) -> tuple[QWidget, QTableWidget]:
        page = QWidget()
        layout = QVBoxLayout(page)
        header = QHBoxLayout()
        header.addWidget(section_label("Excel 分组表格预览"))
        header.addStretch()
        refresh = QPushButton("刷新预览")
        refresh.clicked.connect(self._refresh_excel_preview)
        header.addWidget(refresh)
        layout.addLayout(header)
        layout.addWidget(muted_label("预览内容与分组 Excel 导出一致，仅供核对，不会修改文本报告。"))
        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels(["辈分", "t1(A组)", "t2(C组)", "t3(B组)", "d(D组)"])
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(False)
        table.setWordWrap(True)
        table.setShowGrid(True)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.verticalHeader().setMinimumSectionSize(28)
        table_header = table.horizontalHeader()
        table_header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        table_header.setStretchLastSection(False)
        table_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        table_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        for column in (2, 3, 4):
            table_header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 54)
        table.setColumnWidth(1, 96)
        layout.addWidget(table, 1)
        return page, table

    def _switch_step(self, index: int) -> None:
        if index == 1 and getattr(self, "_table_dirty", False):
            self._sync_table_only()
        self.result_stack.setCurrentIndex(index)
        if index == 3:
            self._refresh_excel_preview()

    def _refresh_excel_preview(self) -> None:
        if not hasattr(self, "excel_preview_table"):
            return
        table = self.excel_preview_table
        entries = self._parse_report_entries()
        grouped_rows = self._grouped_excel_rows(entries)
        table.setRowCount(len(grouped_rows))
        for row_index, row in enumerate(grouped_rows):
            for column, key in enumerate(("辈分", "t1(A组)", "t2(C组)", "t3(B组)", "d(D组)")):
                value = str(row.get(key, ""))
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                table.setItem(row_index, column, item)
        table.resizeRowsToContents()
        QTimer.singleShot(0, table.resizeRowsToContents)

    def _show_top_notice(self, state: str, text: str, duration: int = 4200,
                         undo_available: bool = False) -> None:
        styles = {
            "success": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
            "done": ("#ECFDF5", "#137A4A", "#A7E8CC", "✓"),
            "warning": ("#FFF7E6", "#A35B00", "#F3D19C", "⚠"),
            "info": ("#EFF6FF", "#245FA8", "#BFDBFE", "ℹ"),
            "error": ("#FFF1F1", "#B42318", "#F4B8B5", "✕"),
        }
        self._show_verification_notice(state, text, duration)
        background, foreground, border, icon = styles.get(state, styles["info"])
        self.notice_timer.stop()
        self.notice_animation.stop()
        self.notice_opacity.setOpacity(1.0)
        self.top_notice.setText(f"  {icon}  {text}")
        self.top_notice.setStyleSheet(
            f"background:transparent;color:{foreground};border:0;"
            "padding:7px 12px;font-weight:600;"
        )
        self.top_notice_bar.setStyleSheet(
            f"QFrame {{background:{background};border:1px solid {border};border-radius:8px;}}"
            f"QPushButton {{color:{foreground};background:#FFFFFF;border:1px solid {border};"
            "border-radius:6px;padding:0 12px;min-height:28px;font-weight:600;}"
        )
        self.notice_undo_button.setVisible(bool(undo_available))
        self.top_notice_bar.show()
        self.top_notice_bar.adjustSize()
        self.top_notice_bar.raise_()
        parent = self.top_notice_bar.parentWidget()
        positioner = getattr(parent, "_position_notice_toast", None)
        if callable(positioner):
            positioner()
            QTimer.singleShot(0, positioner)
        self.notice_timer.start(max(1000, int(duration)))

    def _fade_top_notice(self) -> None:
        if not self.top_notice_bar.isVisible():
            return
        self.notice_animation.stop()
        self.notice_animation.setStartValue(self.notice_opacity.opacity())
        self.notice_animation.setEndValue(0.0)
        self.notice_animation.start()

    def _curve_mode_changed(self, checked: bool) -> None:
        if checked:
            self._show_top_notice(
                "info", "曲线模式已开启：按住左键横向拖动绘制分割曲线，右键可删除，Esc 取消绘制。", 5000
            )
        elif hasattr(self, "top_notice"):
            self._show_top_notice("info", "已切换为直线模式：左键添加水平分割线，右键删除分割线。", 2800)

    def _plot_status_requested(self, state: str, text: str) -> None:
        self.statusChanged.emit(state, text)
        if text.startswith(("直线添加成功", "曲线添加成功")):
            self._show_top_notice("success", text, 2200)
        elif state == "warning":
            self._show_top_notice("warning", text, 2600)

    def cancel_curve_drawing(self) -> None:
        if hasattr(self, "plot") and self.plot.cancel_curve_drawing():
            self._show_top_notice("info", "已取消当前未完成的曲线绘制，已有分类不受影响。", 2800)
            self.statusChanged.emit("done", "已取消当前曲线绘制")

    def clear_divider_classification(self) -> None:
        line_count = len(self.plot.thresholds)
        curve_count = len(self.plot.curves)
        if not line_count and not curve_count:
            self._show_top_notice("info", "当前没有可清理的直线或曲线分割线。", 2600)
            return
        self._snapshot()
        self.plot._divider_change_timer.stop()
        self.plot._pending_previous = None
        self.plot.thresholds.clear()
        self.plot.curves.clear()
        for row in self.rows:
            row["category_key"] = "数据区"
        self._apply_classification_rules()
        self._populate_results()
        message = f"已清理 {line_count} 条直线和 {curve_count} 条曲线分割线。"
        self._show_top_notice("success", message, 3200)
        self.statusChanged.emit("done", message.rstrip("。"))

    def refresh(self) -> None:
        self.repository.reload()
        self._refresh_key_states()
        self._sync_report_controls(regenerate_on_change=True)
        font_config = self.repository.get("font_config", {}) or {}
        self._apply_shared_font_size(
            int(font_config.get("font_size", 11) or 11), persist=False
        )

    def select_mode(self, mode: str) -> None:
        self.mode = mode
        self._refresh_key_states()

    def _mode_status_for_paths(self, mode: str) -> tuple[int, list[str]]:
        reasons: list[str] = []
        allowed = 0
        for path in self.paths:
            ok, reason = self.repository.mode_allowed_for_image(path, mode)
            if ok:
                allowed += 1
            else:
                reasons.append(f"{Path(path).name}：{reason}")
        return allowed, reasons

    def _recommended_mode(self) -> str:
        for mode in ("accurate", "general", "basic"):
            if not key_available(mode):
                continue
            allowed, _reasons = self._mode_status_for_paths(mode)
            if not self.paths or allowed == len(self.paths):
                return mode
        return ""

    def _range_text(self, mode: str) -> str:
        limits = self.repository.limits()
        return (
            f"{MODE_NAMES[mode]}：宽 {limits[f'{mode}_min_width']}~{limits[f'{mode}_max_width']}，"
            f"高 {limits[f'{mode}_min_height']}~{limits[f'{mode}_max_height']}"
        )

    def _refresh_key_states(self) -> None:
        for mode, button in self.mode_buttons.items():
            has_key = key_available(mode)
            allowed, reasons = self._mode_status_for_paths(mode)
            size_ok = not self.paths or allowed == len(self.paths)
            button.setEnabled(has_key and size_ok)
            if not has_key:
                button.setToolTip(f"{MODE_NAMES[mode]}密钥未配置")
            elif not size_ok:
                button.setToolTip("\n".join(reasons[:4]))
            else:
                button.setToolTip(self._range_text(mode))
        if not key_available(self.mode):
            available = next((m for m in MODE_NAMES if key_available(m)), None)
            if available:
                self.mode = available
                self.mode_buttons[available].setChecked(True)
        current_enabled = self.mode_buttons[self.mode].isEnabled()
        self.start_button.setEnabled(bool(self.paths) and current_enabled)
        self._update_hint()

    def choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择图片", "", "图片 (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)"
        )
        if paths:
            self.import_files(paths)

    def import_files(self, paths: list[str]) -> None:
        """Import one image directly, or merge multiple images before OCR."""
        valid_paths = [str(Path(path)) for path in paths if Path(path).is_file()]
        valid_paths = list(dict.fromkeys(valid_paths))
        if not valid_paths:
            return
        if len(valid_paths) == 1:
            self.set_files(valid_paths)
            return
        try:
            images: list[QPixmap] = []
            for path in valid_paths:
                reader = QImageReader(path)
                reader.setAutoTransform(True)
                image = reader.read()
                if image.isNull():
                    raise OSError(f"无法读取图片：{path}\n{reader.errorString()}")
                images.append(QPixmap.fromImage(image))
            preview = MergePreviewDialog(
                self.repository,
                images,
                "file",
                valid_paths,
                self.mode,
                False,
                self,
            )
            if preview.exec() == QDialog.DialogCode.Accepted and preview.output_path:
                self.mode = preview.selected_mode
                self.mode_buttons[self.mode].setChecked(True)
                self.set_files([preview.output_path])
                self._show_file_toast(preview.output_path, "图片拼接成功")
                self.statusChanged.emit(
                    "done",
                    f"{len(valid_paths)} 张图片已拼接并导入 · "
                    f"{preview.merged.width()}×{preview.merged.height()}",
                )
        except Exception as exc:
            QMessageBox.critical(self, "导入失败", str(exc))

    def set_files(self, paths: list[str]) -> None:
        self.paths = [str(Path(path)) for path in paths if Path(path).is_file()]
        self.drop_zone.label.setText(
            f"已选择 {len(self.paths)} 张图片\n{Path(self.paths[0]).name}" if self.paths else "拖拽图片到此处\n或点击选择图片"
        )
        if self.paths and hasattr(self, "verification_viewer"):
            self._show_verification_path(self.paths[0])
        self._refresh_key_states()

    def clear_files(self) -> None:
        self.paths.clear()
        self.results.clear()
        self.rows.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.parsed_snapshot = {}
        self.plot.thresholds.clear()
        self.plot.curves.clear()
        self.drop_zone.label.setText("拖拽图片到此处\n或点击选择图片")
        self.hint.setText("请选择图片后开始识别")
        self.plot.draw_rows([])
        self.table.setRowCount(0)
        self._table_dirty = False
        self.report.clear()
        self.verification_path = ""
        if hasattr(self, "verification_viewer"):
            self.verification_viewer.set_pixmap(QPixmap())
            self.verification_position.setText("暂无原图")
            self.verification_source_name.setText("尚未选择表格内容")
            self._sync_verification_row_widgets(None)
        self._refresh_key_states()

    def _update_hint(self) -> None:
        if not self.paths:
            self.hint.setText("请选择图片后开始识别")
            return
        allowed, reasons = self._mode_status_for_paths(self.mode)
        available_modes = []
        for mode in MODE_NAMES:
            count, _ = self._mode_status_for_paths(mode)
            if key_available(mode) and count == len(self.paths):
                available_modes.append(MODE_NAMES[mode])
        recommended = self._recommended_mode()
        current_text = (
            f"当前：{MODE_NAMES[self.mode]}，{allowed}/{len(self.paths)} 张符合规则"
            if allowed == len(self.paths) else
            f"当前模式不可用：{reasons[0] if reasons else '尺寸不符合规则'}"
        )
        recommendation = f"推荐：{MODE_NAMES[recommended]}" if recommended else "建议先裁剪或调整图片尺寸"
        available_text = "、".join(available_modes) if available_modes else "无"
        self.hint.setText(f"{current_text}\n{recommendation}；可用：{available_text}")

    def start_ocr(self) -> None:
        if not self.paths:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        if not key_available(self.mode):
            QMessageBox.warning(self, "密钥未配置", f"尚未配置{MODE_NAMES[self.mode]}密钥")
            return
        allowed, reasons = self._mode_status_for_paths(self.mode)
        if allowed != len(self.paths):
            detail = "\n".join(reasons[:5])
            QMessageBox.warning(
                self, "当前识别质量不可用",
                f"有 {len(self.paths) - allowed} 张图片不符合{MODE_NAMES[self.mode]}尺寸规则。\n\n{detail}"
            )
            return
        self.start_button.setEnabled(False)
        self.statusChanged.emit("running", "识别中…")
        worker = OCRWorker(self.repository, self.paths, self.mode)
        worker.signals.progress.connect(lambda text: self.statusChanged.emit("running", text))
        worker.signals.failed.connect(self._ocr_failed)
        worker.signals.completed.connect(self._ocr_completed)
        self.thread_pool.start(worker)

    def _ocr_failed(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.statusChanged.emit("error", "识别失败")
        QMessageBox.critical(self, "识别失败", message)

    def _ocr_completed(self, results: list) -> None:
        self.results = results
        self.rows = self._rows_with_sources(results)
        for row in self.rows:
            row["group"] = self._group_for_label(row["label"])
            row["category_key"] = "数据区"
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.plot.thresholds.clear()
        self.plot.curves.clear()
        self._apply_classification_rules()
        self.parsed_snapshot = self._capture_classifier_state()
        self.repository.set("book_name", self.book_name.text().strip())
        self.repository.save_history_and_stats(
            self.mode, results, self.book_name.text().strip(), self.book_page.value()
        )
        for result in results:
            mark_merge_recognized(self.repository, str(result.get("path", "")), self.mode)
        self.book_page.setValue(int(self.repository.get("book_page", self.book_page.value())))
        self._populate_results()
        if self.rows:
            self.table.selectRow(0)
            self.table.setCurrentCell(0, self.LABEL_COLUMN)
        self.start_button.setEnabled(True)
        failures = sum(bool(r.get("error") or r.get("skipped")) for r in results)
        self.statusChanged.emit("done", f"识别完成 · {len(self.rows)} 行")
        self.dataChanged.emit()
        if failures:
            self._show_top_notice("warning", f"识别完成：已识别 {len(self.rows)} 行，{failures} 张图片失败或被跳过。", 4200)
        else:
            self._show_top_notice("success", f"识别完成：共识别 {len(self.rows)} 行", 3200)

    @staticmethod
    def _estimated_text_rect(row: dict[str, Any], image_width: int = 0) -> QRect:
        """Use the saved OCR width, falling back to a legacy text estimate."""
        height = max(2, round(float(row.get("height", 0) or 0)))
        width = round(float(row.get("width", 0) or 0))
        if width <= 0:
            label = str(row.get("label", ""))
            units = sum(1.0 if ord(char) > 255 else .55 for char in label) or 1.0
            width = max(height, round(height * (units + .5)))
        left = max(0, round(float(row.get("x", 0) or 0)))
        top = max(0, round(float(row.get("y", 0) or 0)))
        if image_width > 0:
            width = min(width, max(2, image_width - left))
        return QRect(left, top, width, height)

    def _rows_with_sources(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for source_index, result in enumerate(results):
            source_path = str(result.get("path", "") or "")
            source_file = str(result.get("file", "") or "")
            source_hash = str(result.get("image_hash", "") or "")
            boxes = result.get("boxes", []) or []
            if not isinstance(boxes, (list, tuple)):
                boxes = []
            image_width = 0
            if source_path and Path(source_path).is_file():
                image_width = QImageReader(source_path).size().width()
            for source_line, line in enumerate(result.get("lines", []) or []):
                row = parse_line(line)
                box = boxes[source_line] if source_line < len(boxes) else None
                if isinstance(box, dict):
                    row["x"] = float(box.get("left", row.get("x", 0)) or 0)
                    row["y"] = float(box.get("top", row.get("y", 0)) or 0)
                    row["width"] = float(box.get("width", 0) or 0)
                    row["height"] = float(box.get("height", row.get("height", 0)) or 0)
                    row["_source_box_exact"] = row["width"] > 0 and row["height"] > 0
                row["_source_index"] = source_index
                row["_source_line"] = source_line
                row["_source_path"] = source_path
                row["_source_file"] = source_file
                row["_source_hash"] = source_hash
                row["_source_rect"] = (
                    self._estimated_text_rect(row, image_width)
                    if image_width > 0 or row.get("_source_box_exact")
                    else None
                )
                rows.append(row)
        return rows

    def load_text_for_parsing(
        self,
        text: str,
        source_name: str = "历史记录",
        source_results: list[dict[str, Any]] | None = None,
    ) -> int:
        """Load recognized text into the native plot/table/report workflow."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return 0
        self.results = copy.deepcopy(source_results) if source_results else [{
            "file": source_name, "path": "", "type": "history",
            "lines": lines, "count": len(lines), "cached": True,
        }]
        self.rows = self._rows_with_sources(self.results)
        for row in self.rows:
            row["group"] = self._group_for_label(row["label"])
            row["category_key"] = "数据区"
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.plot.thresholds.clear()
        self.plot.curves.clear()
        self._apply_classification_rules()
        self.parsed_snapshot = self._capture_classifier_state()
        self._populate_results()
        if self.rows:
            self.table.selectRow(0)
            self.table.setCurrentCell(0, self.LABEL_COLUMN)
        self._switch_step(0)
        self.step_buttons[0].setChecked(True)
        self.statusChanged.emit("done", f"已复制并解析 · {len(self.rows)} 行")
        return len(self.rows)

    def _apply_classification_rules(self, reorder: bool = True) -> None:
        """Apply unified straight-line + curve divider banding with dynamic 1–5 labels."""
        if not self.rows:
            return

        thresholds = sorted(float(value) for value in self.plot.thresholds)
        curves = [curve for curve in self.plot.curves if len(curve) >= 2]
        total_dividers = len(thresholds) + len(curves)

        sections: list[tuple[str, list[int]]] = []
        if total_dividers == 0:
            sections.append(("数据区", list(range(len(self.rows)))))
        elif not curves:
            # Pure straight-line mode keeps explicit Y-range tooltips.
            low = [i for i, r in enumerate(self.rows) if float(r.get("y", 0)) < thresholds[0]]
            if low:
                sections.append((f"低于 {thresholds[0]:g}", low))
            for lower, upper in zip(thresholds, thresholds[1:]):
                middle = [
                    i for i, r in enumerate(self.rows)
                    if lower <= float(r.get("y", 0)) < upper
                ]
                if middle:
                    sections.append((f"{lower:g} ~ {upper:g}", middle))
            high = [i for i, r in enumerate(self.rows) if float(r.get("y", 0)) >= thresholds[-1]]
            if high:
                sections.append((f"高于 {thresholds[-1]:g}", high))
        else:
            # Unified banding: count how many dividers (lines + curves) lie at or below each point.
            buckets: dict[int, list[int]] = {}
            for idx, row in enumerate(self.rows):
                px = float(row.get("x", 0) or 0)
                py = float(row.get("y", 0) or 0)
                band = sum(1 for t in thresholds if py >= t)
                band += sum(1 for c in curves if py >= evaluate_curve_y(c, px))
                buckets.setdefault(band, []).append(idx)
            for band in sorted(buckets):
                sections.append((f"分割区 {band + 1}", buckets[band]))

        numbered_sections: list[tuple[int, list[int]]] = []
        # Highest Y band always receives 5, stepping down to 4, 3, 2, 1.
        line_start = 6 - len(sections)
        for offset, (key, indices) in enumerate(sections):
            display_number = line_start + offset
            display = str(display_number)
            for index in indices:
                self.rows[index]["category"] = display
                self.rows[index]["category_key"] = key
            numbered_sections.append((display_number, indices))

        grouped_indices = [
            index
            for _number, indices in sorted(numbered_sections, key=lambda item: item[0])
            for index in indices
        ]
        if reorder and len(grouped_indices) == len(self.rows):
            self.rows = [self.rows[index] for index in grouped_indices]

    def _classifier_history_snapshot(self) -> dict[str, Any]:
        """Return the JSON-safe, editable portion of the current classifier state."""
        row_keys = (
            "label", "y", "x", "width", "height", "confidence", "group",
            "category", "category_key", "marked", "_source_index", "_source_line",
            "_source_path", "_source_file", "_source_hash", "_source_box_exact",
        )
        rows = []
        for row in self.rows:
            saved = {key: row[key] for key in row_keys if key in row}
            rows.append(saved)
        return {
            "rows": rows,
            "thresholds": [float(value) for value in self.plot.thresholds],
            "curves": [
                [[float(px), float(py)] for px, py in curve]
                for curve in self.plot.curves
            ],
        }

    def save_classifier_history(self, notify: bool = True) -> bool:
        if not self.rows:
            return False
        self.repository.save_classifier_history(
            self._classifier_history_snapshot(),
            self.book_name.text().strip(),
            self.book_page.value(),
        )
        if notify:
            self.statusChanged.emit("done", f"分类表已保存到历史 · {len(self.rows)} 条")
            self.dataChanged.emit()
        return True

    def show_classifier_history(self) -> None:
        ClassifierHistoryDialog(self.repository, self.restore_classifier_history, self).exec()

    def restore_classifier_history(self, record: dict[str, Any]) -> None:
        snapshot = record.get("snapshot", {})
        saved_rows = snapshot.get("rows", []) if isinstance(snapshot, dict) else []
        if not isinstance(saved_rows, list) or not saved_rows:
            QMessageBox.warning(self, "恢复失败", "该分类表历史记录没有可恢复的数据")
            return

        def number(value: Any, default: float = 0.0) -> float:
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

        rows: list[dict[str, Any]] = []
        for saved in saved_rows:
            if not isinstance(saved, dict):
                continue
            row = {
                "label": str(saved.get("label", "")),
                "y": number(saved.get("y")),
                "x": number(saved.get("x")),
                "width": number(saved.get("width")),
                "height": number(saved.get("height")),
                "confidence": number(saved.get("confidence")),
                "group": str(saved.get("group", "B")),
                "category": str(saved.get("category", "未分类")),
                "category_key": str(saved.get("category_key", "数据区")),
                "marked": bool(saved.get("marked", False)),
                "_source_index": int(number(saved.get("_source_index"))),
                "_source_line": int(number(saved.get("_source_line"))),
                "_source_path": str(saved.get("_source_path", "")),
                "_source_file": str(saved.get("_source_file", "")),
                "_source_hash": str(saved.get("_source_hash", "")),
                "_source_box_exact": bool(saved.get("_source_box_exact", False)),
            }
            image_width = (
                QImageReader(row["_source_path"]).size().width()
                if row["_source_path"] and Path(row["_source_path"]).is_file() else 0
            )
            row["_source_rect"] = self._estimated_text_rect(row, image_width)
            rows.append(row)
        if not rows:
            QMessageBox.warning(self, "恢复失败", "该分类表历史记录格式无效")
            return
        self.rows = rows
        self.results = []
        self.paths = list(dict.fromkeys(
            row["_source_path"] for row in rows if row["_source_path"]
        ))
        self.plot.thresholds = [
            number(value) for value in snapshot.get("thresholds", [])
            if isinstance(value, (int, float, str))
        ]
        restored_curves: list[list[tuple[float, float]]] = []
        for raw_curve in snapshot.get("curves", []) or []:
            if not isinstance(raw_curve, list):
                continue
            pts = [
                (number(pt[0]), number(pt[1]))
                for pt in raw_curve
                if isinstance(pt, (list, tuple)) and len(pt) >= 2
            ]
            if len(pts) >= 2:
                restored_curves.append(pts)
        self.plot.curves = restored_curves
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.book_name.setText(str(record.get("book_name", "")))
        self.book_page.setValue(max(1, int(number(record.get("page_no"), 1))))
        self.parsed_snapshot = self._capture_classifier_state()
        self._populate_results()
        self._switch_step(1)
        if self.rows:
            self.table.selectRow(0)
            self.table.setCurrentCell(0, self.LABEL_COLUMN)
        self.statusChanged.emit("done", f"已恢复分类表历史 · {len(self.rows)} 条")
        self._show_top_notice("success", f"已恢复分类表历史 · {len(self.rows)} 条", 2800)
        self.dataChanged.emit()

    def _capture_classifier_state(
        self,
        thresholds: list[float] | None = None,
        curves: list[list[tuple[float, float]]] | None = None,
        redraw_plot: bool = True,
    ) -> dict[str, Any]:
        return {
            "rows": copy.deepcopy(self.rows),
            "thresholds": list(self.plot.thresholds if thresholds is None else thresholds),
            "curves": copy.deepcopy(self.plot.curves if curves is None else curves),
            "category_colors": copy.deepcopy(self.category_colors),
            "_redraw_plot": bool(redraw_plot),
        }

    def _restore_classifier_state(self, state: dict[str, Any]) -> None:
        self.rows = copy.deepcopy(state.get("rows", []))
        self.plot.thresholds = list(state.get("thresholds", []))
        self.plot.curves = copy.deepcopy(state.get("curves", []))
        if "category_colors" in state:
            self.category_colors = copy.deepcopy(state["category_colors"])
            self.repository.set("qt_category_colors", self.category_colors)
        self._populate_results(redraw_plot=bool(state.get("_redraw_plot", True)))

    @classmethod
    def _classifier_table_font_style(cls, font_size: int) -> str:
        return (
            "QTableWidget {"
            f"font-size:{font_size}pt;"
            "font-weight:bold;"
            "selection-background-color:#FFE58A;"
            "}"
            "QTableWidget::item {"
            f"font-size:{font_size}pt;"
            "}"
            "QTableWidget::item:selected {"
            "background-color:#FFE58A;"
            "}"
            + cls._group_button_style(font_size)
        )

    @staticmethod
    def _group_button_style(font_size: int) -> str:
        return (
            "QComboBox#groupCell {"
            f"  font-size: {font_size}pt;"
            "  font-weight: bold;"
            "  background: #FFFFFF;"
            "  color: #17191C;"
            "  border: 1px solid #8FA9BC;"
            "  border-radius: 0;"
            "  padding: 0 27px 0 7px;"
            "}"
            "QComboBox#groupCell::drop-down {"
            "  subcontrol-origin: padding;"
            "  subcontrol-position: top right;"
            "  width: 23px;"
            "  background: #D8ECFA;"
            "  border-left: 1px solid #5F9FC8;"
            "}"
            "QComboBox#groupCell::drop-down:hover { background: #C7E4F8; }"
            "QComboBox#groupCell QAbstractItemView {"
            f"  font-size: {font_size}pt;"
            "  font-weight: normal;"
            "  color: #17191C;"
            "  background: #FFFFFF;"
            "  border: 1px solid #8A8A8A;"
            "  outline: 0;"
            "  padding: 0;"
            "  selection-background-color: #0078D7;"
            "  selection-color: #FFFFFF;"
            "}"
            "QComboBox#groupCell QAbstractItemView::item {"
            "  min-height: 24px;"
            "  padding: 0 0 0 6px;"
            "}"
        )

    def _create_group_button(self, row_index: int, group: str) -> GroupCellButton:
        button = GroupCellButton(group, row_index)
        button.setMinimumWidth(96)
        font_size = int(self.table.property("classifierFontSize") or 11)
        button.setFont(QFont("Microsoft YaHei UI", font_size, QFont.Weight.Bold))
        button.groupChanged.connect(self._group_combo_changed)
        button.rowClicked.connect(self._group_cell_clicked)
        return button

    def _group_cell_clicked(self, row_index: int, modifiers) -> None:
        """Select a table row without opening the group drop-down."""
        if not 0 <= row_index < self.table.rowCount():
            return
        selection = self.table.selectionModel()
        if selection is None:
            return
        index = self.table.model().index(row_index, self.GROUP_COLUMN)
        selection.setCurrentIndex(index, QItemSelectionModel.SelectionFlag.NoUpdate)
        if (
            modifiers & Qt.KeyboardModifier.ShiftModifier
            and self._selection_anchor_row is not None
        ):
            self._select_row_range(self._selection_anchor_row, row_index)
        else:
            flags = QItemSelectionModel.SelectionFlag.Rows
            if modifiers & Qt.KeyboardModifier.ControlModifier:
                flags |= QItemSelectionModel.SelectionFlag.Toggle
                if self._selection_anchor_row is None:
                    self._selection_anchor_row = row_index
            else:
                flags |= QItemSelectionModel.SelectionFlag.ClearAndSelect
                self._selection_anchor_row = row_index
            selection.select(index, flags)
        self.table.setFocus(Qt.FocusReason.MouseFocusReason)

    def _select_row_range(self, first_row: int, last_row: int) -> None:
        """Select every complete row between the saved anchor and target."""
        selection = self.table.selectionModel()
        if selection is None:
            return
        self.table.blockSignals(True)
        selection.clearSelection()
        flags = (
            QItemSelectionModel.SelectionFlag.Select
            | QItemSelectionModel.SelectionFlag.Rows
        )
        start, end = sorted((first_row, last_row))
        for row_index in range(start, end + 1):
            selection.select(self.table.model().index(row_index, self.LABEL_COLUMN), flags)
        self.table.blockSignals(False)
        self._sync_verification_from_table()

    def _activate_group_cell_for_record(self, clicked_index) -> None:
        """Make the selected row's group cell current after a normal cell click."""
        if not clicked_index.isValid() or clicked_index.column() == self.GROUP_COLUMN:
            return
        row_index = clicked_index.row()
        if not 0 <= row_index < self.table.rowCount():
            return
        selection = self.table.selectionModel()
        if selection is None:
            return
        modifiers = QApplication.keyboardModifiers()
        if (
            modifiers & Qt.KeyboardModifier.ShiftModifier
            and self._selection_anchor_row is not None
        ):
            self._select_row_range(self._selection_anchor_row, row_index)
        elif not (modifiers & Qt.KeyboardModifier.ControlModifier):
            self._selection_anchor_row = row_index
        elif self._selection_anchor_row is None:
            self._selection_anchor_row = row_index
        group_index = self.table.model().index(row_index, self.GROUP_COLUMN)
        selection.setCurrentIndex(
            group_index,
            QItemSelectionModel.SelectionFlag.NoUpdate,
        )
        self.table.setFocus(Qt.FocusReason.MouseFocusReason)

    def _group_combo_changed(self, row_index: int, group: str) -> None:
        if not 0 <= row_index < len(self.rows) or group not in "ABCD":
            return
        if str(self.rows[row_index].get("group", "")) == group:
            return
        self._snapshot(redraw_plot=False)
        selected_ids = {
            id(self.rows[index]) for index in self._selected_rows()
            if 0 <= index < len(self.rows)
        }
        self.rows[row_index]["group"] = group
        # Rebuild the report/table from the updated row model.  The grouped
        # report is a rich-text table, so updating only the combo-box cell can
        # leave its previous column layout visible until another refresh.
        self._populate_results(redraw_plot=False)
        selected_ids.add(id(self.rows[row_index]))
        self._select_rows(
            index for index, row in enumerate(self.rows) if id(row) in selected_ids
        )
        self._sync_verification_from_table()
        message = f"修改成功：第 {row_index + 1} 行已设为 {group} 组"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2000)

    def _table_row_token(self, row_index: int) -> int | None:
        item = self.table.item(row_index, self.LABEL_COLUMN)
        if item is None:
            return None
        value = item.data(Qt.ItemDataRole.UserRole)
        return int(value) if value is not None else None

    def _table_order_matches_rows(self) -> bool:
        if self.table.rowCount() != len(self.rows):
            return False
        return all(self._table_row_token(index) == id(row) for index, row in enumerate(self.rows))

    def _update_table_row(self, row_index: int, row: dict[str, Any], create: bool = False) -> None:
        values = [
            row.get("category", "未分类"), row["label"], row["y"], row["x"],
            row["height"], row["confidence"], row["group"],
        ]
        category_color = QColor(self.category_colors.get(str(row.get("category", "未分类")), ""))
        background = QColor("#FFF3B0") if row.get("marked", False) else (
            category_color.lighter(180) if category_color.isValid() else QColor()
        )
        confidence = float(row.get("confidence", 0) or 0)
        confidence_threshold = float(self.repository.get("conf_threshold", 0) or 0)
        low_confidence = confidence > 0 and confidence_threshold > 0 and confidence < confidence_threshold
        for column, value in enumerate(values):
            item = self.table.item(row_index, column)
            if create or item is None:
                item = QTableWidgetItem()
                self.table.setItem(row_index, column, item)
            item.setData(
                Qt.ItemDataRole.UserRole,
                id(row) if column == self.LABEL_COLUMN else None,
            )
            item.setText(str(value))
            item.setBackground(QBrush(QColor("#FFF4C2")) if low_confidence else (
                QBrush(background) if background.isValid() else QBrush()
            ))
            if column == self.LABEL_COLUMN:
                style = self._font_style_for_label(str(row.get("label", "")))
                if style:
                    item.setForeground(QColor(str(style.get("color", "#17191C"))))
                    font = QFont(
                        str(style.get("font_family", "Microsoft YaHei UI")),
                        int(style.get("font_size", 11) or 11),
                    )
                    font.setBold(str(style.get("font_weight", "normal")) == "bold")
                    item.setFont(font)
                else:
                    item.setFont(self.table.font())
                    if str(row.get("group", "")) == "C":
                        item.setForeground(QColor(GROUP_C_GREEN))
                    elif str(row.get("group", "")) == "D":
                        item.setForeground(QColor(GROUP_D_LIGHT_BLUE))
                    else:
                        item.setForeground(QColor("#17191C"))
            if column == self.CONFIDENCE_COLUMN:
                item.setText(f"● {confidence:g}" if low_confidence else str(value))
                item.setForeground(QColor("#C62828") if low_confidence else QColor("#17191C"))
            if column == self.CATEGORY_COLUMN:
                item.setToolTip(str(row.get("category_key", "数据区")))
            if column == self.GROUP_COLUMN:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        group_widget = self.table.cellWidget(row_index, self.GROUP_COLUMN)
        if not isinstance(group_widget, GroupCellButton) or create:
            self.table.setCellWidget(
                row_index, self.GROUP_COLUMN,
                self._create_group_button(row_index, str(row.get("group", "B"))),
            )
        else:
            group_widget._row = row_index
            group_widget.blockSignals(True)
            group_widget.setCurrentText(str(row.get("group", "B")))
            group_widget.blockSignals(False)

    def _refresh_table_after_row_change(self, changed_row_ids: set[int] | None = None) -> None:
        """Apply row insertions/removals without rebuilding every table widget."""
        old_ids = [self._table_row_token(index) for index in range(self.table.rowCount())]
        new_ids = [id(row) for row in self.rows]
        old_set = {value for value in old_ids if value is not None}
        new_set = set(new_ids)
        # A category recalculation may reorder the whole table; retain the
        # existing full-refresh path for that less common case.
        old_common = [value for value in old_ids if value in new_set]
        new_common = [value for value in new_ids if value in old_set]
        if old_common != new_common:
            self._populate_results(redraw_plot=False)
            return

        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        current_ids = list(old_ids)
        for row_index in range(len(current_ids) - 1, -1, -1):
            if current_ids[row_index] not in new_set:
                self.table.removeRow(row_index)
                current_ids.pop(row_index)
        for row_index, row in enumerate(self.rows):
            row_id = id(row)
            if row_index < len(current_ids) and current_ids[row_index] == row_id:
                if changed_row_ids is None or row_id in changed_row_ids:
                    self._update_table_row(row_index, row)
                continue
            if row_id in current_ids:
                self.table.blockSignals(False)
                self.table.setUpdatesEnabled(True)
                self._populate_results(redraw_plot=False)
                return
            self.table.insertRow(row_index)
            current_ids.insert(row_index, row_id)
            self._update_table_row(row_index, row, create=True)
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.table.viewport().update()
        self._update_report()

    def _sync_table_only(self) -> None:
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for row_index, row in enumerate(self.rows):
            self._update_table_row(row_index, row, create=False)
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.table.viewport().update()
        self._table_dirty = False
        self._sync_verification_from_table()

    def _populate_results(self, redraw_plot: bool = True) -> None:
        self._sync_table_only()
        if redraw_plot:
            self.plot.category_colors = dict(self.category_colors)
            self.plot.draw_rows(self.rows)
        self._update_report()

    def _sync_table_classifications(self) -> None:
        """Update category values/styles without recreating table cells or widgets."""
        if self.table.rowCount() != len(self.rows):
            self._populate_results(redraw_plot=False)
            return
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        confidence_threshold = float(self.repository.get("conf_threshold", 0) or 0)
        for row_index, row in enumerate(self.rows):
            category = str(row.get("category", "未分类"))
            category_item = self.table.item(row_index, self.CATEGORY_COLUMN)
            if category_item is not None:
                category_item.setText(category)
                category_item.setToolTip(str(row.get("category_key", "数据区")))
            category_color = QColor(self.category_colors.get(category, ""))
            background = QColor("#FFF3B0") if row.get("marked", False) else (
                category_color.lighter(180) if category_color.isValid() else QColor()
            )
            confidence = float(row.get("confidence", 0) or 0)
            low_confidence = (
                confidence > 0
                and confidence_threshold > 0
                and confidence < confidence_threshold
            )
            for column in range(self.table.columnCount()):
                item = self.table.item(row_index, column)
                if item is None:
                    continue
                if low_confidence:
                    item.setBackground(QBrush(QColor("#FFF4C2")))
                elif background.isValid():
                    item.setBackground(QBrush(background))
                else:
                    item.setBackground(QBrush())
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.table.viewport().update()

    def _sort_table_by_category(self) -> None:
        """Sort existing table rows by numeric category without rebuilding cells."""
        if self.table.rowCount() != len(self.rows):
            return
        rows_by_token: dict[int, dict[str, Any]] = {}
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        for row_index, row in enumerate(self.rows):
            item = self.table.item(row_index, self.CATEGORY_COLUMN)
            if item is None:
                continue
            token = id(row)
            rows_by_token[token] = row
            item.setData(Qt.ItemDataRole.UserRole, token)
            category = str(row.get("category", ""))
            try:
                item.setData(Qt.ItemDataRole.DisplayRole, int(category))
            except ValueError:
                item.setData(Qt.ItemDataRole.DisplayRole, category)

        self.table.sortItems(self.CATEGORY_COLUMN, Qt.SortOrder.AscendingOrder)
        sorted_rows: list[dict[str, Any]] = []
        for row_index in range(self.table.rowCount()):
            item = self.table.item(row_index, self.CATEGORY_COLUMN)
            token = int(item.data(Qt.ItemDataRole.UserRole) or 0) if item is not None else 0
            row = rows_by_token.get(token)
            if row is not None:
                sorted_rows.append(row)
            if item is not None:
                item.setData(Qt.ItemDataRole.UserRole, None)
            group_widget = self.table.cellWidget(row_index, self.GROUP_COLUMN)
            if isinstance(group_widget, GroupCellButton):
                group_widget._row = row_index
        if len(sorted_rows) == len(self.rows):
            self.rows = sorted_rows
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.table.viewport().update()
        self._update_report()
        self._sync_verification_from_table()

    def _font_style_for_label(self, label: str) -> dict[str, Any] | None:
        _marker_count, label = self._split_blank_line_markers(label)
        rules = self.repository.get("font_style_rules", {}) or {}
        for prefix, rule in rules.items():
            if not isinstance(rule, dict) or not rule.get("enabled", True):
                continue
            if label.lower().startswith(str(prefix).lower()):
                return rule
        return None

    def _table_changed(self, item: QTableWidgetItem) -> None:
        index = item.row()
        if index >= len(self.rows):
            return
        keys = ["category", "label", "y", "x", "height", "confidence", "group"]
        key = keys[item.column()]
        try:
            value = item.text() if key in {"label", "group", "category"} else float(item.text())
        except ValueError:
            return
        if self.rows[index].get(key) == value:
            return
        self._snapshot(redraw_plot=False)
        self.rows[index][key] = value
        if key in {"label", "y", "x", "height"} and self.rows[index].get("_source_path"):
            source_path = str(self.rows[index]["_source_path"])
            image_width = QImageReader(source_path).size().width() if Path(source_path).is_file() else 0
            self.rows[index]["_source_rect"] = self._estimated_text_rect(
                self.rows[index], image_width
            )
        self._sync_verification_from_table()
        self._update_report()

    def _update_report(self) -> None:
        report_format = str(self.repository.get("report_format", "legacy"))
        if report_format == "grouped":
            self.report.setHtml(self._grouped_report_html(self._grouped_report_text(), self._grouped_report_col_widths()))
            self._fit_grouped_report_table()
            return
        separator = "----\n" if self.repository.get("report_separator", "line") == "line" else "\n"
        sections: list[tuple[str, list[dict[str, Any]]]] = []
        for row in self.rows:
            category = str(row.get("category", "5"))
            if not sections or sections[-1][0] != category:
                sections.append((category, []))
            sections[-1][1].append(row)

        output = ""
        for category, rows in sections:
            if report_format == "columns":
                output += f"【{category}】:\n"
            previous_group = None
            previous_red = None
            for index, row in enumerate(rows):
                marker_count, name = self._split_blank_line_markers(
                    str(row.get("label", ""))
                )
                group = str(row.get("group", "B"))
                is_red = self._is_red_color((self._font_style_for_label(name) or {}).get("color", ""))
                if index > 0 and (
                    (previous_group is not None and previous_group != group)
                    or (previous_red and is_red)
                ):
                    output += separator
                if marker_count:
                    output += "\n" * marker_count
                if report_format == "columns":
                    output += f"{category}\t{name}\t{group}\n"
                else:
                    output += f"{name}\n"
                previous_group = group
                previous_red = is_red
            output += separator
        self.report.setPlainText(output)

    def _grouped_report_text(self) -> str:
        """Build an editable Markdown table for the grouped report, preserving ~ blank lines."""
        grouped_rows: list[dict[str, Any]] = []
        current = {
            "辈分": "", "A组": "", "B组": [], "C组": [], "D组": [],
        }
        for row in self.rows:
            marker_count, name = self._split_blank_line_markers(str(row.get("label", "")))
            group = str(row.get("group", "B"))
            if group == "A":
                if current["A组"]:
                    grouped_rows.append(current)
                    current = {"辈分": "", "A组": "", "B组": [], "C组": [], "D组": []}
                current["辈分"] = str(row.get("category", ""))
                current["A组"] = ("<br>" * marker_count) + name
            elif group in {"B", "C", "D"}:
                if marker_count:
                    current[f"{group}组"].extend([""] * marker_count)
                current[f"{group}组"].append(name)

        if current["A组"] or current["B组"] or current["C组"] or current["D组"]:
            grouped_rows.append(current)

        lines = [
            "| 辈分 | a组 | c组 | b组 | d组 |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for grouped_row in grouped_rows:
            lines.append(self._format_markdown_row([
                grouped_row["辈分"],
                grouped_row["A组"],
                "<br>".join(grouped_row["C组"]),
                "<br>".join(grouped_row["B组"]),
                "<br>".join(grouped_row["D组"]),
            ]))
        return "\n".join(lines)

    def _report_source_text(self) -> str:
        """Read the editable Markdown source when the report is rendered."""
        if str(self.repository.get("report_format", "legacy")) == "grouped":
            for frame in self.report.document().rootFrame().childFrames():
                if not isinstance(frame, QTextTable) or frame.rows() < 1 or frame.columns() < 5:
                    continue
                lines = [
                    "| 辈分 | a组 | c组 | b组 | d组 |",
                    "| :--- | :--- | :--- | :--- | :--- |",
                ]
                for row in range(1, frame.rows()):
                    values: list[str] = []
                    column = 0
                    while column < 5:
                        cell = frame.cellAt(row, column)
                        start = cell.firstCursorPosition().position()
                        end = cell.lastCursorPosition().position()
                        if start == end:
                            value = ""
                        else:
                            block = self.report.document().findBlock(start)
                            block_text: list[str] = []
                            while block.isValid() and block.position() <= end:
                                block_text.append(block.text())
                                if block.position() + block.length() >= end:
                                    break
                                block = block.next()
                            raw_cell = "\n".join(block_text).replace("\u2028", "\n").replace("\u2029", "\n")
                            cell_lines = [part.strip() for part in raw_cell.split("\n")]
                            while cell_lines and not cell_lines[-1]:
                                cell_lines.pop()
                            value = "<br>".join(cell_lines)
                        values.append(value)
                        span = max(1, cell.columnSpan())
                        values.extend([""] * min(span - 1, 5 - len(values)))
                        column += span
                    lines.append(self._format_markdown_row(values))
                return "\n".join(lines)
            return self.report.toMarkdown()
        return self.report.toPlainText()

    @classmethod
    def _grouped_report_html(cls, markdown: str, col_widths: list[float] | None = None) -> str:
        """Render the Markdown source as a fixed five-column editable table."""
        rows: list[list[str]] = []
        for raw_line in str(markdown).splitlines():
            cells = cls._split_markdown_row(raw_line)
            if cells is None or len(cells) < 5:
                continue
            if cls._is_markdown_separator(cells):
                continue
            rows.append(cells[:5])
        if not rows:
            return ""
        # A record is one A-group row plus its following C/B/D rows.  Collapse
        # those source rows into one visual table row so no internal rules can
        # appear between names belonging to the same record.
        records: list[list[str]] = []
        current_record: list[str] | None = None
        for values in rows[1:]:
            starts_record = bool(values[0].strip() or values[1].strip())
            if starts_record or current_record is None:
                if current_record is not None:
                    records.append(current_record)
                current_record = list(values)
                continue
            for index, value in enumerate(values):
                if value.strip():
                    current_record[index] = (
                        f"{current_record[index]}<br>{value}"
                        if current_record[index].strip() else value
                    )
        if current_record is not None:
            records.append(current_record)
        widths = (
            col_widths
            if col_widths and len(col_widths) == 5
            else ResizableTableTextEdit.DEFAULT_COL_WIDTHS
        )
        col_width_attrs = tuple(f"{w:g}%" for w in widths)
        output = [
            '<table width="100%" border="0" cellspacing="0" cellpadding="6" '
            'style="border-collapse:collapse; width:100%; border:2px solid #69727D;">'
        ]
        header = rows[0]
        output.append("<tr>" + "".join(
            f'<th width="{col_width_attrs[index]}" align="center" valign="middle" style="text-align:center; '
            'vertical-align:middle; border-top:1px solid #69727D; '
            'border-right:1px solid #69727D; border-bottom:2px solid #4F5965; '
            'border-left:1px solid #69727D;">' + html_escape(value) + "</th>"
            for index, value in enumerate(header)
        ) + "</tr>")
        for values in records:
            cells_html: list[str] = []
            for column, value in enumerate(values):
                parts = cls._split_markdown_lines(value)
                content = "<br>".join(html_escape(part) for part in parts)
                # B 组需要左上对齐；D 组只取消水平居中，继续保持垂直居中。
                if column == 3:
                    align = "left"
                    valign = "top"
                elif column == 4:
                    align = "left"
                    valign = "middle"
                else:
                    align = "center"
                    valign = "middle"
                cells_html.append(
                    f'<td align="{align}" valign="{valign}" style="text-align:{align}; '
                    f'vertical-align:{valign}; border-top:2px solid #4F5965; '
                    'border-right:1px solid #8A929C; border-bottom:0; '
                    'border-left:1px solid #8A929C;">'
                    + content + "</td>"
                )
            output.append("<tr>" + "".join(cells_html) + "</tr>")
        output.append("</table>")
        return "".join(output)

    def _grouped_report_col_widths(self) -> list[float]:
        saved = self.repository.get("grouped_report_col_widths", None)
        if isinstance(saved, list) and len(saved) == 5:
            try:
                values = [float(v) for v in saved]
                if all(v >= ResizableTableTextEdit.MIN_COL_PCT for v in values):
                    total = sum(values)
                    if total > 0:
                        normalized = [round(v * 100.0 / total, 1) for v in values]
                        normalized[-1] = round(100.0 - sum(normalized[:-1]), 1)
                        return normalized
            except (TypeError, ValueError):
                pass
        return list(ResizableTableTextEdit.DEFAULT_COL_WIDTHS)

    def _save_grouped_report_col_widths(self, widths: list[float]) -> None:
        if len(widths) == 5 and all(v > 0 for v in widths):
            saved = [round(float(v), 1) for v in widths]
            self.repository.set("grouped_report_col_widths", saved)

    def _fit_grouped_report_table(self) -> None:
        """Stretch the grouped report QTextTable to fill the full report editor width."""
        widths = self._grouped_report_col_widths()
        if isinstance(self.report, ResizableTableTextEdit):
            self.report.set_column_widths(widths)
            self.report.apply_table_widths()

    def _update_grouped_report_row_cells(
        self,
        record_index: int,
        cell_updates: tuple[tuple[int, list[str]], ...],
        focus_b_line: int | None = None,
    ) -> bool:
        """Update only the specified cells of one grouped-report row in place."""
        table = next(
            (
                frame for frame in self.report.document().rootFrame().childFrames()
                if isinstance(frame, QTextTable) and frame.columns() == 5
            ),
            None,
        )
        table_row = record_index + 1
        if table is None or not 1 <= table_row < table.rows():
            return False
        cursor = QTextCursor(self.report.document())
        cursor.beginEditBlock()
        for col, names in cell_updates:
            cell = table.cellAt(table_row, col)
            if not cell.isValid():
                continue
            start = cell.firstCursorPosition().position()
            end = cell.lastCursorPosition().position()
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText("\u2028".join(names))
        cursor.endEditBlock()
        if focus_b_line is not None:
            b_cell = table.cellAt(table_row, 3)
            if b_cell.isValid():
                b_start = b_cell.firstCursorPosition().position()
                b_end = b_cell.lastCursorPosition().position()
                b_names = next((names for col, names in cell_updates if col == 3), [])
                offset = 0
                target_line = max(0, min(focus_b_line, len(b_names) - 1)) if b_names else 0
                for idx in range(target_line):
                    offset += len(b_names[idx]) + 1
                caret = QTextCursor(self.report.document())
                caret.setPosition(min(b_start + offset, b_end))
                self.report.setTextCursor(caret)
        return True

    def _grouped_report_row_map(self) -> list[dict[str, list[int]]]:
        """Map each visual grouped-report record to its underlying self.rows indices."""
        records: list[dict[str, list[int]]] = []
        current: dict[str, list[int]] = {"A": [], "B": [], "C": [], "D": []}
        has_a = False
        for row_index, row in enumerate(self.rows):
            _marker_count, name = self._split_blank_line_markers(str(row.get("label", "")))
            group = str(row.get("group", "B"))
            if group == "A":
                if has_a:
                    records.append(current)
                    current = {"A": [], "B": [], "C": [], "D": []}
                current["A"].append(row_index)
                has_a = bool(name)
            elif group in {"B", "C", "D"}:
                current[group].append(row_index)
        if has_a or current["B"] or current["C"] or current["D"]:
            records.append(current)
        return records

    def move_b_group_from_report(
        self, record_index: int, line_index: int, line_text: str, target_group: str
    ) -> None:
        """Move one B-group entry of a grouped-report row to the end of C-group or D-group."""
        if target_group not in {"C", "D"}:
            return
        records = self._grouped_report_row_map()
        if not 0 <= record_index < len(records):
            return
        record = records[record_index]
        b_indices = record["B"]
        target_indices = record[target_group]
        if not b_indices:
            return
        chosen: int | None = None
        if 0 <= line_index < len(b_indices):
            candidate = b_indices[line_index]
            _, candidate_name = self._split_blank_line_markers(
                str(self.rows[candidate].get("label", ""))
            )
            if not line_text or candidate_name == line_text:
                chosen = candidate
        if chosen is None and line_text:
            for idx in b_indices:
                _, name = self._split_blank_line_markers(str(self.rows[idx].get("label", "")))
                if name == line_text:
                    chosen = idx
                    break
        if chosen is None and 0 <= line_index < len(b_indices):
            chosen = b_indices[line_index]
        if chosen is None:
            return

        self._snapshot(redraw_plot=False)
        v_scroll = self.report.verticalScrollBar().value()
        moved_row = self.rows[chosen]
        moved_row["group"] = target_group

        if target_indices:
            last_target = max(target_indices)
            insert_at = last_target + 1 - (1 if chosen <= last_target else 0)
            self.rows.pop(chosen)
            self.rows.insert(insert_at, moved_row)

        self._table_dirty = True
        target_col = 2 if target_group == "C" else 4
        updated_records = self._grouped_report_row_map()
        patched = False
        if 0 <= record_index < len(updated_records):
            updated_record = updated_records[record_index]
            target_names: list[str] = []
            for idx in updated_record[target_group]:
                mc, nm = self._split_blank_line_markers(str(self.rows[idx].get("label", "")))
                if mc:
                    target_names.extend([""] * mc)
                target_names.append(nm)
            b_names: list[str] = []
            for idx in updated_record["B"]:
                mc, nm = self._split_blank_line_markers(str(self.rows[idx].get("label", "")))
                if mc:
                    b_names.extend([""] * mc)
                b_names.append(nm)
            patched = self._update_grouped_report_row_cells(
                record_index,
                ((target_col, target_names), (3, b_names)),
                focus_b_line=line_index if b_names else None,
            )
        if not patched:
            self._update_report()
            self.report.verticalScrollBar().setValue(v_scroll)
        _, moved_name = self._split_blank_line_markers(str(moved_row.get("label", "")))
        message = f"已将「{moved_name}」从 B 组移至 {target_group} 组"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2200)

    @staticmethod
    def _markdown_escape_cell(value: Any) -> str:
        """Escape a cell value without introducing alignment whitespace."""
        return str(value or "").strip().replace("|", r"\|")

    @classmethod
    def _format_markdown_row(cls, values: list[Any]) -> str:
        return "| " + " | ".join(cls._markdown_escape_cell(value) for value in values) + " |"

    @staticmethod
    def _split_markdown_row(line: str) -> list[str] | None:
        """Split a pipe-delimited Markdown row while honoring escaped pipes."""
        stripped = str(line).strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            return None
        body = stripped[1:-1]
        cells: list[str] = []
        current: list[str] = []
        escaped = False
        for char in body:
            if char == "|" and not escaped:
                cells.append("".join(current).strip().replace(r"\|", "|"))
                current = []
                continue
            current.append(char)
            if char == "\\" and not escaped:
                escaped = True
            else:
                escaped = False
        cells.append("".join(current).strip().replace(r"\|", "|"))
        return cells

    @classmethod
    def _is_markdown_header(cls, cells: list[str]) -> bool:
        return [cell.strip().lower() for cell in cells] == ["辈分", "a组", "c组", "b组", "d组"]

    @staticmethod
    def _is_markdown_separator(cells: list[str]) -> bool:
        return len(cells) >= 5 and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells[:5])

    @staticmethod
    def _split_markdown_names(value: str) -> list[str]:
        return [part.strip() for part in re.split(r"<br\s*/?>", value, flags=re.IGNORECASE) if part.strip()]

    @staticmethod
    def _split_markdown_lines(value: str) -> list[str]:
        """Split a Markdown table cell on <br> while preserving intentional blank lines."""
        if not str(value or "").strip():
            return []
        lines = [part.strip() for part in re.split(r"<br\s*/?>", str(value), flags=re.IGNORECASE)]
        while lines and not lines[-1]:
            lines.pop()
        return lines

    @staticmethod
    def _split_blank_line_markers(label: str) -> tuple[int, str]:
        marker_count = len(label) - len(label.lstrip(BLANK_LINE_MARKER))
        return marker_count, label[marker_count:]

    def _sync_report_controls(self, regenerate_on_change: bool = False) -> None:
        report_format = str(self.repository.get("report_format", "legacy"))
        separator = str(self.repository.get("report_separator", "line"))
        state = (report_format, separator)
        previous = getattr(self, "_report_config_state", None)
        self._report_config_state = state
        if hasattr(self, "separator_button"):
            self.separator_button.setText("分隔：----" if separator == "line" else "分隔：空行")
            self.separator_button.setEnabled(report_format != "grouped")
        if hasattr(self, "report_format_button"):
            self.report_format_button.setText(
                f"{REPORT_FORMAT_NAMES.get(report_format, REPORT_FORMAT_NAMES['legacy'])}"
            )
        if regenerate_on_change and previous is not None and previous != state and hasattr(self, "report"):
            self._update_report()

    def toggle_report_separator(self) -> None:
        current = str(self.repository.get("report_separator", "line"))
        self.repository.set("report_separator", "blank" if current == "line" else "line")
        self._sync_report_controls()
        self._update_report()

    def toggle_report_format(self) -> None:
        current = str(self.repository.get("report_format", "legacy"))
        formats = list(REPORT_FORMAT_NAMES)
        current_index = formats.index(current) if current in formats else 0
        self.repository.set("report_format", formats[(current_index + 1) % len(formats)])
        self._sync_report_controls()
        self._update_report()

    def _apply_shared_font_size(self, size: int, persist: bool = True) -> None:
        size = max(8, min(30, int(size)))
        if persist:
            config = dict(self.repository.get("font_config", {}) or {})
            if int(config.get("font_size", 0) or 0) != size:
                config["font_size"] = size
                self.repository.set("font_config", config)
        if getattr(self, "_applied_font_size", None) == size:
            return
        self._applied_font_size = size
        if hasattr(self, "table"):
            self.table.setProperty("classifierFontSize", size)
            self.table.setFont(QFont("Microsoft YaHei UI", size, QFont.Weight.Bold))
            self.table.setStyleSheet(self._classifier_table_font_style(size))
            header_font = self.table.horizontalHeader().font()
            header_font.setPointSize(max(8, size - 1))
            header_font.setBold(True)
            self.table.horizontalHeader().setFont(header_font)
            self.table.verticalHeader().setDefaultSectionSize(max(size * 2 + 12, 34))
            for row in range(self.table.rowCount()):
                for column in range(self.table.columnCount()):
                    item = self.table.item(row, column)
                    if item is not None:
                        item_font = item.font()
                        item_font.setPointSize(size)
                        item.setFont(item_font)
            group_font = QFont("Microsoft YaHei UI", size, QFont.Weight.Bold)
            for row in range(self.table.rowCount()):
                widget = self.table.cellWidget(row, self.GROUP_COLUMN)
                if isinstance(widget, GroupCellButton):
                    widget.setFont(group_font)
            self.table.viewport().update()
        if hasattr(self, "verification_line_prefix"):
            self.verification_line_prefix.setStyleSheet(
                f"border:0;background:transparent;font-size:{max(14, size + 2)}px;font-weight:700;color:#374151;"
            )
        if hasattr(self, "verification_line"):
            line_size = max(18, size + 6)
            self.verification_line.setStyleSheet(
                "QLineEdit {border:1px solid transparent;border-radius:6px;background:transparent;"
                f"padding:4px 8px;color:#111827;font-size:{line_size}px;font-weight:700;}}"
                "QLineEdit:focus {border:1px solid #F4C400;background:#FFFDF5;}"
            )
        if hasattr(self, "verification_group_label"):
            self.verification_group_label.setStyleSheet(
                f"border:0;background:transparent;font-size:{max(14, size + 2)}px;font-weight:700;color:#374151;"
            )
        if hasattr(self, "verification_group_combo"):
            self.verification_group_combo.setStyleSheet(
                f"QComboBox {{font-size:{max(14, size + 2)}px;font-weight:700;padding:0 10px;}}"
            )
        if hasattr(self, "report"):
            report_font = QFont("Microsoft YaHei UI", size, QFont.Weight.Bold)
            self.report.setFont(report_font)
            self.report.document().setDefaultFont(report_font)
            self.report.setStyleSheet(
                f"QTextEdit {{font-size:{size}pt;font-weight:bold;}}"
            )

    def set_shared_font_size(self, size: int) -> None:
        self._apply_shared_font_size(size)

    def _replace_report_text(self, text: str) -> None:
        if str(self.repository.get("report_format", "legacy")) == "grouped":
            self.report.setHtml(self._grouped_report_html(text, self._grouped_report_col_widths()))
            self._fit_grouped_report_table()
            return
        cursor = self.report.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(text)
        cursor.endEditBlock()

    def edit_report_replacements(self) -> None:
        rules = self.repository.get("replace_rules", []) or []
        rows = [[rule.get("find", ""), rule.get("replace", "")] for rule in rules if isinstance(rule, dict)]

        def save(new_rows: list[list[Any]]) -> None:
            self.repository.set("replace_rules", [
                {"find": str(find), "replace": str(replace)}
                for find, replace in new_rows if str(find)
            ])

        EditableRulesDialog(
            "报告替换设置", ["查找", "替换为"], rows, save, ["", ""], self
        ).exec()

    def apply_report_replacements(self) -> None:
        rules = [
            rule for rule in (self.repository.get("replace_rules", []) or [])
            if isinstance(rule, dict) and str(rule.get("find", ""))
        ]
        if not rules:
            QMessageBox.information(self, "替换规则", "尚未配置替换规则，请先打开“替换设置”。")
            return
        report_format = str(self.repository.get("report_format", "legacy"))
        separator = "----" if self.repository.get("report_separator", "line") == "line" else ""
        output: list[str] = []
        changed = 0
        source_text = self._report_source_text()
        for line in source_text.splitlines(keepends=True):
            body = line.rstrip("\r\n")
            ending = line[len(body):]
            stripped = body.strip()
            if (
                not stripped
                or (stripped.startswith("【") and stripped.endswith("】" + ":"))
                or (separator and stripped == separator)
                or (report_format == "grouped" and stripped == "辈分\tA组\tB组\tC组\tD组")
            ):
                output.append(line)
                continue
            if report_format == "columns":
                parts = body.split("\t")
                if len(parts) < 3:
                    output.append(line)
                    continue
                original = parts[1]
                for rule in rules:
                    parts[1] = parts[1].replace(str(rule["find"]), str(rule.get("replace", "")))
                changed += int(parts[1] != original)
                output.append("\t".join(parts) + ending)
            elif report_format == "grouped":
                markdown_parts = self._split_markdown_row(body)
                if markdown_parts is not None and len(markdown_parts) >= 5:
                    if self._is_markdown_header(markdown_parts) or self._is_markdown_separator(markdown_parts):
                        output.append(line)
                        continue
                    row_changed = False
                    for index in range(1, 5):
                        original = markdown_parts[index]
                        for rule in rules:
                            markdown_parts[index] = markdown_parts[index].replace(
                                str(rule["find"]), str(rule.get("replace", ""))
                            )
                        row_changed = row_changed or markdown_parts[index] != original
                    changed += int(row_changed)
                    output.append(self._format_markdown_row(markdown_parts[:5]) + ending)
                    continue
                # Keep accepting reports generated by older versions.
                parts = body.split("\t")
                if len(parts) < 5:
                    output.append(line)
                    continue
                row_changed = False
                for index in range(1, 5):
                    original = parts[index]
                    for rule in rules:
                        parts[index] = parts[index].replace(str(rule["find"]), str(rule.get("replace", "")))
                    row_changed = row_changed or parts[index] != original
                changed += int(row_changed)
                output.append("\t".join(parts) + ending)
            else:
                original = body
                for rule in rules:
                    body = body.replace(str(rule["find"]), str(rule.get("replace", "")))
                changed += int(body != original)
                output.append(body + ending)
        new_text = "".join(output)
        if new_text != source_text:
            self._replace_report_text(new_text)
        self.statusChanged.emit("done", f"报告替换完成 · 修改 {changed} 行")
        self._show_top_notice("success", f"报告替换完成 · 修改 {changed} 行", 2600)

    def _parse_report_entries(self) -> list[dict[str, Any]]:
        report_format = str(self.repository.get("report_format", "legacy"))
        if report_format == "grouped":
            return self._parse_grouped_report_entries()
        separator = "----" if self.repository.get("report_separator", "line") == "line" else ""
        entries: list[dict[str, Any]] = []
        current_category = ""
        source_index = 0
        pending_blank_lines = 0
        for raw_line in self._report_source_text().splitlines():
            line = raw_line.strip()
            if not line:
                pending_blank_lines += 1
                continue
            if separator and line == separator:
                pending_blank_lines = max(1, pending_blank_lines)
                continue
            if line.startswith("【") and line.endswith("】:"):
                current_category = line[1:-2]
                pending_blank_lines = 0
                continue
            source = self.rows[source_index] if source_index < len(self.rows) else {}
            marker_blank_lines, _display_name = self._split_blank_line_markers(
                str(source.get("label", ""))
            )
            blank_lines_before = max(pending_blank_lines, marker_blank_lines)
            if report_format == "columns":
                parts = raw_line.split("\t")
                if len(parts) < 3:
                    continue
                entries.append({
                    "category": parts[0].strip() or current_category,
                    "name": parts[1].strip(),
                    "group": parts[2].strip() or "B",
                    "blank_lines_before": blank_lines_before,
                })
            else:
                entries.append({
                    "category": str(source.get("category", current_category or "未分类")),
                    "name": line,
                    "group": str(source.get("group", "B")),
                    "blank_lines_before": blank_lines_before,
                })
            source_index += 1
            pending_blank_lines = 0
        return entries

    def _parse_grouped_report_entries(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        current_category = ""
        for raw_line in self._report_source_text().splitlines():
            markdown_parts = self._split_markdown_row(raw_line)
            if markdown_parts is not None and len(markdown_parts) >= 5:
                if self._is_markdown_header(markdown_parts) or self._is_markdown_separator(markdown_parts):
                    continue
                parts = markdown_parts[:5]
                category = parts[0].strip()
                if category:
                    current_category = category
                for group, cell in zip(("A", "C", "B", "D"), parts[1:5]):
                    pending_blanks = 0
                    for part in self._split_markdown_lines(cell):
                        if not part:
                            pending_blanks += 1
                            continue
                        entries.append({
                            "category": current_category or "未分类",
                            "name": part,
                            "group": group,
                            "blank_lines_before": pending_blanks,
                        })
                        pending_blanks = 0
                continue
            if raw_line.strip() == "辈分\tA组\tB组\tC组\tD组":
                continue
            parts = raw_line.split("\t")
            if len(parts) < 5:
                continue
            category = parts[0].strip()
            if category:
                current_category = category
            for group, name in zip(("A", "B", "C", "D"), parts[1:5]):
                for name in self._split_markdown_names(name.strip()):
                    if not name:
                        continue
                    entries.append({
                        "category": current_category or "未分类",
                        "name": name,
                        "group": group,
                        "blank_lines_before": 0,
                    })
        return entries

    def _group_for_label(self, label: str) -> str:
        _marker_count, label = self._split_blank_line_markers(label)
        rules = self.repository.get("font_style_rules", {}) or {}
        for prefix, rule in rules.items():
            if not isinstance(rule, dict) or not rule.get("enabled", True):
                continue
            if str(label).lower().startswith(str(prefix).lower()):
                target = rule.get("target_group", "auto")
                if target in {"A", "B", "C", "D"}:
                    return target
                if target == "none":
                    return "B"
                if self._is_red_color(rule.get("color", "")):
                    return "A"
        return "B"

    @staticmethod
    def _is_red_color(color: Any) -> bool:
        return str(color or "").strip().upper() in {
            "#FF0000", "#FF0000FF", "RED", "#F00", "#CC0000",
            "#DC143C", "#B22222", "#8B0000",
        }

    def _build_advanced_menu(self) -> QMenu:
        menu = QMenu(self)
        self._populate_advanced_menu(menu)
        menu.aboutToShow.connect(lambda: self._populate_advanced_menu(menu))
        return menu

    def _populate_advanced_menu(self, menu: QMenu) -> None:
        menu.clear()
        menu.addAction("新增条目…", self.add_row)
        menu.addAction("编辑选中条目…", self.edit_selected_row)
        menu.addAction("复制选中条目", self.copy_selected_rows)
        menu.addAction("复制一份", self.duplicate_selected_rows)
        menu.addAction("标记／取消标记    Space", self.toggle_mark_selected)
        menu.addAction("删除选中条目", self.delete_rows)
        menu.addSeparator()
        menu.addAction("上移", lambda: self.move_row(-1))
        menu.addAction("下移", lambda: self.move_row(1))
        menu.addAction("合并选中行", self.merge_rows)
        menu.addSeparator()
        group_menu = menu.addMenu("修改选中项组值")
        for group in "ABCD":
            group_menu.addAction(f"改为 {group} 组", lambda _checked=False, value=group: self.set_selected_group(value))
        category_menu = menu.addMenu("分类操作")
        category_menu.addAction("批量修改选中项分类…", self.batch_set_selected_category)
        category_menu.addAction("重命名当前分类…", self.rename_selected_category)
        category_menu.addAction("查看当前分类统计", self.show_selected_category_stats)
        category_menu.addAction("更改当前分类颜色…", self.change_selected_category_color)
        menu.addSeparator()
        menu.addAction("拆分全部 A 组", self.split_group_a)
        menu.addAction("按 Y 调换 A 上方 B/C", self.swap_b_before_a_to_c)
        menu.addAction("C 下 B→C（按下一条开头字）", self.convert_b_below_c_by_prefix)
        menu.addAction("按 A 底边划分 B/C（y+height）", self.classify_bc_by_a_bottom)
        menu.addAction("归C（X 重排 + A 后短 B→C）", self.organize_c_group)
        menu.addAction("按 X 从大到小重排（A 组 +k×height）", self.sort_rows_by_x_desc_with_a_offset)
        menu.addAction("A 后两条短 B→C（按字数上限）", self.convert_short_b_after_a_to_c)
        menu.addAction("应用空格／清理规则", self.batch_cleanup)
        menu.addAction("清理分割线分类", self.clear_divider_classification)
        menu.addAction("恢复到本次解析初始状态", self.reset_to_parsed)
        menu.addSeparator()
        undo_action = menu.addAction("撤销    Ctrl+Z", self.undo)
        redo_action = menu.addAction("重做    Ctrl+Y", self.redo)
        undo_action.setEnabled(bool(self.undo_stack))
        redo_action.setEnabled(bool(self.redo_stack))

    def show_table_context_menu(self, position: QPoint) -> None:
        item = self.table.itemAt(position)
        if item is not None and item.row() not in self._selected_rows():
            self.table.selectRow(item.row())
        menu = QMenu(self.table)
        self._populate_advanced_menu(menu)
        menu.exec(self.table.viewport().mapToGlobal(position))

    def _row_dialog(self, title: str, initial: dict[str, Any] | None = None,
                    include_position: bool = False) -> tuple[dict[str, Any] | None, str]:
        initial = initial or {}
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumWidth(500)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        layout.addWidget(QLabel("名称"))
        name = QLineEdit(str(initial.get("label", "")))
        name.setMinimumHeight(38)
        name.setPlaceholderText("请输入条目名称")
        layout.addWidget(name)

        layout.addWidget(QLabel("分组"))
        group_row = QHBoxLayout()
        group_row.setSpacing(8)
        group_choice = QButtonGroup(dialog)
        group_choice.setExclusive(True)
        group_buttons: dict[str, QPushButton] = {}
        current_group = str(initial.get("group", "B"))
        for group_value in "ABCD":
            button = QPushButton(group_value)
            button.setCheckable(True)
            button.setMinimumHeight(36)
            button.setStyleSheet(
                "QPushButton { background:#F6F7F9;border:1px solid #E2E5E9;"
                "border-radius:7px;font-weight:700; }"
                f"QPushButton:checked {{ background:{YELLOW};border-color:{YELLOW}; }}"
            )
            button.setChecked(group_value == current_group)
            group_choice.addButton(button)
            group_buttons[group_value] = button
            group_row.addWidget(button, 1)
        if current_group not in group_buttons:
            group_buttons["B"].setChecked(True)
        layout.addLayout(group_row)

        common_grid = QGridLayout()
        common_grid.setHorizontalSpacing(12)
        common_grid.setVerticalSpacing(6)
        common_grid.addWidget(QLabel("分类"), 0, 0)
        category = QComboBox()
        category.setEditable(True)
        categories = list(dict.fromkeys(
            str(row.get("category", "")).strip()
            for row in self.rows if str(row.get("category", "")).strip()
        ))
        category.addItems(categories)
        category.setCurrentText(str(initial.get("category", "手动添加")))
        common_grid.addWidget(category, 1, 0)

        position = QComboBox()
        if include_position:
            common_grid.addWidget(QLabel("插入位置"), 0, 1)
            position.addItem("选中项之后", "after")
            position.addItem("选中项之前", "before")
            position.addItem("列表末尾", "end")
            common_grid.addWidget(position, 1, 1)
            common_grid.setColumnStretch(1, 1)
        common_grid.setColumnStretch(0, 1)
        layout.addLayout(common_grid)

        def number_box(value: Any, minimum: float, maximum: float) -> QDoubleSpinBox:
            box = QDoubleSpinBox()
            box.setRange(minimum, maximum)
            box.setDecimals(3)
            box.setValue(float(value or 0))
            return box

        y_value = number_box(initial.get("y", 0), -999999999, 999999999)
        x_value = number_box(initial.get("x", 0), -999999999, 999999999)
        height = number_box(initial.get("height", 0), 0, 999999999)
        confidence = number_box(initial.get("confidence", 100), 0, 100)
        confidence.setDecimals(1)
        confidence.setSuffix(" %")

        advanced_toggle = QPushButton()
        advanced_toggle.setCheckable(True)
        advanced_toggle.setChecked(not include_position)
        advanced_toggle.setStyleSheet(
            "text-align:left;border:0;background:transparent;padding:0;"
            "font-weight:700;color:#4B5563;"
        )
        advanced_panel = QWidget()
        advanced_grid = QGridLayout(advanced_panel)
        advanced_grid.setContentsMargins(0, 0, 0, 0)
        advanced_grid.setHorizontalSpacing(12)
        advanced_grid.setVerticalSpacing(6)
        for column, (label, widget) in enumerate((
            ("Y 坐标", y_value), ("X 坐标", x_value),
            ("高度", height), ("置信度", confidence),
        )):
            grid_row = (column // 2) * 2
            grid_column = column % 2
            advanced_grid.addWidget(QLabel(label), grid_row, grid_column)
            advanced_grid.addWidget(widget, grid_row + 1, grid_column)
            advanced_grid.setColumnStretch(grid_column, 1)

        def toggle_advanced(checked: bool) -> None:
            advanced_toggle.setText(
                "▾ 坐标与识别信息" if checked else "▸ 坐标与识别信息"
            )
            advanced_panel.setVisible(checked)
            QTimer.singleShot(0, dialog.adjustSize)

        advanced_toggle.toggled.connect(toggle_advanced)
        layout.addWidget(advanced_toggle)
        layout.addWidget(advanced_panel)
        toggle_advanced(advanced_toggle.isChecked())

        button_row = QHBoxLayout()
        button_row.addStretch()
        cancel_button = QPushButton("取消")
        submit_button = QPushButton("添加条目" if include_position else "保存修改")
        submit_button.setObjectName("primary")
        submit_button.setStyleSheet(
            f"background:{YELLOW};border-color:{YELLOW};font-weight:700;"
        )
        submit_button.setDefault(True)
        cancel_button.clicked.connect(dialog.reject)

        def accept_dialog() -> None:
            if not name.text().strip():
                QMessageBox.warning(dialog, "输入无效", "名称不能为空")
                name.setFocus()
                return
            dialog.accept()

        submit_button.clicked.connect(accept_dialog)
        button_row.addWidget(cancel_button)
        button_row.addWidget(submit_button)
        layout.addLayout(button_row)
        name.setFocus()
        name.selectAll()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None, ""
        label = name.text().strip()
        selected_group = next(
            (value for value, button in group_buttons.items() if button.isChecked()), "B"
        )
        result = {
            "label": label,
            "y": y_value.value(),
            "x": x_value.value(),
            "height": height.value(),
            "confidence": confidence.value(),
            "group": selected_group,
            "category": category.currentText().strip() or "未分类",
        }
        result["category_key"] = str(initial.get("category_key", result["category"]))
        if initial.get("marked", False):
            result["marked"] = True
        return result, str(position.currentData() or "end") if include_position else ""

    def edit_selected_row(self, *_args) -> None:
        indices = self._selected_rows()
        if len(indices) != 1:
            QMessageBox.information(self, "编辑条目", "请选择一条数据进行编辑")
            return
        index = indices[0]
        updated, _ = self._row_dialog("编辑分类条目", self.rows[index])
        if updated is None:
            return
        self._snapshot(redraw_plot=False)
        self.rows[index] = updated
        self._populate_results(redraw_plot=False)
        self._select_rows([index])
        self._show_top_notice("success", f"修改成功：已更新条目「{updated.get('label', '')}」", 2400)

    def copy_selected_rows(self) -> None:
        indices = self._selected_rows()
        if not indices:
            QMessageBox.information(self, "复制条目", "请先选择要复制的数据")
            return
        lines = []
        for index in indices:
            row = self.rows[index]
            lines.append(
                f"{row.get('label', '')}|{float(row.get('y', 0)):g}|"
                f"{float(row.get('x', 0)):g}|{float(row.get('height', 0)):g}"
            )
        QApplication.clipboard().setText("\n".join(lines))
        self.statusChanged.emit("done", f"已复制 {len(lines)} 条分类数据")
        self._show_top_notice("success", f"已复制 {len(lines)} 条分类数据", 2200)

    def duplicate_selected_rows(self) -> None:
        indices = self._selected_rows()
        if not indices:
            QMessageBox.information(self, "复制一份", "请先选择要复制的数据")
            return
        self._snapshot(redraw_plot=False)
        insert_at = indices[-1] + 1
        copies = [copy.deepcopy(self.rows[index]) for index in indices]
        self.rows[insert_at:insert_at] = copies
        self._populate_results(redraw_plot=False)
        self._select_rows(range(insert_at, insert_at + len(copies)))
        self._show_top_notice("success", f"已复制新增 {len(copies)} 条分类数据", 2200)

    def toggle_mark_selected(self) -> None:
        indices = self._selected_rows()
        if not indices:
            return
        self._snapshot(redraw_plot=False)
        mark = not all(bool(self.rows[index].get("marked", False)) for index in indices)
        for index in indices:
            self.rows[index]["marked"] = mark
        self._populate_results(redraw_plot=False)
        self._select_rows(indices)
        action = "标记" if mark else "取消标记"
        self.statusChanged.emit("done", f"已{action} {len(indices)} 条数据")
        self._show_top_notice("success", f"已{action} {len(indices)} 条数据", 2200)

    def _selected_category(self) -> str | None:
        indices = self._selected_rows()
        if not indices:
            QMessageBox.information(self, "分类操作", "请先选择分类中的一条数据")
            return None
        return str(self.rows[indices[0]].get("category", "未分类"))

    def rename_selected_category(self) -> None:
        old_name = self._selected_category()
        if old_name is None:
            return
        new_name, ok = QInputDialog.getText(self, "重命名分类", "新分类名称：", text=old_name)
        new_name = new_name.strip()
        if not ok or not new_name or new_name == old_name:
            return
        self._snapshot()
        changed = 0
        for row in self.rows:
            if str(row.get("category", "未分类")) == old_name:
                row["category"] = new_name
                changed += 1
        if old_name in self.category_colors:
            self.category_colors[new_name] = self.category_colors.pop(old_name)
            self.repository.set("qt_category_colors", self.category_colors)
        self._populate_results()
        self.statusChanged.emit("done", f"分类已重命名 · {changed} 条")
        self._show_top_notice("success", f"分类已重命名为「{new_name}」· {changed} 条", 2400)

    def show_selected_category_stats(self) -> None:
        category = self._selected_category()
        if category is None:
            return
        rows = [row for row in self.rows if str(row.get("category", "未分类")) == category]
        groups = {group: sum(str(row.get("group", "")) == group for row in rows) for group in "ABCD"}
        confidences = [float(row.get("confidence", 0) or 0) for row in rows]
        average = sum(confidences) / len(confidences) if confidences else 0
        marked = sum(bool(row.get("marked", False)) for row in rows)
        QMessageBox.information(
            self, f"分类统计 · {category}",
            f"条目总数：{len(rows)}\n"
            f"A 组：{groups['A']}\nB 组：{groups['B']}\nC 组：{groups['C']}\nD 组：{groups['D']}\n"
            f"已标记：{marked}\n"
            f"平均置信度：{average:.1f}",
        )

    def change_selected_category_color(self) -> None:
        category = self._selected_category()
        if category is None:
            return
        current = QColor(self.category_colors.get(category, "#DDEBFF"))
        chosen = QColorDialog.getColor(current, self, f"分类颜色 · {category}")
        if not chosen.isValid():
            return
        self._snapshot()
        self.category_colors[category] = chosen.name()
        self.repository.set("qt_category_colors", self.category_colors)
        self._populate_results()
        self.statusChanged.emit("done", f"已更新分类“{category}”的颜色")
        self._show_top_notice("success", f"已更新分类「{category}」的颜色", 2400)

    def set_category_group(self, group: str) -> None:
        category = self._selected_category()
        if category is None:
            return
        targets = [row for row in self.rows if str(row.get("category", "未分类")) == category]
        changed = sum(str(row.get("group", "")) != group for row in targets)
        if not changed:
            self.statusChanged.emit("done", f"“{category}”已全部是 {group} 组")
            return
        if QMessageBox.question(
            self, "整类修改组值", f"将分类“{category}”中的 {len(targets)} 条数据全部改为 {group} 组吗？"
        ) != QMessageBox.StandardButton.Yes:
            return
        self._snapshot(redraw_plot=False)
        for row in targets:
            row["group"] = group
        self._populate_results(redraw_plot=False)
        self.statusChanged.emit("done", f"整类改组完成 · {changed} 条 → {group} 组")
        self._show_top_notice("success", f"整类改组完成 · {changed} 条 → {group} 组", 2400)

    def reset_to_parsed(self) -> None:
        if not self.parsed_snapshot:
            QMessageBox.information(self, "恢复初始状态", "当前没有可恢复的解析初始状态")
            return
        if self._capture_classifier_state() == self.parsed_snapshot:
            self.statusChanged.emit("done", "当前已经是解析初始状态")
            return
        if QMessageBox.question(
            self, "恢复初始状态", "确定放弃当前分类修改，恢复到本次 OCR／历史解析后的初始状态吗？"
        ) != QMessageBox.StandardButton.Yes:
            return
        self._snapshot()
        self._restore_classifier_state(self.parsed_snapshot)
        self.statusChanged.emit("done", f"已恢复解析初始状态 · {len(self.rows)} 行")
        self._show_top_notice("success", f"已恢复解析初始状态 · {len(self.rows)} 行", 2400)

    def _snapshot(
        self,
        thresholds: list[float] | None = None,
        curves: list[list[tuple[float, float]]] | None = None,
        redraw_plot: bool = True,
    ) -> None:
        if hasattr(self, "notice_undo_button") and self.notice_undo_button.isVisible():
            self.notice_undo_button.hide()
        self.undo_stack.append(
            self._capture_classifier_state(thresholds, curves, redraw_plot)
        )
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self) -> None:
        if not self.undo_stack:
            self._show_top_notice("warning", "当前没有可撤销的分类操作。", 2600)
            return
        target_state = self.undo_stack[-1]
        current_state = self._capture_classifier_state(
            redraw_plot=bool(target_state.get("_redraw_plot", True))
        )
        self.redo_stack.append(current_state)
        self._restore_classifier_state(self.undo_stack.pop())
        self._show_top_notice("info", "已撤销上一步分类操作。", 2600)

    def redo(self) -> None:
        if not self.redo_stack:
            return
        target_state = self.redo_stack[-1]
        self.undo_stack.append(self._capture_classifier_state(
            redraw_plot=bool(target_state.get("_redraw_plot", True))
        ))
        self._restore_classifier_state(self.redo_stack.pop())

    def _select_rows(self, indices) -> None:
        self.table.clearSelection()
        selection = self.table.selectionModel()
        if selection is None:
            return
        flags = QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
        for index in indices:
            if 0 <= int(index) < self.table.rowCount():
                selection.select(self.table.model().index(int(index), self.LABEL_COLUMN), flags)

    def _selected_rows(self) -> list[int]:
        model = self.table.selectionModel()
        selected = sorted({index.row() for index in model.selectedRows()}) if model else []
        if not selected and 0 <= self.table.currentRow() < len(self.rows):
            selected = [self.table.currentRow()]
        return selected

    def _activate_group_shortcut(self, group: str) -> None:
        if self.result_stack.currentIndex() != 1:
            return
        if self._classifier_cell_editor_has_focus():
            return
        self.set_selected_group(group)

    def move_selection_cursor(self, direction: int) -> None:
        if self.result_stack.currentIndex() != 1:
            return
        if self._classifier_cell_editor_has_focus():
            return
        row_count = self.table.rowCount()
        if row_count <= 0:
            return
        selected = self._selected_rows()
        if selected:
            current = selected[0] if direction < 0 else selected[-1]
        else:
            current = self.table.currentRow()
        if current < 0:
            target = 0
        else:
            target = max(0, min(row_count - 1, current + direction))
        self._selection_anchor_row = target
        self.table.blockSignals(True)
        self._select_rows([target])
        selection = self.table.selectionModel()
        if selection is not None:
            selection.setCurrentIndex(
                self.table.model().index(target, self.LABEL_COLUMN),
                QItemSelectionModel.SelectionFlag.NoUpdate,
            )
        self.table.blockSignals(False)
        self.table.viewport().update()
        item = self.table.item(target, self.LABEL_COLUMN)
        if item is not None:
            self.table.scrollToItem(item, QAbstractItemView.ScrollHint.EnsureVisible)
        self._sync_verification_from_table()

    def add_row(self) -> None:
        selected = self._selected_rows()
        reference = self.rows[selected[-1]] if selected else {}
        initial = {
            "label": "",
            "y": reference.get("y", 0),
            "x": reference.get("x", 0),
            "height": reference.get("height", 0),
            "confidence": 100,
            "group": reference.get("group", "B"),
            "category": reference.get("category", "手动添加"),
            "category_key": reference.get("category_key", "数据区"),
        }
        new_row, position = self._row_dialog("新增分类条目", initial, include_position=True)
        if new_row is None:
            return
        for key in ("_source_index", "_source_line", "_source_path", "_source_file", "_source_rect"):
            if key in reference:
                new_row[key] = copy.deepcopy(reference[key])
        self._snapshot(redraw_plot=False)
        if not selected or position == "end":
            insert_at = len(self.rows)
        elif position == "before":
            insert_at = selected[0]
        else:
            insert_at = selected[-1] + 1
        self.rows.insert(insert_at, new_row)
        self._refresh_table_after_row_change()
        self._select_rows([insert_at])
        self.table.setCurrentCell(insert_at, self.LABEL_COLUMN)
        self._sync_verification_from_table()
        message = f"添加成功：已新增条目「{new_row.get('label', '')}」（{new_row.get('group', 'B')} 组）"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2400)

    def delete_rows(self) -> None:
        indices = self._selected_rows()
        if not indices:
            return
        parent_widget = (
            self.verification_dialog
            if hasattr(self, "verification_dialog")
            and self.verification_dialog.isVisible()
            and self.verification_dialog.isActiveWindow()
            else self
        )
        if len(indices) == 1:
            target_label = str(self.rows[indices[0]].get("label", ""))
            prompt = f"确定删除当前条目「{target_label}」吗？"
        else:
            prompt = f"确定删除选中的 {len(indices)} 条数据吗？"
        if QMessageBox.question(parent_widget, "确认删除", prompt) != QMessageBox.StandardButton.Yes:
            return
        deleted_count = len(indices)
        deleted_label = str(self.rows[indices[0]].get("label", "")) if deleted_count == 1 else ""
        next_row = min(indices[0], max(0, len(self.rows) - deleted_count - 1))
        self._snapshot(redraw_plot=False)
        for index in reversed(indices):
            self.rows.pop(index)
        self._apply_classification_rules()
        self._refresh_table_after_row_change()
        if self.rows and 0 <= next_row < len(self.rows):
            self._select_rows([next_row])
            self.table.setCurrentCell(next_row, self.LABEL_COLUMN)
        self._sync_verification_from_table()
        message = (
            f"删除成功：已删除条目「{deleted_label}」"
            if deleted_count == 1
            else f"删除成功：已删除 {deleted_count} 条数据"
        )
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2400)

    def _swap_table_rows(self, first_row: int, second_row: int) -> None:
        first_items = [self.table.takeItem(first_row, column) for column in range(self.table.columnCount())]
        second_items = [self.table.takeItem(second_row, column) for column in range(self.table.columnCount())]
        for column, item in enumerate(second_items):
            if item is not None:
                self.table.setItem(first_row, column, item)
        for column, item in enumerate(first_items):
            if item is not None:
                self.table.setItem(second_row, column, item)

    def move_row(self, direction: int) -> None:
        indices = self._selected_rows()
        if not indices:
            QMessageBox.information(self, "提示", "请先选择要移动的数据")
            return
        if direction < 0 and indices[0] == 0:
            return
        if direction > 0 and indices[-1] == len(self.rows) - 1:
            return
        self._snapshot(redraw_plot=False)
        iteration = indices if direction < 0 else list(reversed(indices))
        affected_rows: set[int] = set()
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        for old in iteration:
            new = old + direction
            self.rows[old], self.rows[new] = self.rows[new], self.rows[old]
            self._swap_table_rows(old, new)
            affected_rows.update((old, new))
        for row_index in sorted(affected_rows):
            self.table.setCellWidget(
                row_index, self.GROUP_COLUMN,
                self._create_group_button(
                    row_index, str(self.rows[row_index].get("group", "B"))
                ),
            )
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.table.viewport().update()
        new_indices = [index + direction for index in indices]
        self._select_rows(new_indices)
        self.table.setCurrentCell(new_indices[0], self.LABEL_COLUMN)
        self._sync_verification_from_table()
        self._update_report()
        direction_text = "上移" if direction < 0 else "下移"
        if len(new_indices) == 1:
            moved_label = str(self.rows[new_indices[0]].get("label", ""))
            message = f"{direction_text}成功：「{moved_label}」已移至第 {new_indices[0] + 1} 行"
        else:
            message = f"{direction_text}成功：已{direction_text} {len(new_indices)} 条分类数据"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2000)

    def reorder_rows(self, indices: list[int], target: int) -> None:
        indices = sorted({index for index in indices if 0 <= index < len(self.rows)})
        if not indices:
            return
        moved = [self.rows[index] for index in indices]
        selected_set = set(indices)
        remainder = [row for index, row in enumerate(self.rows) if index not in selected_set]
        insert_at = max(0, min(len(remainder), target - sum(index < target for index in indices)))
        candidate = remainder[:insert_at] + moved + remainder[insert_at:]
        if candidate == self.rows:
            self._select_rows(indices)
            return
        self._snapshot(redraw_plot=False)
        self.rows = candidate
        self._populate_results(redraw_plot=False)
        self._select_rows(range(insert_at, insert_at + len(moved)))
        self.statusChanged.emit("done", f"已移动 {len(moved)} 条分类数据")
        self._show_top_notice("success", f"已移动 {len(moved)} 条分类数据", 2200)

    def merge_rows(self) -> None:
        indices = self._selected_rows()
        if len(indices) < 2:
            QMessageBox.information(self, "提示", "请至少选择两行进行合并")
            return
        self._snapshot(redraw_plot=False)
        chosen = [self.rows[index] for index in indices]
        merged = copy.deepcopy(chosen[0])
        merged["label"] = "".join(str(row["label"]) for row in chosen)
        merged["confidence"] = round(sum(float(row["confidence"]) for row in chosen) / len(chosen))
        merged["category"] = chosen[0].get("category", "未分类")
        for index in reversed(indices):
            self.rows.pop(index)
        self.rows.insert(indices[0], merged)
        self._apply_classification_rules()
        self._refresh_table_after_row_change()
        self._select_rows([indices[0]])
        self._show_top_notice("success", f"合并成功：已合并 {len(indices)} 行", 2200)

    def batch_set_selected_category(self) -> None:
        indices = self._selected_rows()
        if not indices:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("批量修改分类")
        dialog.setMinimumWidth(360)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        layout.addWidget(QLabel(f"将 {len(indices)} 条选中项的分类修改为："))
        combo = QComboBox()
        combo.setEditable(True)
        existing = list(dict.fromkeys(
            str(row.get("category", "")).strip()
            for row in self.rows if str(row.get("category", "")).strip()
        ))
        combo.addItems(existing)
        combo.setCurrentText("")
        layout.addWidget(combo)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(dialog.reject)
        confirm = QPushButton("确认")
        confirm.setObjectName("primary")
        confirm.clicked.connect(dialog.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        new_category = combo.currentText().strip()
        if not new_category:
            return
        self._snapshot(redraw_plot=False)
        self.table.blockSignals(True)
        for index in indices:
            self.rows[index]["category"] = new_category
            self.rows[index]["category_key"] = new_category
            item = self.table.item(index, self.CATEGORY_COLUMN)
            if item is not None:
                item.setText(new_category)
                item.setToolTip(new_category)
        self.table.blockSignals(False)
        self._refresh_table_after_row_change(set())
        self.statusChanged.emit("done", f"已将 {len(indices)} 条记录的分类修改为「{new_category}」")
        self._show_top_notice("success", f"已将 {len(indices)} 条记录的分类修改为「{new_category}」", 2400)
    def set_selected_group(self, group: str) -> None:
        indices = self._selected_rows()
        if not indices:
            return
        changed_indices = [
            index for index in indices if str(self.rows[index].get("group", "")) != group
        ]
        if not changed_indices:
            self.statusChanged.emit("done", f"选中数据已经全部是 {group} 组")
            return
        self._snapshot(redraw_plot=False)
        self.table.blockSignals(True)
        for index in changed_indices:
            self.rows[index]["group"] = group
            group_item = self.table.item(index, self.GROUP_COLUMN)
            if group_item is not None:
                group_item.setText(group)
            group_widget = self.table.cellWidget(index, self.GROUP_COLUMN)
            if isinstance(group_widget, GroupCellButton):
                group_widget.blockSignals(True)
                group_widget.setCurrentText(group)
                group_widget.blockSignals(False)
            label_item = self.table.item(index, self.LABEL_COLUMN)
            if label_item is not None and not self._font_style_for_label(str(self.rows[index].get("label", ""))):
                label_color = (
                    GROUP_C_GREEN if group == "C" else
                    GROUP_D_LIGHT_BLUE if group == "D" else
                    "#17191C"
                )
                label_item.setForeground(QColor(label_color))
        self.table.blockSignals(False)
        self.table.viewport().update()
        self._select_rows(indices)
        self._sync_verification_from_table()
        self._update_report()
        if len(changed_indices) == 1:
            message = f"修改成功：第 {changed_indices[0] + 1} 行已设为 {group} 组"
        else:
            message = f"修改成功：已将 {len(changed_indices)} 条数据设为 {group} 组"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2000)

    def classify_dividers(
        self,
        thresholds: list[float],
        curves: list[list[tuple[float, float]]],
        prev_thresholds: list[float] | None = None,
        prev_curves: list[list[tuple[float, float]]] | None = None,
    ) -> None:
        if not self.rows:
            return
        self._snapshot(prev_thresholds, prev_curves)
        self.plot.thresholds = sorted(float(value) for value in thresholds)
        self.plot.curves = copy.deepcopy(curves)
        # Dividers change only category assignments; keep existing table widgets intact.
        self._apply_classification_rules(reorder=False)
        self._sync_table_classifications()
        self._sort_table_by_category()
        self.plot.sync_row_styles(self.rows, self.category_colors)
        total_dividers = len(self.plot.thresholds) + len(self.plot.curves)
        y_values = [float(row.get("y", 0) or 0) for row in self.rows]
        categories = list(dict.fromkeys(str(row.get("category", "5")) for row in self.rows))
        if len(set(y_values)) <= 1 and not self.plot.curves:
            coordinate = f"Y={y_values[0]:g}" if y_values else "无坐标"
            self.statusChanged.emit(
                "error", f"无法按线分区：全部文字坐标相同（{coordinate}）"
            )
        elif len(categories) <= 1 and total_dividers:
            self.statusChanged.emit("done", "分割线未穿过文字坐标范围，当前仍为分类 5")
        else:
            self.statusChanged.emit(
                "done", f"已按 {total_dividers} 条分割线生成 {len(categories)} 个有效分类"
            )

    def _run_split_group_a(self) -> int:
        targets = sum(row.get("group") == "A" and len(str(row.get("label", ""))) > 2 for row in self.rows)
        if not targets:
            return 0
        output: list[dict[str, Any]] = []
        for row in self.rows:
            label = str(row.get("label", ""))
            if row.get("group") == "A" and len(label) > 2:
                first = copy.deepcopy(row)
                second = copy.deepcopy(row)
                first["label"] = label[:2]
                first["group"] = "A"
                second["label"] = label[2:]
                second["group"] = "C"
                second["x"] = float(second.get("x", 0)) + 10
                output.extend([first, second])
            else:
                output.append(row)
        self.rows = output
        return targets

    def _run_batch_cleanup(self) -> tuple[int, int, set[int]]:
        filters = [str(value) for value in (self.repository.get("filter_rules", []) or []) if str(value)]
        replacements = self.repository.get("replace_rules", []) or []
        presets = self.repository.get("space_presets", {}) or {}
        tokens: list[str] = []
        for preset in presets.values():
            raw = str(preset.get("custom_chars", "")) if isinstance(preset, dict) else ""
            tokens.extend(value for value in re.split(r"[|,\s，]+", raw) if len(value.strip()) == 2)
        changed = 0
        changed_row_ids: set[int] = set()
        previous_classifications = {
            id(row): (str(row.get("category", "")), str(row.get("category_key", "")))
            for row in self.rows
        }
        output = []
        for row in self.rows:
            original = str(row.get("label", ""))
            label = original
            for rule in replacements:
                if isinstance(rule, dict) and rule.get("find"):
                    label = label.replace(str(rule["find"]), str(rule.get("replace", "")))
            for token in tokens:
                label = label.replace(token, f"{token[0]} {token[1]}")
            for value in filters:
                label = label.replace(value, "")
            label = re.sub(r"\s+", " ", label).strip()
            if label != original:
                changed += 1
                changed_row_ids.add(id(row))
            if label:
                row["label"] = label
                row["group"] = self._group_for_label(label) if row.get("group") not in {"C", "D"} else row["group"]
                output.append(row)
        removed = len(self.rows) - len(output)
        self.rows = output
        # Cleanup does not move coordinates, so retain the existing row order.
        # This lets the table keep its cell widgets instead of recreating them.
        self._apply_classification_rules(reorder=False)
        for row in self.rows:
            if previous_classifications.get(id(row)) != (
                str(row.get("category", "")), str(row.get("category_key", ""))
            ):
                changed_row_ids.add(id(row))
        return changed, removed, changed_row_ids

    def split_group_a(self) -> None:
        targets = sum(row.get("group") == "A" and len(str(row.get("label", ""))) > 2 for row in self.rows)
        if not targets:
            self._show_top_notice("info", "拆分A组：没有需要拆分的 A 组项目", 2400)
            return
        self._snapshot(redraw_plot=False)
        self._run_split_group_a()
        self._refresh_table_after_row_change()
        message = f"拆分完成：已拆分 {targets} 个 A 组项目"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def batch_cleanup(self) -> None:
        if not self.rows:
            return
        self._snapshot(redraw_plot=False)
        changed, removed, changed_row_ids = self._run_batch_cleanup()
        self._refresh_table_after_row_change(changed_row_ids)
        message = f"批量整理完成：已修改 {changed} 条，移除空白项 {removed} 条"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 3200)

    def organize_rows(self) -> None:
        if not self.rows:
            return
        self._snapshot(redraw_plot=False)
        changed, removed, changed_row_ids = self._run_batch_cleanup()
        split_targets = self._run_split_group_a()
        self._refresh_table_after_row_change(None if split_targets else changed_row_ids)
        message = f"规整完成：整理修改 {changed} 条、移除空白 {removed} 条，拆分 {split_targets} 个 A 组"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 3200)

    def _swap_bc_max_chars(self) -> int:
        try:
            value = int(self.repository.get("swap_bc_max_chars", 6) or 6)
        except (TypeError, ValueError):
            value = 6
        return max(1, value)

    def _can_swap_prev_with_a(
        self, previous: dict[str, Any], current: dict[str, Any], max_chars: int
    ) -> bool:
        prev_group = str(previous.get("group", ""))
        if str(current.get("group", "")) != "A" or prev_group not in {"B", "C"}:
            return False
        if str(current.get("category", "")) != str(previous.get("category", "")):
            return False
        _, prev_label = self._split_blank_line_markers(str(previous.get("label", "")))
        if len(re.sub(r"\s+", "", prev_label)) >= max_chars:
            return False
        return float(current.get("y", 0) or 0) < float(previous.get("y", 0) or 0)

    def _run_swap_b_before_a_to_c(self) -> tuple[int, int]:
        """Swap an A-group row with the preceding same-category B/C row if A.y < prev.y and len(prev) < X.

        B-group rows are converted to C-group; C-group rows keep their group unchanged.
        Returns (total_swapped, b_to_c_count).
        """
        max_chars = self._swap_bc_max_chars()
        swapped = 0
        b_to_c = 0
        moved_ids: set[int] = set()
        for index in range(1, len(self.rows)):
            current = self.rows[index]
            previous = self.rows[index - 1]
            if id(previous) in moved_ids:
                continue
            if self._can_swap_prev_with_a(previous, current, max_chars):
                if str(previous.get("group", "")) == "B":
                    previous["group"] = "C"
                    b_to_c += 1
                self.rows[index - 1], self.rows[index] = current, previous
                moved_ids.add(id(previous))
                swapped += 1
        return swapped, b_to_c

    def _c_below_b_prefixes(self) -> list[str]:
        raw = str(self.repository.get("c_below_b_prefixes", "") or "").strip()
        if not raw:
            return []
        return [token for token in re.split(r"[|,\s，、;；]+", raw) if token]

    def _can_convert_b_below_c(
        self,
        previous: dict[str, Any],
        current: dict[str, Any],
        following: dict[str, Any],
        prefixes: list[str],
    ) -> bool:
        if not prefixes:
            return False
        category = str(current.get("category", ""))
        if (
            str(previous.get("group", "")) != "C"
            or str(current.get("group", "")) != "B"
            or str(previous.get("category", "")) != category
            or str(following.get("category", "")) != category
        ):
            return False
        _, next_label = self._split_blank_line_markers(str(following.get("label", "")))
        stripped = next_label.strip()
        return any(stripped.startswith(prefix) for prefix in prefixes)

    def _run_convert_b_below_c_by_prefix(self) -> int:
        """Convert a same-category B-group row below a C-group row to C if the following row starts with X."""
        prefixes = self._c_below_b_prefixes()
        if not prefixes or len(self.rows) < 3:
            return 0
        converted = 0
        for index in range(1, len(self.rows) - 1):
            if self._can_convert_b_below_c(
                self.rows[index - 1], self.rows[index], self.rows[index + 1], prefixes
            ):
                self.rows[index]["group"] = "C"
                converted += 1
        return converted

    def swap_b_before_a_to_c(self) -> None:
        if len(self.rows) < 2:
            return
        max_chars = self._swap_bc_max_chars()
        has_swap = any(
            self._can_swap_prev_with_a(self.rows[i - 1], self.rows[i], max_chars)
            for i in range(1, len(self.rows))
        )
        if not has_swap:
            self._show_top_notice(
                "info", f"按 Y 调换：没有满足条件的条目（同分类且字数 < {max_chars}）", 2600
            )
            return
        self._snapshot(redraw_plot=False)
        swapped, b_to_c = self._run_swap_b_before_a_to_c()
        self._populate_results(redraw_plot=False)
        c_kept = swapped - b_to_c
        details = []
        if b_to_c:
            details.append(f"{b_to_c} 条 B 组改为 C 组")
        if c_kept:
            details.append(f"{c_kept} 条 C 组保持不变")
        message = f"按 Y 调换完成：共调换 {swapped} 处（{'，'.join(details)}）"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def convert_b_below_c_by_prefix(self) -> None:
        if len(self.rows) < 3:
            return
        prefixes = self._c_below_b_prefixes()
        if not prefixes:
            self._show_top_notice(
                "info", "请先在「设置 → 应用设置」中填写「C 下 B→C 下一条开头字」", 3000
            )
            return
        has_prefix = any(
            self._can_convert_b_below_c(
                self.rows[i - 1], self.rows[i], self.rows[i + 1], prefixes
            )
            for i in range(1, len(self.rows) - 1)
        )
        if not has_prefix:
            self._show_top_notice(
                "info", f"C 下转 C：没有满足条件的 B 组条目（下一条开头字：{'、'.join(prefixes)}）", 2600
            )
            return
        self._snapshot(redraw_plot=False)
        converted = self._run_convert_b_below_c_by_prefix()
        self._populate_results(redraw_plot=False)
        message = f"C 下转 C 完成：已将 {converted} 条 B 组改为 C 组"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def _run_classify_bc_by_a_bottom(self) -> tuple[int, int]:
        """Within each category, classify B/C rows below an A row using row.y vs (A.y + A.height).

        row.y > A.y + A.height -> C; row.y < A.y + A.height -> B; D rows are untouched.
        Returns (b_to_c_count, c_to_b_count).
        """
        b_to_c = 0
        c_to_b = 0
        current_category: str | None = None
        current_a_bottom: float | None = None
        for row in self.rows:
            category = str(row.get("category", ""))
            if category != current_category:
                current_category = category
                current_a_bottom = None
            group = str(row.get("group", ""))
            if group == "A":
                current_a_bottom = (
                    float(row.get("y", 0) or 0) + float(row.get("height", 0) or 0)
                )
                continue
            if current_a_bottom is None or group not in {"B", "C"}:
                continue
            row_y = float(row.get("y", 0) or 0)
            if row_y > current_a_bottom and group != "C":
                row["group"] = "C"
                b_to_c += 1
            elif row_y < current_a_bottom and group != "B":
                row["group"] = "B"
                c_to_b += 1
        return b_to_c, c_to_b

    def classify_bc_by_a_bottom(self) -> None:
        if len(self.rows) < 2:
            return
        # Dry-check whether any row will change before taking an undo snapshot.
        current_category: str | None = None
        current_a_bottom: float | None = None
        will_change = False
        for row in self.rows:
            category = str(row.get("category", ""))
            if category != current_category:
                current_category = category
                current_a_bottom = None
            group = str(row.get("group", ""))
            if group == "A":
                current_a_bottom = (
                    float(row.get("y", 0) or 0) + float(row.get("height", 0) or 0)
                )
                continue
            if current_a_bottom is None or group not in {"B", "C"}:
                continue
            row_y = float(row.get("y", 0) or 0)
            if (row_y > current_a_bottom and group != "C") or (
                row_y < current_a_bottom and group != "B"
            ):
                will_change = True
                break
        if not will_change:
            self._show_top_notice("info", "按 A 底边划分：没有需要改组的 B/C 条目", 2600)
            return
        self._snapshot(redraw_plot=False)
        b_to_c, c_to_b = self._run_classify_bc_by_a_bottom()
        self._populate_results(redraw_plot=False)
        details = []
        if b_to_c:
            details.append(f"{b_to_c} 条 B→C")
        if c_to_b:
            details.append(f"{c_to_b} 条 C→B")
        message = f"按 A 底边划分完成：{'，'.join(details)}"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def _a_sort_x_height_factor(self) -> float:
        try:
            value = float(self.repository.get("a_sort_x_height_factor", 0.5))
        except (TypeError, ValueError):
            value = 0.5
        return max(0.0, min(1.0, value))

    def _run_sort_rows_by_x_desc_with_a_offset(self) -> tuple[bool, float]:
        """Sort rows within each category by effective X descending (A rows use x + factor * height)."""
        factor = self._a_sort_x_height_factor()
        if len(self.rows) < 2:
            return False, factor

        def sort_key(row: dict[str, Any]) -> tuple[float, float]:
            px = float(row.get("x", 0) or 0)
            py = float(row.get("y", 0) or 0)
            if str(row.get("group", "")) == "A":
                px += factor * float(row.get("height", 0) or 0)
            return (-px, py)

        # Preserve existing category block order; sort only within each contiguous category block.
        reordered: list[dict[str, Any]] = []
        block_start = 0
        while block_start < len(self.rows):
            cat = str(self.rows[block_start].get("category", ""))
            block_end = block_start + 1
            while block_end < len(self.rows) and str(self.rows[block_end].get("category", "")) == cat:
                block_end += 1
            reordered.extend(sorted(self.rows[block_start:block_end], key=sort_key))
            block_start = block_end

        changed = [id(r) for r in reordered] != [id(r) for r in self.rows]
        if changed:
            self.rows = reordered
        return changed, factor

    def sort_rows_by_x_desc_with_a_offset(self) -> None:
        if len(self.rows) < 2:
            return
        before_ids = [id(r) for r in self.rows]
        factor = self._a_sort_x_height_factor()

        def sort_key(row: dict[str, Any]) -> tuple[float, float]:
            px = float(row.get("x", 0) or 0)
            py = float(row.get("y", 0) or 0)
            if str(row.get("group", "")) == "A":
                px += factor * float(row.get("height", 0) or 0)
            return (-px, py)

        preview_ids: list[int] = []
        block_start = 0
        while block_start < len(self.rows):
            cat = str(self.rows[block_start].get("category", ""))
            block_end = block_start + 1
            while block_end < len(self.rows) and str(self.rows[block_end].get("category", "")) == cat:
                block_end += 1
            preview_ids.extend(id(r) for r in sorted(self.rows[block_start:block_end], key=sort_key))
            block_start = block_end

        if preview_ids == before_ids:
            self._show_top_notice(
                "info", f"按 X 重排：当前顺序已符合规则（A 组偏移 +{factor:g}×height）", 2600
            )
            return
        self._snapshot(redraw_plot=False)
        self._run_sort_rows_by_x_desc_with_a_offset()
        self._populate_results(redraw_plot=False)
        message = f"按 X 从大到小重排完成（A 组偏移 +{factor:g}×height）"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def _short_b_after_a_indices(self, max_chars: int) -> list[int]:
        """Find indices of B rows at +1 and +2 after an A row (same category, no intervening A) with len < max_chars."""
        targets: list[int] = []
        seen: set[int] = set()
        total = len(self.rows)
        for index, row in enumerate(self.rows):
            if str(row.get("group", "")) != "A":
                continue
            category = str(row.get("category", ""))
            for offset in (1, 2):
                next_idx = index + offset
                if next_idx >= total:
                    break
                candidate = self.rows[next_idx]
                if str(candidate.get("category", "")) != category:
                    break
                cand_group = str(candidate.get("group", ""))
                if cand_group == "A":
                    break
                if cand_group == "B" and next_idx not in seen:
                    _, label = self._split_blank_line_markers(str(candidate.get("label", "")))
                    if len(re.sub(r"\s+", "", label)) < max_chars:
                        targets.append(next_idx)
                        seen.add(next_idx)
        return targets

    def _run_convert_short_b_after_a_to_c(self) -> int:
        max_chars = self._swap_bc_max_chars()
        targets = self._short_b_after_a_indices(max_chars)
        for idx in targets:
            self.rows[idx]["group"] = "C"
        return len(targets)

    def convert_short_b_after_a_to_c(self) -> None:
        if len(self.rows) < 2:
            return
        max_chars = self._swap_bc_max_chars()
        if not self._short_b_after_a_indices(max_chars):
            self._show_top_notice(
                "info", f"A 后短 B 转 C：没有满足条件的条目（同分类且字数 < {max_chars}）", 2600
            )
            return
        self._snapshot(redraw_plot=False)
        converted = self._run_convert_short_b_after_a_to_c()
        self._populate_results(redraw_plot=False)
        message = f"A 后短 B 转 C 完成：已将 {converted} 条 B 组改为 C 组（字数 < {max_chars}）"
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def organize_c_group(self) -> None:
        if len(self.rows) < 2:
            return
        max_chars = self._swap_bc_max_chars()
        previous_state = self._capture_classifier_state(redraw_plot=False)
        reordered, factor = self._run_sort_rows_by_x_desc_with_a_offset()
        converted = self._run_convert_short_b_after_a_to_c()
        if not reordered and not converted:
            self._show_top_notice(
                "info",
                f"归C：当前顺序与分组已满足条件（偏移 +{factor:g}×height，字数 < {max_chars}）",
                2600,
            )
            return
        if hasattr(self, "notice_undo_button") and self.notice_undo_button.isVisible():
            self.notice_undo_button.hide()
        self.undo_stack.append(previous_state)
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._populate_results(redraw_plot=False)
        parts: list[str] = []
        if reordered:
            parts.append(f"X 重排（A 组 +{factor:g}×height）")
        if converted:
            parts.append(f"将 {converted} 条短 B 组改为 C 组（字数 < {max_chars}）")
        message = "归C 完成：" + "，".join(parts)
        self.statusChanged.emit("done", message)
        self._show_top_notice("success", message, 2800)

    def _report_export_filename(self, suffix: str) -> str:
        book_name = self.book_name.text().strip() or "未命名书籍"
        safe_book_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", book_name).rstrip(". ")
        safe_book_name = safe_book_name or "未命名书籍"
        return f"{safe_book_name}{self.book_page.value() - 1}{suffix}"

    def _direct_export_path(self, filename: str) -> Path | None:
        configured = str(self.repository.get("export_save_path", "") or "").strip()
        if not configured:
            QMessageBox.warning(
                self, "未设置导出目录", "请先在“设置”中配置导出文件目录。"
            )
            return None
        directory = Path(configured).expanduser()
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            QMessageBox.critical(self, "导出目录不可用", str(exc))
            return None
        return directory / filename

    def _show_file_toast(self, path: str | Path, title: str = "导出成功") -> None:
        previous = getattr(self, "_export_toast", None)
        if previous is not None:
            previous.close()
            previous.deleteLater()
        export_path = Path(path)
        host = self.window()
        toast = QFrame(host)
        toast.setObjectName("exportToast")
        toast.setFixedWidth(400)
        toast.setStyleSheet(
            "QFrame#exportToast { background:#ECFDF5;border:1px solid #A7E8CC;"
            "border-radius:12px; }"
            "QLabel { background:transparent;border:0; }"
            "QPushButton { background:#FFFFFF;color:#137A4A;border:1px solid #A7E8CC;"
            "min-height:30px;padding:0 10px; }"
        )
        toast_layout = QHBoxLayout(toast)
        toast_layout.setContentsMargins(14, 12, 12, 12)
        icon = QLabel("✓")
        icon.setStyleSheet("color:#16A269;font-size:24px;font-weight:700;")
        message = QLabel(
            f"<b>{title}</b><br>{export_path.name}<br>"
            f"<span style='color:#5F6B66'>{export_path.parent}</span>"
        )
        message.setWordWrap(True)
        open_button = QPushButton("打开目录")
        open_button.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(export_path.parent)))
        )
        toast_layout.addWidget(icon)
        toast_layout.addWidget(message, 1)
        toast_layout.addWidget(open_button)
        toast.adjustSize()
        toast.move(
            max(12, host.width() - toast.width() - 24),
            max(12, host.height() - toast.height() - 24),
        )
        toast.show()
        toast.raise_()
        timer = QTimer(toast)
        timer.setSingleShot(True)
        timer.timeout.connect(toast.close)
        timer.start(4200)
        toast._close_timer = timer
        self._export_toast = toast

    def export_txt(self) -> None:
        content = self._report_source_text()
        if not content.strip():
            QMessageBox.warning(self, "无法导出", "当前文本报告为空。")
            return
        path = self._direct_export_path(self._report_export_filename(".txt"))
        if path is None:
            return
        try:
            path.write_text(content, encoding="utf-8")
            self.repository.save_export_record(str(path), content)
            self.statusChanged.emit("done", f"文本报告已导出 · {path.name}")
            self._show_file_toast(path)
        except Exception as exc:
            QMessageBox.critical(self, "导出失败", str(exc))

    @staticmethod
    def _merge_adjacent_report_entries(
        entries: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """Merge only consecutive entries with the same category and group.
        
        Exception: Group A entries are never merged - each A entry stays in its own row.
        """
        merged_entries: list[dict[str, str]] = []
        for entry in entries:
            category = str(entry.get("category", ""))
            name = str(entry.get("name", ""))
            group = str(entry.get("group", ""))
            blank_lines = max(0, int(entry.get("blank_lines_before", 0) or 0))
            
            # A组记录永远不合并，每条独占一行
            if group == "A":
                merged_entries.append({
                    "category": category,
                    "name": name,
                    "group": group,
                })
            elif (
                merged_entries
                and merged_entries[-1]["category"] == category
                and merged_entries[-1]["group"] == group
            ):
                merged_entries[-1]["name"] += "\n" * (blank_lines + 1) + name
            else:
                merged_entries.append({
                    "category": category,
                    "name": name,
                    "group": group,
                })
        return merged_entries

    def show_excel_export_menu(self) -> None:
        """显示Excel导出格式选择菜单"""
        menu = QMenu(self)

        default_format = self._default_excel_export_format()
        default_action = menu.addAction(
            f"按默认格式导出：{EXCEL_EXPORT_FORMAT_SHORT_NAMES[default_format]}"
        )
        default_action.triggered.connect(lambda: self.export_report_excel())
        menu.addSeparator()

        action1 = menu.addAction(EXCEL_EXPORT_FORMAT_NAMES["standard"])
        action1.triggered.connect(lambda: self.export_report_excel("standard"))

        action2 = menu.addAction(EXCEL_EXPORT_FORMAT_NAMES["grouped"])
        action2.triggered.connect(lambda: self.export_report_excel("grouped"))

        # 在按钮下方显示菜单
        button = self.sender()
        if isinstance(button, QPushButton):
            menu.exec(button.mapToGlobal(QPoint(0, button.height())))
        else:
            menu.exec(QCursor.pos())

    def _default_excel_export_format(self) -> str:
        configured = str(self.repository.get("excel_export_format", "grouped") or "grouped")
        return configured if configured in EXCEL_EXPORT_FORMAT_NAMES else "grouped"

    def export_report_excel(self, export_format: str | None = None) -> None:
        """导出Excel，支持多种格式

        Args:
            export_format: "standard" 或 "grouped"；省略时使用设置中的默认格式
        """
        if export_format not in EXCEL_EXPORT_FORMAT_NAMES:
            export_format = self._default_excel_export_format()
        entries = self._parse_report_entries()
        if not entries:
            QMessageBox.warning(self, "无法导出", "当前报告中没有可导出的条目。")
            return
        
        if export_format == "grouped":
            self._export_excel_grouped_format(entries)
        else:
            self._export_excel_standard_format(entries)

    def _export_excel_standard_format(self, entries: list[dict[str, Any]]) -> None:
        """标准格式：分类 | 名称 | 组值"""
        issues = []
        for index, entry in enumerate(entries, start=1):
            style = self._font_style_for_label(entry["name"]) or {}
            if self._is_red_color(style.get("color", "")) and entry["group"] != "A":
                issues.append(f"第 {index} 行：{entry['name']}（组 {entry['group']}）")
        if issues:
            preview = "\n".join(issues[:12])
            if len(issues) > 12:
                preview += f"\n……还有 {len(issues) - 12} 行"
            result = QMessageBox.question(
                self, "导出前检查",
                f"发现 {len(issues)} 行名称按规则显示为红色，但组值不是 A：\n\n{preview}\n\n是否继续导出？"
            )
            if result != QMessageBox.StandardButton.Yes:
                return
        path = self._direct_export_path(self._report_export_filename(".xlsx"))
        if path is None:
            return
        try:
            import pandas as pd

            # A later non-adjacent run with the same values remains a new row.
            merged_entries = self._merge_adjacent_report_entries(entries)

            frame = pd.DataFrame([
                {"分类": entry["category"], "名称": entry["name"], "组值": entry["group"]}
                for entry in merged_entries
            ])
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                frame.to_excel(writer, index=False)
                sheet = writer.sheets["Sheet1"]
                from openpyxl.styles import Alignment, Font

                for cell in sheet[1]:
                    cell.font = Font(bold=True)
                for row_cells in sheet.iter_rows():
                    for cell in row_cells:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
                for column, width in {"A": 14, "B": 60, "C": 10}.items():
                    sheet.column_dimensions[column].width = width
                for row_number, entry in enumerate(merged_entries, start=2):
                    line_count = max(1, entry["name"].count("\n") + 1)
                    sheet.row_dimensions[row_number].height = max(20, line_count * 18)
            self.repository.save_export_record(str(path), self._report_source_text())
            self.save_classifier_history(notify=False)
            self.statusChanged.emit(
                "done", f"报告 Excel 已导出（标准格式） · {len(entries)} 条合并为 {len(merged_entries)} 组"
            )
            self._show_file_toast(path)
        except Exception as exc:
            QMessageBox.critical(self, "导出失败", str(exc))

    def _grouped_excel_rows(self, entries: list[dict[str, Any]]) -> list[dict[str, str]]:
        """Build the rows shared by the grouped Excel export and its preview."""
        grouped_rows: list[dict[str, str]] = []
        current_row = {
            "辈分": "", "t1(A组)": "", "t2(C组)": "", "t3(B组)": "", "d(D组)": "",
        }
        def _append_cell(existing: str, text_value: str, blanks: int) -> str:
            if existing:
                return existing + ("\n" * (blanks + 1)) + text_value
            return ("\n" * blanks) + text_value

        for entry in entries:
            group = str(entry.get("group", ""))
            name = str(entry.get("name", ""))
            category = str(entry.get("category", ""))
            blanks = max(0, int(entry.get("blank_lines_before", 0) or 0))
            if group == "A":
                # The first A group claims any preceding C/B/D values, matching the export layout.
                if current_row["t1(A组)"]:
                    grouped_rows.append(current_row.copy())
                    current_row = {
                        "辈分": "", "t1(A组)": "", "t2(C组)": "", "t3(B组)": "", "d(D组)": "",
                    }
                current_row["辈分"] = category
                current_row["t1(A组)"] = ("\n" * blanks) + name
            elif group == "C":
                current_row["t2(C组)"] = _append_cell(current_row["t2(C组)"], name, blanks)
            elif group == "B":
                current_row["t3(B组)"] = _append_cell(current_row["t3(B组)"], name, blanks)
            elif group == "D":
                current_row["d(D组)"] = _append_cell(current_row["d(D组)"], name, blanks)
        if any(current_row.values()):
            grouped_rows.append(current_row.copy())
        return grouped_rows

    def _export_excel_grouped_format(self, entries: list[dict[str, Any]]) -> None:
        """分组格式：辈分 | t1(A组) | t2(C组) | t3(B组) | d(D组)
        
        每遇到一个A组就新建一行，同一行的C、B、D组填入对应列
        辈分使用软件中的分类值；各组内容保持文本报告中的原始文本和换行。
        因此 D 组名称中已有的 | 会原样导出，导出过程不会自行添加 |。
        """
        path = self._direct_export_path(self._report_export_filename("_分组格式.xlsx"))
        if path is None:
            return
        
        try:
            import pandas as pd
            from openpyxl.styles import Alignment, Font, Border, Side
            
            grouped_rows = self._grouped_excel_rows(entries)
            
            if not grouped_rows:
                QMessageBox.warning(self, "导出失败", "没有可导出的数据（至少需要一个A组记录）")
                return
            
            # 创建DataFrame
            frame = pd.DataFrame(grouped_rows)
            
            # 写入Excel
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                frame.to_excel(writer, index=False)
                sheet = writer.sheets["Sheet1"]
                
                # 设置样式
                thin_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                
                # 表头样式
                for cell in sheet[1]:
                    cell.font = Font(bold=True, size=11)
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                    cell.border = thin_border
                
                # 数据单元格样式和边框
                for row_cells in sheet.iter_rows(min_row=2):
                    for cell in row_cells:
                        cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
                        cell.border = thin_border
                
                # 设置列宽
                sheet.column_dimensions["A"].width = 6   # 辈分
                sheet.column_dimensions["B"].width = 20  # t1(A组)
                sheet.column_dimensions["C"].width = 30  # t2(C组)
                sheet.column_dimensions["D"].width = 30  # t3(B组)
                sheet.column_dimensions["E"].width = 30  # d(D组)
                
                # 动态设置行高
                for row_number in range(2, len(grouped_rows) + 2):
                    max_lines = 1
                    for col in ["B", "C", "D", "E"]:
                        cell_value = str(sheet[f"{col}{row_number}"].value or "")
                        lines = max(1, cell_value.count("\n") + 1)
                        max_lines = max(max_lines, lines)
                    sheet.row_dimensions[row_number].height = max(20, max_lines * 18)
            
            self.repository.save_export_record(str(path), self._report_source_text())
            self.save_classifier_history(notify=False)
            self.statusChanged.emit(
                "done", f"报告 Excel 已导出（分组格式） · {len(entries)} 条 → {len(grouped_rows)} 行"
            )
            self._show_file_toast(path)
            
        except Exception as exc:
            QMessageBox.critical(self, "导出失败", str(exc))

    def show_export_history(self) -> None:
        ExportHistoryDialog(self.repository, self).exec()

    def convert_report(self, mode: str) -> None:
        try:
            import opencc
            converter = opencc.OpenCC(mode)
            source_text = self._report_source_text()
            converted = converter.convert(source_text)
            if converted != source_text:
                self._replace_report_text(converted)
            mode_label = "繁转简" if mode == "t2s" else "简转繁"
            self.statusChanged.emit("done", f"{mode_label}完成")
            self._show_top_notice("success", f"{mode_label}完成", 2200)
        except ImportError:
            QMessageBox.warning(self, "缺少组件", "请安装 opencc-python-reimplemented")

    def merge_images(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "选择要拼接的图片", "", "图片 (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)")
        if len(paths) < 2:
            if paths:
                QMessageBox.warning(self, "提示", "请至少选择两张图片进行拼接")
            return
        try:
            images = []
            for path in paths:
                reader = QImageReader(path)
                reader.setAutoTransform(True)
                image = reader.read()
                if image.isNull():
                    raise OSError(f"无法读取图片：{path}\n{reader.errorString()}")
                images.append(QPixmap.fromImage(image))
            dialog = MergePreviewDialog(
                self.repository, images, "file", paths, self.mode, False, self
            )
            if dialog.exec() == QDialog.DialogCode.Accepted and dialog.output_path:
                self.mode = dialog.selected_mode
                self.mode_buttons[self.mode].setChecked(True)
                self.set_files([dialog.output_path])
                self._show_file_toast(dialog.output_path, "图片拼接成功")
                self.statusChanged.emit("done", f"拼接图片已导入 · {dialog.merged.width()}×{dialog.merged.height()}")
        except Exception as exc:
            QMessageBox.critical(self, "拼接失败", str(exc))

    def crop_image(self) -> None:
        start_dir = str(Path(self.paths[0]).parent) if self.paths else ""
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择要裁剪的图片",
            start_dir,
            "图片 (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)",
        )
        if not paths:
            return
        try:
            crop_dialog = MultiCropDialog(paths, self)
            if crop_dialog.exec() != QDialog.DialogCode.Accepted:
                return
            if not crop_dialog.result_images:
                QMessageBox.warning(self, "无法裁剪", "请至少框选一个裁剪区域")
                return
            preview = MergePreviewDialog(
                self.repository,
                crop_dialog.result_images,
                "crop",
                paths,
                self.mode,
                False,
                self,
            )
            if preview.exec() == QDialog.DialogCode.Accepted and preview.output_path:
                self.mode = preview.selected_mode
                self.mode_buttons[self.mode].setChecked(True)
                self.set_files([preview.output_path])
                self._show_file_toast(preview.output_path, "裁剪拼接成功")
                self.statusChanged.emit(
                    "done",
                    f"裁剪拼接已导入 · {len(crop_dialog.result_images)} 个区域",
                )
        except Exception as exc:
            QMessageBox.critical(self, "裁剪失败", str(exc))

    def capture_screen(self) -> None:
        window = self.window()
        window.hide()

        def do_capture() -> None:
            overlay = ContinuousScreenshotOverlay()
            result = overlay.exec()
            captures = [QPixmap(image) for image in overlay.captures]
            window.show()
            window.raise_()
            window.activateWindow()
            if result != QDialog.DialogCode.Accepted or not captures:
                return
            session = ScreenshotSessionDialog(window)
            session.load_captures(captures)
            if session.exec() != QDialog.DialogCode.Accepted:
                return
            preview = MergePreviewDialog(
                self.repository, session.captures, "screenshot", [], self.mode, True, self
            )
            if preview.exec() == QDialog.DialogCode.Accepted and preview.output_path:
                self.mode = preview.selected_mode
                self.mode_buttons[self.mode].setChecked(True)
                self.set_files([preview.output_path])
                self._show_file_toast(preview.output_path, "截图拼接成功")
                self.statusChanged.emit("done", f"截图拼接已导入 · {len(session.captures)} 张")

        QTimer.singleShot(350, do_capture)


class HomeMonthlyChart(FigureCanvasQTAgg):
    """Current-month grouped stacked bars used by the home dashboard."""

    SERIES = [
        ("accurate_api", "高精度接口", "#0F5CC0"),
        ("accurate_cache", "高精度缓存", "#38BDF8"),
        ("general_api", "通用接口", "#7C3AED"),
        ("general_cache", "通用缓存", "#A78BFA"),
    ]

    def __init__(self) -> None:
        self.figure = Figure(figsize=(9, 3.3), dpi=100, facecolor="white")
        self.axes = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.setMinimumHeight(280)
        self.rows: list[dict[str, Any]] = []
        self.annotation = None
        self.mpl_connect("motion_notify_event", self._hovered)

    def render(self, stats: dict[str, Any], month: str) -> None:
        self.axes.clear()
        today = datetime.now()
        # 当前月月初也保留 15 天的横轴空间，15 日后随日期逐日增加。
        day_count = max(15, today.day) if month == today.strftime("%Y-%m") else 31
        self.rows = []
        for day_number in range(1, day_count + 1):
            date_key = f"{month}-{day_number:02d}"
            day_data = stats.get(date_key, {}) or {}
            accurate = day_data.get("accurate", {}) or {}
            general = day_data.get("general", {}) or {}
            self.rows.append({
                "date": date_key,
                "label": str(day_number),
                "accurate_api": int(accurate.get("success", 0) or 0),
                "accurate_cache": int(accurate.get("cached", 0) or 0),
                "general_api": int(general.get("success", 0) or 0),
                "general_cache": int(general.get("cached", 0) or 0),
            })

        xs = list(range(len(self.rows)))
        bar_width = .34
        accurate_xs = [value - bar_width / 2 for value in xs]
        general_xs = [value + bar_width / 2 for value in xs]
        accurate_api = [row["accurate_api"] for row in self.rows]
        accurate_cache = [row["accurate_cache"] for row in self.rows]
        general_api = [row["general_api"] for row in self.rows]
        general_cache = [row["general_cache"] for row in self.rows]
        self.axes.bar(
            accurate_xs, accurate_api, bar_width, color="#0F5CC0",
            edgecolor="white", linewidth=.5,
            label=f"高精度接口（{sum(accurate_api)}）",
        )
        self.axes.bar(
            accurate_xs, accurate_cache, bar_width, bottom=accurate_api,
            color="#38BDF8", edgecolor="white", linewidth=.5,
            label=f"高精度缓存（{sum(accurate_cache)}）",
        )
        self.axes.bar(
            general_xs, general_api, bar_width, color="#7C3AED",
            edgecolor="white", linewidth=.5,
            label=f"通用接口（{sum(general_api)}）",
        )
        self.axes.bar(
            general_xs, general_cache, bar_width, bottom=general_api,
            color="#A78BFA", edgecolor="white", linewidth=.5,
            label=f"通用缓存（{sum(general_cache)}）",
        )

        self.axes.set_axis_on()
        self.axes.set_ylabel("次数", fontsize=9)
        self.axes.set_ylim(bottom=0)
        current_top = self.axes.get_ylim()[1]
        self.axes.set_ylim(0, max(1, current_top * 1.18))
        if self.rows:
            self.axes.set_xlim(-.7, len(self.rows) - .3)
        self.axes.yaxis.get_major_locator().set_params(integer=True)
        self.axes.grid(True, axis="y", linestyle="--", linewidth=.7, alpha=.22)
        self.axes.set_axisbelow(True)
        self.axes.spines[["top", "right"]].set_visible(False)
        self.axes.spines[["left", "bottom"]].set_color("#CBD5E1")
        tick_step = max(1, len(self.rows) // 10)
        tick_positions = list(range(0, len(self.rows), tick_step))
        if self.rows and tick_positions[-1] != len(self.rows) - 1:
            tick_positions.append(len(self.rows) - 1)
        self.axes.set_xticks(tick_positions)
        self.axes.set_xticklabels(
            [self.rows[index]["label"] for index in tick_positions], fontsize=8
        )
        self.axes.set_xlabel(f"{month}（日）", fontsize=9)
        self.axes.legend(loc="upper left", frameon=False, ncol=4, fontsize=8)
        if not any(
            row[key]
            for row in self.rows
            for key, _label, _color in self.SERIES
        ):
            self.axes.text(
                .5, .5, "本月暂无调用数据", ha="center", va="center",
                color="#9CA3AF", transform=self.axes.transAxes, fontsize=12,
            )
        self.annotation = self.axes.annotate(
            "", xy=(0, 0), xytext=(12, 14), textcoords="offset points",
            bbox={"boxstyle": "round,pad=.45", "fc": "white", "ec": "#CBD5E1"},
            fontsize=9, annotation_clip=False, zorder=20,
        )
        self.annotation.set_visible(False)
        self.figure.tight_layout(pad=1.2)
        self.draw_idle()

    def _hovered(self, event) -> None:
        if self.annotation is None:
            return
        if event.inaxes != self.axes or event.xdata is None or not self.rows:
            if self.annotation.get_visible():
                self.annotation.set_visible(False)
                self.draw_idle()
            return
        index = int(round(event.xdata))
        if not 0 <= index < len(self.rows) or abs(event.xdata - index) > .45:
            if self.annotation.get_visible():
                self.annotation.set_visible(False)
                self.draw_idle()
            return
        row = self.rows[index]
        accurate_total = row["accurate_api"] + row["accurate_cache"]
        general_total = row["general_api"] + row["general_cache"]
        bar_top = max(accurate_total, general_total)
        self.annotation.xy = (index, bar_top)
        y_min, y_max = self.axes.get_ylim()
        near_top = bar_top >= y_min + (y_max - y_min) * .68
        near_right = index >= len(self.rows) - 2
        self.annotation.set_position((
            -12 if near_right else 12,
            -14 if near_top else 14,
        ))
        self.annotation.set_horizontalalignment("right" if near_right else "left")
        self.annotation.set_verticalalignment("top" if near_top else "bottom")
        self.annotation.set_text(
            f"{row['date']}\n"
            f"高精度：接口 {row['accurate_api']} / 缓存 {row['accurate_cache']}\n"
            f"通用：接口 {row['general_api']} / 缓存 {row['general_cache']}"
        )
        self.annotation.set_visible(True)
        self.draw_idle()


def _home_stat_pixmap(kind: str, color: str, size: int = 22) -> QPixmap:
    """Draw crisp HiDPI vector icons for the home dashboard summary cards."""
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(float(dpr))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    scale = size / 24.0
    painter.scale(scale, scale)

    accent = QColor(color)
    if kind == "calendar":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRoundedRect(QRectF(3.0, 5.2, 18.0, 15.8), 3.0, 3.0)
        painter.drawRoundedRect(QRectF(7.0, 2.4, 2.2, 4.2), 1.1, 1.1)
        painter.drawRoundedRect(QRectF(14.8, 2.4, 2.2, 4.2), 1.1, 1.1)
        painter.setPen(QPen(QColor("#FFFFFF"), 1.3))
        painter.drawLine(QPointF(5.0, 10.2), QPointF(19.0, 10.2))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#FFFFFF"))
        for cy in (12.8, 16.4):
            for cx in (6.8, 11.1, 15.4):
                painter.drawRoundedRect(QRectF(cx, cy, 1.9, 1.9), 0.5, 0.5)
    elif kind == "api":
        pin_pen = QPen(accent, 1.7)
        pin_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pin_pen)
        for pos in (8.8, 12.0, 15.2):
            painter.drawLine(QPointF(pos, 3.2), QPointF(pos, 6.2))
            painter.drawLine(QPointF(pos, 17.8), QPointF(pos, 20.8))
            painter.drawLine(QPointF(3.2, pos), QPointF(6.2, pos))
            painter.drawLine(QPointF(17.8, pos), QPointF(20.8, pos))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRoundedRect(QRectF(6.4, 6.4, 11.2, 11.2), 2.2, 2.2)
        inner_pen = QPen(QColor("#FFFFFF"), 1.5)
        inner_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(inner_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(9.6, 9.6, 4.8, 4.8), 0.9, 0.9)
    elif kind == "cache":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawEllipse(QRectF(5.0, 5.6, 14.0, 4.0))
        for edge_y in (9.2, 13.6):
            band = QPainterPath()
            band.moveTo(5.0, edge_y)
            band.lineTo(5.0, edge_y + 2.8)
            band.arcTo(QRectF(5.0, edge_y + 0.8, 14.0, 4.0), 180.0, 180.0)
            band.lineTo(19.0, edge_y)
            band.arcTo(QRectF(5.0, edge_y - 2.0, 14.0, 4.0), 0.0, -180.0)
            band.closeSubpath()
            painter.drawPath(band)
    elif kind == "quota":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        diamond = QPolygonF([
            QPointF(12.0, 4.0),
            QPointF(19.6, 8.4),
            QPointF(12.0, 12.8),
            QPointF(4.4, 8.4),
        ])
        painter.drawPolygon(diamond)
        layer_pen = QPen(accent, 2.0)
        layer_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        layer_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(layer_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for dy in (12.4, 16.0):
            chevron = QPainterPath()
            chevron.moveTo(5.2, dy)
            chevron.lineTo(12.0, dy + 3.9)
            chevron.lineTo(18.8, dy)
            painter.drawPath(chevron)

    painter.end()
    return pixmap


class _HomeCardHeader(QWidget):
    """Top gradient banner with left accent bar and subtle wave decoration."""

    def __init__(
        self,
        title: str,
        accent_color: str,
        gradient_start: str,
        gradient_end: str,
        wave_color: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.accent_color = QColor(accent_color)
        self.gradient_start = QColor(gradient_start)
        self.gradient_end = QColor(gradient_end)
        self.wave_color = QColor(wave_color)
        self.setFixedHeight(48)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 0, 16, 0)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setPixmap(_home_stat_pixmap("calendar", accent_color, 20))
        icon_label.setFixedSize(22, 22)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("background:transparent;border:0;")
        layout.addWidget(icon_label)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "font-size:15px;font-weight:700;color:#101828;background:transparent;border:0;"
        )
        layout.addWidget(title_label)
        layout.addStretch()

    def paintEvent(self, _event) -> None:  # noqa: N802
        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        r = 13.0
        clip_path = QPainterPath()
        clip_path.moveTo(0.0, h)
        clip_path.lineTo(0.0, r)
        clip_path.quadTo(0.0, 0.0, r, 0.0)
        clip_path.lineTo(w - r, 0.0)
        clip_path.quadTo(w, 0.0, w, r)
        clip_path.lineTo(w, h)
        clip_path.closeSubpath()
        painter.setClipPath(clip_path)

        gradient = QLinearGradient(0.0, 0.0, w, 0.0)
        gradient.setColorAt(0.0, self.gradient_start)
        gradient.setColorAt(1.0, self.gradient_end)
        painter.fillRect(QRectF(0.0, 0.0, w, h), gradient)

        wave_primary = QColor(self.wave_color)
        wave_primary.setAlpha(68)
        wave_path_1 = QPainterPath()
        wave_path_1.moveTo(w * 0.42, h)
        wave_path_1.cubicTo(w * 0.56, h * 0.15, w * 0.72, h * 0.10, w * 0.84, h * 0.55)
        wave_path_1.cubicTo(w * 0.91, h * 0.80, w * 0.96, h * 0.40, w, h * 0.30)
        wave_path_1.lineTo(w, h)
        wave_path_1.closeSubpath()
        painter.fillPath(wave_path_1, wave_primary)

        wave_secondary = QColor(self.wave_color)
        wave_secondary.setAlpha(42)
        wave_path_2 = QPainterPath()
        wave_path_2.moveTo(w * 0.56, h)
        wave_path_2.cubicTo(w * 0.68, h * 0.45, w * 0.82, h * 0.08, w, h * 0.42)
        wave_path_2.lineTo(w, h)
        wave_path_2.closeSubpath()
        painter.fillPath(wave_path_2, wave_secondary)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.accent_color)
        painter.drawRoundedRect(QRectF(0.0, 9.0, 4.0, h - 18.0), 2.0, 2.0)

        border_color = QColor(self.wave_color)
        border_color.setAlpha(95)
        painter.setPen(QPen(border_color, 1.0))
        painter.drawLine(QPointF(0.0, h - 0.5), QPointF(w, h - 0.5))
        painter.end()


class HomePage(QWidget):
    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 24)
        layout.setSpacing(10)
        title_row = QHBoxLayout()
        title = QLabel("OCR 使用概览")
        title.setStyleSheet("font-size:26px;font-weight:700;")
        title_row.addWidget(title)
        title_row.addStretch()
        self.period_label = muted_label("")
        title_row.addWidget(self.period_label)
        layout.addLayout(title_row)
        layout.addWidget(muted_label("接口调用不包含缓存复用；缓存复用按高精度与通用分别统计。"))

        self.stat_values: dict[str, QLabel] = {}
        cards_row = QHBoxLayout()
        cards_row.setContentsMargins(0, 4, 0, 4)
        cards_row.setSpacing(16)

        today_card = self._build_summary_card(
            title="今日使用情况",
            accent_color="#1668DC",
            gradient_start="#F4F8FF",
            gradient_end="#E8F1FF",
            wave_color="#B6D3FF",
            groups=[
                ("api", "#E3EEFF", "#1668DC", "接口调用", "today_accurate", "today_general"),
                ("cache", "#DCFCE7", "#16A269", "缓存复用", "today_accurate_cache", "today_general_cache"),
                ("quota", "#EDE9FE", "#7C3AED", "剩余额度", "remaining_accurate", "remaining_general"),
            ],
        )
        month_card = self._build_summary_card(
            title="本月使用情况",
            accent_color="#6D28D9",
            gradient_start="#F7F5FF",
            gradient_end="#EDE8FF",
            wave_color="#CBBDFC",
            groups=[
                ("api", "#E3EEFF", "#1668DC", "接口调用", "month_accurate", "month_general"),
                ("cache", "#DCFCE7", "#16A269", "缓存复用", "month_accurate_cache", "month_general_cache"),
            ],
        )
        cards_row.addWidget(today_card, 3)
        cards_row.addWidget(month_card, 2)
        layout.addLayout(cards_row)

        chart_card = card()
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(16, 14, 16, 12)
        chart_layout.addWidget(section_label("本月 OCR 调用分布"))
        chart_layout.addWidget(muted_label(
            "每天两根柱分别表示高精度和通用，深色为接口调用，浅色为缓存复用。"
        ))
        self.monthly_chart = HomeMonthlyChart()
        chart_layout.addWidget(self.monthly_chart, 1)
        layout.addWidget(chart_card, 1)
        self.refresh()

    def _build_summary_card(
        self,
        title: str,
        accent_color: str,
        gradient_start: str,
        gradient_end: str,
        wave_color: str,
        groups: list[tuple[str, str, str, str, str, str]],
    ) -> QFrame:
        frame = QFrame()
        frame.setObjectName("homeSummaryCard")
        frame.setStyleSheet(
            "QFrame#homeSummaryCard { background:#FFFFFF; border:1px solid #E5EAF2; "
            "border-radius:14px; }"
        )
        add_shadow(frame, blur=20, opacity=18)

        card_layout = QVBoxLayout(frame)
        card_layout.setContentsMargins(1, 1, 1, 1)
        card_layout.setSpacing(0)

        header = _HomeCardHeader(
            title=title,
            accent_color=accent_color,
            gradient_start=gradient_start,
            gradient_end=gradient_end,
            wave_color=wave_color,
        )
        card_layout.addWidget(header)

        body = QWidget()
        body.setStyleSheet("background:transparent;border:0;")
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(8, 16, 8, 18)
        body_layout.setSpacing(0)

        for index, (icon_kind, badge_bg, icon_color, group_title, left_key, right_key) in enumerate(groups):
            if index > 0:
                divider_wrap = QWidget()
                divider_wrap.setFixedWidth(1)
                divider_wrap.setStyleSheet("background:transparent;border:0;")
                divider_layout = QVBoxLayout(divider_wrap)
                divider_layout.setContentsMargins(0, 6, 0, 6)
                divider = QFrame()
                divider.setFixedWidth(1)
                divider.setStyleSheet("background:#E8EDF4;border:0;")
                divider_layout.addWidget(divider)
                body_layout.addWidget(divider_wrap)

            group_widget = QWidget()
            group_widget.setStyleSheet("background:transparent;border:0;")
            group_layout = QVBoxLayout(group_widget)
            group_layout.setContentsMargins(6, 0, 6, 0)
            group_layout.setSpacing(6)

            badge = QLabel()
            badge.setFixedSize(44, 44)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setPixmap(_home_stat_pixmap(icon_kind, icon_color, 22))
            badge.setStyleSheet(f"background:{badge_bg};border-radius:22px;border:0;")
            group_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignHCenter)

            heading = QLabel(group_title)
            heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
            heading.setStyleSheet(
                "color:#1F2937;font-size:13px;font-weight:700;background:transparent;border:0;"
            )
            group_layout.addWidget(heading)
            group_layout.addSpacing(6)

            sub_row = QHBoxLayout()
            sub_row.setContentsMargins(0, 0, 0, 0)
            sub_row.setSpacing(0)
            for sub_index, (sub_title, key) in enumerate((("高精度", left_key), ("通用", right_key))):
                if sub_index > 0:
                    inner_divider = QFrame()
                    inner_divider.setFixedSize(1, 36)
                    inner_divider.setStyleSheet("background:#EEF1F6;border:0;")
                    sub_row.addWidget(inner_divider, 0, Qt.AlignmentFlag.AlignVCenter)

                sub_col = QVBoxLayout()
                sub_col.setContentsMargins(4, 0, 4, 0)
                sub_col.setSpacing(4)
                sub_label = QLabel(sub_title)
                sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                sub_label.setStyleSheet(
                    "color:#6B7280;font-size:11px;background:transparent;border:0;"
                )
                value_label = QLabel("0")
                value_label.setTextFormat(Qt.TextFormat.RichText)
                value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                value_label.setMinimumHeight(32)
                value_label.setStyleSheet(
                    "color:#1664D8;font-size:24px;font-weight:700;background:transparent;border:0;"
                )
                sub_col.addWidget(sub_label)
                sub_col.addWidget(value_label)
                self.stat_values[key] = value_label
                sub_row.addLayout(sub_col, 1)

            group_layout.addLayout(sub_row)
            body_layout.addWidget(group_widget, 1)

        card_layout.addWidget(body)
        return frame

    def refresh(self) -> None:
        self.repository.reload()
        stats = self.repository.get("stats", {}) or {}
        today = datetime.now().strftime("%Y-%m-%d")
        month = datetime.now().strftime("%Y-%m")
        self.period_label.setText(f"{today} · {month}")

        today_data = stats.get(today, {}) or {}
        today_accurate = today_data.get("accurate", {}) or {}
        today_general = today_data.get("general", {}) or {}
        month_accurate_api = 0
        month_general_api = 0
        month_accurate_cache = 0
        month_general_cache = 0
        for date_key, day_data in stats.items():
            if not str(date_key).startswith(f"{month}-") or not isinstance(day_data, dict):
                continue
            accurate = day_data.get("accurate", {}) or {}
            general = day_data.get("general", {}) or {}
            month_accurate_api += int(accurate.get("success", 0) or 0)
            month_general_api += int(general.get("success", 0) or 0)
            month_accurate_cache += int(accurate.get("cached", 0) or 0)
            month_general_cache += int(general.get("cached", 0) or 0)

        today_accurate_api = int(today_accurate.get("success", 0) or 0)
        today_general_api = int(today_general.get("success", 0) or 0)
        today_accurate_cache = int(today_accurate.get("cached", 0) or 0)
        today_general_cache = int(today_general.get("cached", 0) or 0)
        values = {
            "today_accurate": today_accurate_api,
            "today_general": today_general_api,
            "today_accurate_cache": today_accurate_cache,
            "today_general_cache": today_general_cache,
            "month_accurate": month_accurate_api,
            "month_general": month_general_api,
            "month_accurate_cache": month_accurate_cache,
            "month_general_cache": month_general_cache,
        }
        for key, value in values.items():
            self.stat_values[key].setText(str(value))
        for mode, key in (("accurate", "remaining_accurate"), ("general", "remaining_general")):
            config = self.repository.daily_ocr_limit_config(mode)
            if not config.get("enabled", False):
                self.stat_values[key].setText(
                    '<span style="font-size:15px;font-weight:700;color:#475467;">不限额</span>'
                )
            else:
                _allowed, used, max_count = self.repository.daily_ocr_limit_status(mode)
                remaining = max(0, max_count - used)
                self.stat_values[key].setText(
                    f'<span style="font-size:24px;font-weight:700;color:#1664D8;">{remaining}</span>'
                    '<span style="font-size:12px;font-weight:700;color:#1F2937;"> 次</span>'
                )
        self.monthly_chart.render(stats, month)


class HistoryPage(QWidget):
    parseRequested = Signal(str, str, list)

    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        top = QHBoxLayout()
        top.addWidget(section_label("识别历史记录"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索书名、类型、时间或内容")
        self.search.setMaximumWidth(310)
        self.search.textChanged.connect(self.apply_filter)
        top.addWidget(self.search)
        top.addStretch()
        self.history_newer_day = QPushButton("较新一天")
        self.history_newer_day.clicked.connect(lambda: self.change_day(-1))
        self.history_date_input = QDateEdit()
        self.history_date_input.setDisplayFormat("yyyy-MM-dd")
        self.history_date_input.setCalendarPopup(True)
        self.history_date_input.setFixedWidth(118)
        self.history_date_input.setToolTip("可直接输入日期，或从日历中选择日期；浅黄色加粗日期表示当天有历史记录")
        self.history_date_input.setKeyboardTracking(False)
        self.history_date_input.dateChanged.connect(self.select_day_from_input)
        self.history_date_input.editingFinished.connect(self.select_day_from_input)
        self.history_date_input.calendarWidget().activated.connect(self.select_day_from_input)
        self.history_day_label = muted_label("")
        self.history_day_label.setMinimumWidth(172)
        self.history_day_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.history_older_day = QPushButton("较早一天")
        self.history_older_day.clicked.connect(lambda: self.change_day(1))
        top.addWidget(self.history_newer_day)
        top.addWidget(self.history_date_input)
        top.addWidget(self.history_day_label)
        top.addWidget(self.history_older_day)
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(self.refresh)
        detail_button = QPushButton("查看详情")
        detail_button.clicked.connect(self.show_detail)
        parse_button = QPushButton("复制解析")
        parse_button.setObjectName("primary")
        parse_button.clicked.connect(self.copy_parse_selected)
        export_button = QPushButton("导出")
        export_button.clicked.connect(self.export_selected)
        delete_button = QPushButton("删除")
        delete_button.clicked.connect(self.delete_selected)
        top.addWidget(refresh_button)
        top.addWidget(detail_button)
        top.addWidget(parse_button)
        top.addWidget(export_button)
        top.addWidget(delete_button)
        layout.addLayout(top)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["时间", "类型", "书名", "页码", "文件名", "行数"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(self.show_detail)
        layout.addWidget(self.table)
        self.all_items: list[dict[str, Any]] = []
        self.items: list[dict[str, Any]] = []
        self.day_keys: list[str] = []
        self.current_day = ""
        self._date_selection_pending = False
        self._marked_calendar_dates: list[QDate] = []
        self.refresh()

    def refresh(self) -> None:
        self.repository.reload()
        self.all_items = list(self.repository.get("history", []) or [])
        self.apply_filter()

    def apply_filter(self, *_args) -> None:
        query = self.search.text().strip().lower()
        if not query:
            filtered_items = list(self.all_items)
        else:
            filtered_items = []
            for item in self.all_items:
                content = " ".join(
                    str(value)
                    for file_data in item.get("files", [])
                    for value in (file_data.get("content", []) if isinstance(file_data.get("content", []), list) else [])
                )
                haystack = " ".join(str(item.get(key, "")) for key in ("timestamp", "type", "book_name", "page_no")) + " " + content
                if query in haystack.lower():
                    filtered_items.append(item)
        self.day_keys = ordered_record_days(filtered_items, "timestamp")
        self._marked_calendar_dates = mark_calendar_record_days(
            self.history_date_input.calendarWidget(), self._marked_calendar_dates, self.day_keys,
        )
        if not self.current_day:
            self.current_day = self.day_keys[0] if self.day_keys else ""
        self.items = [
            item for item in filtered_items
            if record_day(item.get("timestamp", "")) == self.current_day
        ]
        self._sync_day_navigation()
        self.table.setRowCount(len(self.items))
        for row, item in enumerate(self.items):
            values = [
                item.get("timestamp", ""), item.get("type", ""), item.get("book_name", ""),
                item.get("page_no", ""), self._item_file_names(item), item.get("total_lines", ""),
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, column, cell)

    @staticmethod
    def _item_file_names(item: dict[str, Any]) -> str:
        """Show the source image name(s), including legacy history records."""
        names = [
            str(file_data.get("name", "")).strip()
            for file_data in item.get("files", []) or []
            if isinstance(file_data, dict) and str(file_data.get("name", "")).strip()
        ]
        return "、".join(names) or "—"

    def _sync_day_navigation(self) -> None:
        self._sync_date_input()
        if not self.day_keys:
            self.history_day_label.setText(f"{self.current_day} · 0 条" if self.current_day else "暂无记录")
            self.history_newer_day.setEnabled(False)
            self.history_older_day.setEnabled(False)
            return
        if self.current_day not in self.day_keys:
            self.history_day_label.setText(f"{self.current_day} · 0 条")
            self.history_newer_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, -1)))
            self.history_older_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, 1)))
            return
        index = self.day_keys.index(self.current_day)
        self.history_day_label.setText(
            f"{self.current_day} · {index + 1}/{len(self.day_keys)} 页 · {len(self.items)} 条"
        )
        self.history_newer_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, -1)))
        self.history_older_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, 1)))

    def _sync_date_input(self) -> None:
        date = QDate.fromString(self.current_day, "yyyy-MM-dd")
        if not date.isValid() or self.history_date_input.date() == date:
            return
        previous = self.history_date_input.blockSignals(True)
        self.history_date_input.setDate(date)
        self.history_date_input.blockSignals(previous)

    def select_day_from_input(self, *_args) -> None:
        """Apply the final date once QDateEdit has committed its value."""
        if self._date_selection_pending:
            return
        self._date_selection_pending = True
        QTimer.singleShot(0, self._apply_selected_date)

    def _apply_selected_date(self) -> None:
        self._date_selection_pending = False
        self.current_day = self.history_date_input.date().toString("yyyy-MM-dd")
        self.apply_filter()

    def change_day(self, offset: int) -> None:
        target_day = adjacent_record_day(self.day_keys, self.current_day, offset)
        if not target_day:
            return
        self.current_day = target_day
        self.apply_filter()

    def _item_text(self, item: dict[str, Any]) -> str:
        lines = [
            f"时间：{item.get('timestamp', '')}", f"类型：{item.get('type', '')}",
            f"书名：{item.get('book_name', '')}", f"页码：{item.get('page_no', '')}", "",
        ]
        for file_data in item.get("files", []):
            lines.append(f"【{file_data.get('name', '')}】")
            content = file_data.get("content", [])
            if isinstance(content, list):
                lines.extend(str(value) for value in content)
            lines.append("")
        return "\n".join(lines)

    def _item_content_text(self, item: dict[str, Any]) -> str:
        """Return only OCR lines, matching the legacy Copy & Parse action."""
        lines: list[str] = []
        for file_data in item.get("files", []):
            content = file_data.get("content", [])
            if isinstance(content, str):
                content = content.splitlines()
            if isinstance(content, (list, tuple)):
                lines.extend(str(value).strip() for value in content if str(value).strip())
        return "\n".join(lines)

    def _item_source_results(self, item: dict[str, Any]) -> list[dict[str, Any]]:
        """Reconnect history text to the original images kept by the OCR cache."""
        cache_records = [
            value for value in (self.repository.get("ocr_cache", {}) or {}).values()
            if isinstance(value, dict)
        ]
        results: list[dict[str, Any]] = []
        for file_data in item.get("files", []) or []:
            content = file_data.get("content", [])
            if isinstance(content, str):
                content = content.splitlines()
            lines = [str(value).strip() for value in content if str(value).strip()]
            digest = str(file_data.get("image_hash", "") or "")
            file_name = str(file_data.get("name", "") or "")
            cached = next(
                (record for record in cache_records
                 if digest and str(record.get("hash", "")) == digest),
                None,
            )
            if cached is None:
                cached = next(
                    (record for record in cache_records
                     if file_name and str(record.get("file", "")) == file_name
                     and Path(str(record.get("path", ""))).is_file()),
                    None,
                )
            if cached is None:
                cached = next(
                    (record for record in cache_records
                     if file_name and str(record.get("file", "")) == file_name),
                    None,
                )
            path = str((cached or {}).get("path", "") or "")
            resolved_digest = digest or str((cached or {}).get("hash", "") or "")
            results.append({
                "file": file_name,
                "path": path,
                "type": "history",
                "lines": lines,
                "boxes": copy.deepcopy(
                    file_data.get("boxes", []) or (cached or {}).get("boxes", []) or []
                ),
                "count": len(lines),
                "cached": True,
                "image_hash": resolved_digest,
            })
        return results

    def copy_parse_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.items):
            QMessageBox.information(self, "提示", "请先选择一条历史记录")
            return
        item = self.items[row]
        text = self._item_content_text(item)
        if not text:
            QMessageBox.warning(self, "提示", "该记录没有可复制和解析的文字内容")
            return
        QApplication.clipboard().setText(text)
        source_name = str(item.get("book_name", "") or "历史记录")
        page_no = item.get("page_no", "")
        if page_no != "":
            source_name = f"{source_name} · 第 {page_no} 页"
        self.parseRequested.emit(text, source_name, self._item_source_results(item))

    def show_detail(self, *_args) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self.items):
            return
        item = self.items[row]
        dialog = QDialog(self)
        dialog.setWindowTitle("历史记录详情")
        dialog.resize(760, 600)
        layout = QVBoxLayout(dialog)
        layout.addWidget(section_label(f"{item.get('book_name', '')} · 第 {item.get('page_no', '')} 页"))
        editor = QTextEdit()
        editor.setReadOnly(True)
        editor.setPlainText(self._item_text(item))
        layout.addWidget(editor)
        buttons = QHBoxLayout()
        parse = QPushButton("复制解析")
        parse.setObjectName("primary")
        parse.clicked.connect(lambda: self._copy_parse_item(item, dialog))
        close = QPushButton("关闭")
        close.clicked.connect(dialog.accept)
        buttons.addStretch()
        buttons.addWidget(parse)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        dialog.exec()

    def _copy_parse_item(self, item: dict[str, Any], dialog: QDialog | None = None) -> None:
        text = self._item_content_text(item)
        if not text:
            QMessageBox.warning(self, "提示", "该记录没有可复制和解析的文字内容")
            return
        QApplication.clipboard().setText(text)
        source_name = str(item.get("book_name", "") or "历史记录")
        page_no = item.get("page_no", "")
        if page_no != "":
            source_name = f"{source_name} · 第 {page_no} 页"
        if dialog is not None:
            dialog.accept()
        self.parseRequested.emit(text, source_name, self._item_source_results(item))

    def export_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.items):
            QMessageBox.information(self, "提示", "请先选择一条历史记录")
            return
        item = self.items[row]
        default = f"历史记录_{item.get('page_no', row + 1)}.txt"
        path, _ = QFileDialog.getSaveFileName(self, "导出历史记录", default, "文本 (*.txt)")
        if path:
            content = self._item_text(item)
            Path(path).write_text(content, encoding="utf-8")
            self.repository.save_export_record(path, content)
            show_bottom_right_toast(self, "导出成功", f"已导出 {Path(path).name}")

    def delete_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.items):
            QMessageBox.information(self, "提示", "请先选择一条历史记录")
            return
        password, ok = QInputDialog.getText(self, "密码验证", "请输入管理员密码：", QLineEdit.EchoMode.Password)
        if not ok:
            return
        if password != str(self.repository.get("unlock_password", "000")):
            QMessageBox.warning(self, "验证失败", "密码错误")
            return
        if QMessageBox.question(self, "确认删除", "确定删除选中的历史记录吗？") != QMessageBox.StandardButton.Yes:
            return
        target = self.items[row]
        for index, item in enumerate(self.all_items):
            if item is target or item == target:
                self.all_items.pop(index)
                break
        self.repository.set("history", self.all_items)
        self.apply_filter()
        show_bottom_right_toast(self, "删除成功", "历史记录已删除")


class StatsCanvas(FigureCanvasQTAgg):
    hourRequested = Signal(int)
    detailChanged = Signal(str)

    def __init__(self) -> None:
        self.figure = Figure(figsize=(9, 4.2), dpi=100, facecolor="white")
        self.axes = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.setMinimumHeight(260)
        self.full_rows: list[dict[str, Any]] = []
        self.display_rows: list[dict[str, Any]] = []
        self.display_start = 0
        self.all_day = True
        self.selected_date = ""
        self.mpl_connect("button_press_event", self._clicked)

    @staticmethod
    def minute_rows(stats: dict[str, Any], date: str) -> list[dict[str, Any]]:
        day_data = stats.get(date, {}) or {}
        start = datetime.strptime(date, "%Y-%m-%d")
        rows = [{
            "minute": (start + timedelta(minutes=index)).strftime("%Y-%m-%d %H:%M"),
            "label": (start + timedelta(minutes=index)).strftime("%H:%M"),
            "accurate_api": 0, "accurate_cache": 0,
            "general_api": 0, "general_cache": 0,
        } for index in range(24 * 60)]
        by_minute = {row["minute"]: row for row in rows}
        for record in day_data.get("minute_records", []) or []:
            mode = str(record.get("type", ""))
            if mode not in {"accurate", "general"}:
                continue
            minute = str(record.get("time", ""))[:16]
            row = by_minute.get(minute)
            if row is None:
                continue
            row[f"{mode}_api"] += int(record.get("api_success", 0) or 0)
            row[f"{mode}_cache"] += int(record.get("cached", 0) or 0)
        if not day_data.get("minute_records"):
            for mode in ("accurate", "general"):
                values = day_data.get(mode, {}) or {}
                rows[0][f"{mode}_api"] = int(values.get("success", 0) or 0)
                rows[0][f"{mode}_cache"] = int(values.get("cached", 0) or 0)
        return rows

    @staticmethod
    def latest_active_hour(rows: list[dict[str, Any]]) -> int:
        for index in range(len(rows) - 1, -1, -1):
            row = rows[index]
            if any(row[key] for key in ("accurate_api", "accurate_cache", "general_api", "general_cache")):
                return index // 60
        return 0

    @staticmethod
    def hour_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        output = []
        for hour in range(24):
            chunk = rows[hour * 60:(hour + 1) * 60]
            output.append({
                "hour": hour, "label": f"{hour:02d}:00",
                **{key: sum(row[key] for row in chunk) for key in (
                    "accurate_api", "accurate_cache", "general_api", "general_cache"
                )},
            })
        return output

    def render(self, stats: dict[str, Any], date: str = "", all_day: bool = True,
               hour: int | None = None) -> tuple[str, int]:
        self.axes.clear()
        if not stats or not date or date not in stats:
            self.axes.text(.5, .5, "暂无统计数据", ha="center", va="center", color="#9CA3AF",
                           transform=self.axes.transAxes, fontsize=12)
            self.axes.set_axis_off()
            self.draw_idle()
            return "暂无统计数据", 0

        self.axes.set_axis_on()
        self.selected_date = date
        self.all_day = all_day
        self.full_rows = self.minute_rows(stats, date)
        if hour is None:
            hour = self.latest_active_hour(self.full_rows)
        hour = max(0, min(23, int(hour)))
        if all_day:
            self.display_start = 0
            self.display_rows = self.hour_rows(self.full_rows)
        else:
            self.display_start = hour * 60
            self.display_rows = self.full_rows[self.display_start:self.display_start + 60]

        series = [
            ("accurate_api", 3.0, -0.24, "#0F5CC0", "o", "高精度-接口成功"),
            ("accurate_cache", 2.0, -0.08, "#38BDF8", "s", "高精度-缓存复用"),
            ("general_api", 1.0, 0.08, "#7C3AED", "^", "通用-接口成功"),
            ("general_cache", 0.0, 0.24, "#F97316", "D", "通用-缓存复用"),
        ]
        for key, y_position, offset, color, marker, label in series:
            xs, ys, sizes, labels = [], [], [], []
            for index, row in enumerate(self.display_rows):
                value = int(row[key] or 0)
                if value <= 0:
                    continue
                xs.append(index + offset)
                ys.append(y_position)
                sizes.append(46 + min(value, 10) * 7 if all_day else 36 + min(value, 8) * 8)
                labels.append(str(value) if all_day else row["label"])
            self.axes.scatter(xs, ys, s=sizes, color=color, marker=marker, alpha=.92,
                              edgecolors="#111827", linewidths=.8, label=label)
            for x_value, y_value, text_value in zip(xs, ys, labels):
                self.axes.text(x_value + .06, y_value + .16, text_value, fontsize=8,
                               color="#111827", ha="left", va="bottom")

        self.axes.set_xlabel("时间（按小时聚合）" if all_day else "时间（精确到分钟）", fontsize=9)
        self.axes.set_yticks([])
        self.axes.grid(True, axis="x", linestyle="--", linewidth=.7, alpha=.22)
        self.axes.spines[["left", "top", "right"]].set_visible(False)
        self.axes.spines["bottom"].set_color("#CBD5E1")
        self.axes.legend(loc="upper left", frameon=False, ncol=4, fontsize=8)
        if all_day:
            positions = list(range(24))
            labels = [f"{value:02d}:00" for value in positions]
            self.axes.set_xlim(-.9, 23.9)
        else:
            positions = list(range(0, 60, 5)) + [59]
            labels = [f"{hour:02d}:{value:02d}" for value in positions]
            self.axes.set_xlim(-1.5, 60.5)
        self.axes.set_xticks(positions)
        self.axes.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
        self.axes.set_ylim(-.7, 3.7)
        self.figure.tight_layout(pad=1.2)
        self.draw_idle()
        totals = {
            key: sum(int(row[key] or 0) for row in self.display_rows)
            for key in ("accurate_api", "accurate_cache", "general_api", "general_cache")
        }
        active = sum(any(row[key] for key in totals) for row in self.display_rows)
        range_text = "全天" if all_day else f"{hour:02d}:00-{hour:02d}:59"
        unit = "小时" if all_day else "分钟"
        summary = (
            f"{date}  {range_text} · 有调用 {active} 个{unit}    "
            f"高精度：接口 {totals['accurate_api']} / 缓存 {totals['accurate_cache']}    "
            f"通用：接口 {totals['general_api']} / 缓存 {totals['general_cache']}"
        )
        return summary, hour

    def _clicked(self, event) -> None:
        if event.inaxes != self.axes or event.xdata is None or not self.display_rows:
            return
        index = int(round(event.xdata))
        if self.all_day:
            if 0 <= index < 24:
                self.hourRequested.emit(index)
            return
        if not 0 <= index < 60:
            return
        row = self.full_rows[self.display_start + index]
        parts = []
        for label, key in (
            ("高精度接口成功", "accurate_api"), ("高精度缓存复用", "accurate_cache"),
            ("通用接口成功", "general_api"), ("通用缓存复用", "general_cache"),
        ):
            if row[key]:
                parts.append(f"{label} {row[key]} 次")
        self.detailChanged.emit(f"{row['minute']}  " + (" / ".join(parts) if parts else "无调用"))


class StatsPage(QWidget):
    statsCleared = Signal()

    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        self.stats: dict[str, Any] = {}
        self.current_hour: int | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        top = QHBoxLayout()
        top.addWidget(section_label("识别统计"))
        top.addStretch()
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(self.refresh)
        clear_button = QPushButton("清空统计")
        clear_button.setStyleSheet(
            "color:#B42318;background:#FFF1F1;border-color:#F4B8B5;"
        )
        clear_button.clicked.connect(self.clear_stats)
        top.addWidget(refresh_button)
        top.addWidget(clear_button)
        layout.addLayout(top)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        total_page = QWidget()
        total_layout = QVBoxLayout(total_page)
        total_controls = QHBoxLayout()
        total_controls.addWidget(QLabel("查看模式"))
        self.total_mode = "accurate"
        self.total_mode_group = QButtonGroup(self)
        self.total_mode_group.setExclusive(True)
        self.total_mode_buttons: dict[str, QPushButton] = {}
        for mode in ("accurate", "general"):
            button = QPushButton(MODE_NAMES[mode])
            button.setObjectName("statsViewMode")
            button.setCheckable(True)
            button.setChecked(mode == self.total_mode)
            button.setStyleSheet(
                "QPushButton#statsViewMode {min-height:30px;padding:0 14px;"
                "background:#FFFFFF;color:#0066FF;border:1px solid #D6E4FF;"
                "border-radius:6px;font-weight:600;}"
                "QPushButton#statsViewMode:hover {background:#FFFFFF;"
                "border-color:#0066FF;}"
                "QPushButton#statsViewMode:checked {background:#FFFFFF;"
                "color:#0066FF;border:2px solid #0066FF;font-weight:700;}"
            )
            button.clicked.connect(
                lambda checked=False, value=mode: self.select_total_mode(value)
                if checked else None
            )
            self.total_mode_group.addButton(button)
            self.total_mode_buttons[mode] = button
            total_controls.addWidget(button)
        total_controls.addStretch()
        self.total_overall = muted_label("")
        total_controls.addWidget(self.total_overall)
        total_layout.addLayout(total_controls)
        summary = QHBoxLayout()
        self.summary_labels: list[QLabel] = []
        for title in ("本月使用天数", "本月接口调用", "本月缓存复用", "本月日均接口"):
            frame = card()
            box = QVBoxLayout(frame)
            box.setContentsMargins(14, 10, 14, 10)
            box.addWidget(muted_label(title))
            value = QLabel("0")
            value.setStyleSheet("font-size:22px;font-weight:700;")
            box.addWidget(value)
            self.summary_labels.append(value)
            summary.addWidget(frame)
        total_layout.addLayout(summary)
        self.total_table = self._make_table([
            "日期", "星期", "当月累计天数", "当日接口", "当日缓存",
            "月累计接口", "月累计缓存", "月日均接口", "月日均缓存",
        ])
        total_layout.addWidget(self.total_table, 1)
        self.tabs.addTab(total_page, "总计")

        chart_page = QWidget()
        chart_layout = QVBoxLayout(chart_page)
        chart_layout.setContentsMargins(12, 10, 12, 10)
        controls = QHBoxLayout()
        controls.addWidget(section_label("高精度／通用调用次数趋势"))
        controls.addStretch()
        controls.addWidget(QLabel("日期"))
        self.chart_date = QComboBox()
        self.chart_date.setMinimumWidth(125)
        self.chart_date.currentTextChanged.connect(self._date_changed)
        controls.addWidget(self.chart_date)
        controls.addWidget(QLabel("范围"))
        self.chart_range = QComboBox()
        self.chart_range.addItems(["全天", "最近有调用的小时"])
        self.chart_range.currentTextChanged.connect(self._range_changed)
        controls.addWidget(self.chart_range)
        previous = QPushButton("上一小时")
        previous.clicked.connect(lambda: self.shift_hour(-1))
        next_hour = QPushButton("下一小时")
        next_hour.clicked.connect(lambda: self.shift_hour(1))
        controls.addWidget(previous)
        controls.addWidget(next_hour)
        chart_layout.addLayout(controls)
        self.chart = StatsCanvas()
        self.chart.hourRequested.connect(self.show_hour)
        self.chart.detailChanged.connect(self._show_chart_detail)
        chart_layout.addWidget(self.chart, 1)
        self.chart_summary = muted_label("")
        self.chart_summary.setWordWrap(True)
        self.chart_detail = QLabel("点击全天图中的小时点，可查看该小时的分钟明细")
        self.chart_detail.setStyleSheet("color:#4B5563;font-size:12px;")
        chart_layout.addWidget(self.chart_summary)
        chart_layout.addWidget(self.chart_detail)
        self.tabs.addTab(chart_page, "折线图")
        self.refresh()

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        return table

    @staticmethod
    def _number(value: Any) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

    def select_total_mode(self, mode: str) -> None:
        if mode not in self.total_mode_buttons:
            return
        self.total_mode = mode
        self.total_mode_buttons[mode].setChecked(True)
        self.refresh_total()

    def _set_table_rows(self, table: QTableWidget, rows: list[list[Any]]) -> None:
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row, column, cell)

    def refresh(self) -> None:
        self.repository.reload()
        value = self.repository.get("stats", {}) or {}
        self.stats = value if isinstance(value, dict) else {}
        self.refresh_total()
        current_date = self.chart_date.currentText()
        dates = sorted(self.stats, reverse=True)
        self.chart_date.blockSignals(True)
        self.chart_date.clear()
        self.chart_date.addItems(dates)
        if current_date in dates:
            self.chart_date.setCurrentText(current_date)
        elif dates:
            self.chart_date.setCurrentIndex(0)
        self.chart_date.blockSignals(False)
        self.refresh_chart()

    def clear_stats(self) -> None:
        if not self.stats and not (self.repository.get("stats", {}) or {}):
            QMessageBox.information(self, "清空统计", "当前没有可清空的统计数据。")
            return
        password, ok = QInputDialog.getText(
            self,
            "密码验证",
            "请输入管理员密码：",
            QLineEdit.EchoMode.Password,
        )
        if not ok:
            return
        if password != str(self.repository.get("unlock_password", "000")):
            QMessageBox.warning(self, "验证失败", "密码错误，统计数据未清空。")
            return
        if QMessageBox.question(
            self,
            "确认清空统计",
            "确定清空全部 OCR 调用统计吗？\n\n"
            "此操作不会删除识别历史、OCR 缓存、图片和导出记录。",
        ) != QMessageBox.StandardButton.Yes:
            return
        self.repository.set("stats", {})
        self.refresh()
        self.statsCleared.emit()
        show_bottom_right_toast(self, "清空完成", "OCR 调用统计已全部清空。")

    def refresh_total(self, *_args) -> None:
        mode = self.total_mode
        rows: list[dict[str, Any]] = []
        month_totals: dict[str, dict[str, int]] = {}
        for day in sorted(self.stats):
            month = day[:7]
            month_state = month_totals.setdefault(month, {"days": 0, "api": 0, "cache": 0})
            month_state["days"] += 1
            values = self.stats.get(day, {}).get(mode, {}) or {}
            api = self._number(values.get("success"))
            cache = self._number(values.get("cached"))
            month_state["api"] += api
            month_state["cache"] += cache
            try:
                weekday = "周" + "一二三四五六日"[datetime.strptime(day, "%Y-%m-%d").weekday()]
            except (ValueError, IndexError):
                weekday = ""
            rows.append({
                "day": day, "weekday": weekday, "days": month_state["days"],
                "api": api, "cache": cache, "cum_api": month_state["api"],
                "cum_cache": month_state["cache"],
                "avg_api": month_state["api"] / month_state["days"],
                "avg_cache": month_state["cache"] / month_state["days"],
            })
        display_rows = [[
            row["day"], row["weekday"], row["days"], f"{row['api']:,}", f"{row['cache']:,}",
            f"{row['cum_api']:,}", f"{row['cum_cache']:,}",
            f"{row['avg_api']:.1f}", f"{row['avg_cache']:.1f}",
        ] for row in reversed(rows)]
        self._set_table_rows(self.total_table, display_rows)
        current_month = datetime.now().strftime("%Y-%m")
        month = month_totals.get(current_month, {"days": 0, "api": 0, "cache": 0})
        days = month["days"]
        values = [days, month["api"], month["cache"], f"{month['api'] / days:.1f}" if days else "0.0"]
        for label, value in zip(self.summary_labels, values):
            label.setText(f"{value:,}" if isinstance(value, int) else str(value))
        self.total_overall.setText(
            f"全部 {len(self.stats)} 天 · 接口 {sum(row['api'] for row in rows):,} · "
            f"缓存 {sum(row['cache'] for row in rows):,}"
        )

    def refresh_chart(self) -> None:
        date = self.chart_date.currentText()
        all_day = self.chart_range.currentText() == "全天"
        summary, used_hour = self.chart.render(self.stats, date, all_day, self.current_hour)
        self.current_hour = used_hour
        self.chart_summary.setText(summary)
        self.chart_detail.setText(
            "点击全天图中的小时点，可查看该小时的分钟明细"
            if all_day else "点击图中的时间点查看该分钟明细"
        )

    def _date_changed(self, *_args) -> None:
        self.current_hour = None
        self.refresh_chart()

    def _range_changed(self, *_args) -> None:
        if self.chart_range.currentText() == "最近有调用的小时":
            self.current_hour = None
        self.refresh_chart()

    def show_hour(self, hour: int) -> None:
        self.current_hour = max(0, min(23, int(hour)))
        self.chart_range.blockSignals(True)
        self.chart_range.setCurrentText("最近有调用的小时")
        self.chart_range.blockSignals(False)
        self.refresh_chart()
        self._show_hour_detail(self.current_hour)

    def shift_hour(self, delta: int) -> None:
        if not self.stats:
            return
        if self.current_hour is None:
            date = self.chart_date.currentText()
            rows = self.chart.minute_rows(self.stats, date) if date else []
            self.current_hour = self.chart.latest_active_hour(rows) if rows else 0
        self.show_hour(max(0, min(23, self.current_hour + delta)))

    def _show_hour_detail(self, hour: int) -> None:
        rows = self.chart.full_rows
        chunk = rows[hour * 60:(hour + 1) * 60]
        details = []
        for label, key in (
            ("高精度接口成功", "accurate_api"), ("高精度缓存复用", "accurate_cache"),
            ("通用接口成功", "general_api"), ("通用缓存复用", "general_cache"),
        ):
            value = sum(int(row[key] or 0) for row in chunk)
            if value:
                details.append(f"{label} {value} 次")
        text = " / ".join(details) if details else "无调用"
        self.chart_detail.setText(
            f"{self.chart_date.currentText()} {hour:02d}:00-{hour:02d}:59  {text}"
        )

    def _show_chart_detail(self, text: str) -> None:
        self.chart_detail.setText(text)


class GalleryImageView(QScrollArea):
    """Embedded image viewer with fit-to-window and Ctrl+wheel zoom."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.source = QPixmap()
        self.zoom = 1.0
        self.fit_to_window = True
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWidgetResizable(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QScrollArea { background:#F3F4F6; border-radius:10px; }")
        self.image_label = QLabel("选择左侧图片即可预览")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("color:#8A9099; background:#F3F4F6; padding:24px;")
        self.image_label.setMinimumSize(420, 360)
        self.setWidget(self.image_label)

    def load_image(self, path: str) -> tuple[bool, str]:
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            self.clear_image("图片读取失败")
            return False, reader.errorString() or "无法读取该图片"
        self.source = QPixmap.fromImage(image)
        self.zoom = 1.0
        self.fit_to_window = True
        self._render()
        return True, ""

    @staticmethod
    def pixmap_from_base64(encoded: str) -> QPixmap:
        """Decode an embedded gallery image without creating a temporary file."""
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, TypeError):
            return QPixmap()
        pixmap = QPixmap()
        return pixmap if pixmap.loadFromData(data) else QPixmap()

    def load_base64_image(self, encoded: str) -> tuple[bool, str]:
        pixmap = self.pixmap_from_base64(encoded)
        if pixmap.isNull():
            self.clear_image("缓存图片读取失败")
            return False, "缓存的 Base64 图片数据无效或已损坏"
        self.source = pixmap
        self.zoom = 1.0
        self.fit_to_window = True
        self._render()
        return True, ""

    def clear_image(self, message: str = "暂无可预览图片") -> None:
        self.source = QPixmap()
        self.image_label.clear()
        self.image_label.setText(message)
        self.image_label.setMinimumSize(420, 360)
        self.image_label.resize(max(420, self.viewport().width()), max(360, self.viewport().height()))

    def show_fit(self) -> None:
        if not self.source.isNull():
            self.fit_to_window = True
            self._render()

    def show_actual(self) -> None:
        if not self.source.isNull():
            self.fit_to_window = False
            self.zoom = 1.0
            self._render()

    def zoom_by(self, factor: float) -> None:
        if self.source.isNull():
            return
        if self.fit_to_window:
            available = QSize(max(1, self.viewport().width() - 20), max(1, self.viewport().height() - 20))
            self.zoom = min(
                available.width() / self.source.width(),
                available.height() / self.source.height(),
            )
        self.fit_to_window = False
        self.zoom = max(0.1, min(8.0, self.zoom * factor))
        self._render()

    def _render(self) -> None:
        if self.source.isNull():
            return
        if self.fit_to_window:
            available = QSize(max(1, self.viewport().width() - 20), max(1, self.viewport().height() - 20))
            scale = min(
                available.width() / self.source.width(),
                available.height() / self.source.height(),
                1.0,
            )
        else:
            scale = self.zoom
        width = max(1, round(self.source.width() * scale))
        height = max(1, round(self.source.height() * scale))
        preview = self.source.scaled(
            width, height, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.image_label.setText("")
        self.image_label.setMinimumSize(0, 0)
        self.image_label.resize(preview.size())
        self.image_label.setPixmap(preview)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.fit_to_window and not self.source.isNull():
            self._render()
        elif self.source.isNull():
            self.image_label.resize(max(420, self.viewport().width()), max(360, self.viewport().height()))

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and not self.source.isNull():
            self.zoom_by(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
            event.accept()
            return
        super().wheelEvent(event)


class GalleryPage(QWidget):
    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        top = QHBoxLayout()
        top.addWidget(section_label("图片预览"))
        top.addStretch()
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(self.refresh)
        open_button = QPushButton("打开图片")
        open_button.clicked.connect(self.open_selected)
        locate_button = QPushButton("定位文件")
        locate_button.clicked.connect(self.locate_selected)
        relink_button = QPushButton("重新定位原图")
        relink_button.clicked.connect(self.relink_selected)
        remove_button = QPushButton("移出预览")
        remove_button.clicked.connect(self.remove_selected)
        top.addWidget(refresh_button)
        top.addWidget(open_button)
        top.addWidget(locate_button)
        top.addWidget(relink_button)
        top.addWidget(remove_button)
        layout.addLayout(top)
        self.summary = muted_label("")
        layout.addWidget(self.summary)
        day_navigation = QHBoxLayout()
        self.gallery_newer_day = QPushButton("较新一天")
        self.gallery_newer_day.clicked.connect(lambda: self.change_day(-1))
        self.gallery_date_input = QDateEdit()
        self.gallery_date_input.setDisplayFormat("yyyy-MM-dd")
        self.gallery_date_input.setCalendarPopup(True)
        self.gallery_date_input.setFixedWidth(118)
        self.gallery_date_input.setToolTip("可直接输入日期，或从日历中选择日期；浅黄色加粗日期表示当天有可预览图片")
        self.gallery_date_input.setKeyboardTracking(False)
        self.gallery_date_input.dateChanged.connect(self.select_day_from_input)
        self.gallery_date_input.editingFinished.connect(self.select_day_from_input)
        self.gallery_date_input.calendarWidget().activated.connect(self.select_day_from_input)
        self.gallery_day_label = muted_label("")
        self.gallery_day_label.setMinimumWidth(172)
        self.gallery_day_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gallery_older_day = QPushButton("较早一天")
        self.gallery_older_day.clicked.connect(lambda: self.change_day(1))
        day_navigation.addWidget(self.gallery_newer_day)
        day_navigation.addWidget(self.gallery_date_input)
        day_navigation.addWidget(self.gallery_day_label)
        day_navigation.addWidget(self.gallery_older_day)
        day_navigation.addStretch()
        layout.addLayout(day_navigation)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["图片", "识别模式", "行数", "更新时间"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setIconSize(QSize(48, 48))
        self.table.verticalHeader().setDefaultSectionSize(58)
        self.table.itemSelectionChanged.connect(self.show_selected)
        self.table.doubleClicked.connect(self.open_selected)
        splitter.addWidget(self.table)

        preview_card = card()
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(12, 12, 12, 12)
        preview_toolbar = QHBoxLayout()
        self.preview_title = QLabel("图片预览")
        self.preview_title.setStyleSheet("font-weight:700;")
        preview_toolbar.addWidget(self.preview_title)
        preview_toolbar.addStretch()
        zoom_out = QPushButton("－")
        zoom_out.setFixedWidth(38)
        zoom_out.clicked.connect(lambda: self.viewer.zoom_by(1 / 1.2))
        zoom_in = QPushButton("＋")
        zoom_in.setFixedWidth(38)
        zoom_in.clicked.connect(lambda: self.viewer.zoom_by(1.2))
        actual = QPushButton("100%")
        actual.clicked.connect(self._show_actual)
        fit = QPushButton("适应窗口")
        fit.clicked.connect(self._show_fit)
        preview_toolbar.addWidget(zoom_out)
        preview_toolbar.addWidget(zoom_in)
        preview_toolbar.addWidget(actual)
        preview_toolbar.addWidget(fit)
        preview_layout.addLayout(preview_toolbar)
        self.viewer = GalleryImageView()
        preview_layout.addWidget(self.viewer, 1)
        self.preview_info = muted_label("选择左侧记录查看图片；双击可用系统程序打开")
        self.preview_info.setWordWrap(True)
        preview_layout.addWidget(self.preview_info)
        splitter.addWidget(preview_card)
        splitter.setSizes([520, 780])
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        layout.addWidget(splitter, 1)
        self.all_records: list[dict[str, Any]] = []
        self.records: list[dict[str, Any]] = []
        self.day_keys: list[str] = []
        self.current_day = ""
        self._date_selection_pending = False
        self._marked_calendar_dates: list[QDate] = []
        self._stale_count = 0
        self._record_limit = 30
        self.refresh()

    def refresh(self) -> None:
        self.repository.reload()
        self.repository.migrate_embedded_image_data()
        cache = self.repository.get("ocr_cache", {}) or {}
        self.all_records = []
        stale_count = 0
        seen_paths: set[str] = set()
        for cache_key, value in cache.items():
            if not isinstance(value, dict) or not value.get("path"):
                continue
            path = Path(str(value["path"]))
            image_key = self.repository.ocr_image_key(str(cache_key))
            if path.exists() and not self.repository.has_image_data(image_key):
                self.repository.save_image_from_file(image_key, str(path))
            missing_cache = not self.repository.has_image_data(image_key)
            if missing_cache:
                stale_count += 1
            path_key = os.path.normcase(os.path.abspath(str(path)))
            if path_key in seen_paths:
                continue
            seen_paths.add(path_key)
            record = dict(value)
            record["_cache_key"] = cache_key
            record["_image_cache_key"] = image_key
            record["_record_kind"] = "ocr"
            record["_missing_source"] = missing_cache
            self.all_records.append(record)
        source_labels = {"file": "文件拼接", "screenshot": "截图拼接", "crop": "裁剪拼接"}
        merge_history = list(self.repository.get("merge_history", []) or [])
        for index, value in enumerate(merge_history):
            if not isinstance(value, dict) or not value.get("output_path"):
                continue
            path = Path(str(value["output_path"]))
            image_key = self.repository.merge_image_key(str(path))
            if path.exists() and not self.repository.has_image_data(image_key):
                self.repository.save_image_from_file(image_key, str(path))
            missing_cache = not self.repository.has_image_data(image_key)
            if missing_cache:
                stale_count += 1
            path_key = os.path.normcase(os.path.abspath(str(path)))
            if path_key in seen_paths:
                continue
            seen_paths.add(path_key)
            source_type = str(value.get("type", "file"))
            recognized_type = str(value.get("recognized_type", ""))
            self.all_records.append({
                "file": value.get("desc") or path.name,
                "path": str(path),
                "type": recognized_type,
                "display_type": MODE_NAMES.get(recognized_type, "") or source_labels.get(source_type, source_type),
                "line_count": 0,
                "updated_at": value.get("recognized_at") or value.get("time", ""),
                "_record_kind": "merge",
                "_merge_index": index,
                "_image_cache_key": image_key,
                "_missing_source": missing_cache,
            })
        self.all_records.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
        try:
            limit = max(0, int(self.repository.get("gallery_ocr_limit", 30) or 30))
        except (TypeError, ValueError):
            limit = 30
        if limit:
            self.all_records = self.all_records[:limit]
        self._stale_count = stale_count
        self._record_limit = limit
        self.apply_day_page()

    def apply_day_page(self) -> None:
        self.day_keys = ordered_record_days(self.all_records, "updated_at")
        self._marked_calendar_dates = mark_calendar_record_days(
            self.gallery_date_input.calendarWidget(), self._marked_calendar_dates, self.day_keys,
        )
        if not self.current_day:
            self.current_day = self.day_keys[0] if self.day_keys else ""
        self.records = [
            record for record in self.all_records
            if record_day(record.get("updated_at", "")) == self.current_day
        ]
        self._sync_day_navigation()
        stale_text = (
            f"；另有 {self._stale_count} 条旧记录尚未保存图片缓存"
            if self._stale_count else ""
        )
        self.summary.setText(
            f"当前日期可预览 {len(self.records)} 张（记录上限 {self._record_limit or '不限'}）{stale_text}"
        )
        self.table.setRowCount(len(self.records))
        for row, item in enumerate(self.records):
            values = [item.get("file", ""), item.get("display_type") or MODE_NAMES.get(item.get("type"), item.get("type", "")),
                      item.get("line_count", len(item.get("lines", []))), item.get("updated_at", "")]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if column == 0:
                    pixmap = GalleryImageView.pixmap_from_base64(
                        self.repository.image_data(str(item.get("_image_cache_key", "")))
                    )
                    if not pixmap.isNull():
                        pixmap = pixmap.scaled(
                            QSize(48, 48), Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    if not pixmap.isNull():
                        cell.setIcon(QIcon(pixmap))
                self.table.setItem(row, column, cell)
        if self.records:
            self.table.selectRow(0)
        else:
            self.viewer.clear_image("暂无可预览图片\n请先导入图片并完成 OCR 识别")
            self.preview_title.setText("图片预览")
            self.preview_info.setText("请先导入图片并完成 OCR 识别；原图将单独缓存，移动或删除后仍可预览。")

    def _sync_day_navigation(self) -> None:
        self._sync_date_input()
        if not self.day_keys:
            self.gallery_day_label.setText(f"{self.current_day} · 0 张" if self.current_day else "暂无图片")
            self.gallery_newer_day.setEnabled(False)
            self.gallery_older_day.setEnabled(False)
            return
        if self.current_day not in self.day_keys:
            self.gallery_day_label.setText(f"{self.current_day} · 0 张")
            self.gallery_newer_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, -1)))
            self.gallery_older_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, 1)))
            return
        index = self.day_keys.index(self.current_day)
        self.gallery_day_label.setText(
            f"{self.current_day} · {index + 1}/{len(self.day_keys)} 页 · {len(self.records)} 张"
        )
        self.gallery_newer_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, -1)))
        self.gallery_older_day.setEnabled(bool(adjacent_record_day(self.day_keys, self.current_day, 1)))

    def _sync_date_input(self) -> None:
        date = QDate.fromString(self.current_day, "yyyy-MM-dd")
        if not date.isValid() or self.gallery_date_input.date() == date:
            return
        previous = self.gallery_date_input.blockSignals(True)
        self.gallery_date_input.setDate(date)
        self.gallery_date_input.blockSignals(previous)

    def select_day_from_input(self, *_args) -> None:
        """Apply the final date once QDateEdit has committed its value."""
        if self._date_selection_pending:
            return
        self._date_selection_pending = True
        QTimer.singleShot(0, self._apply_selected_date)

    def _apply_selected_date(self) -> None:
        self._date_selection_pending = False
        self.current_day = self.gallery_date_input.date().toString("yyyy-MM-dd")
        self.apply_day_page()

    def change_day(self, offset: int) -> None:
        target_day = adjacent_record_day(self.day_keys, self.current_day, offset)
        if not target_day:
            return
        self.current_day = target_day
        self.apply_day_page()

    def show_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.records):
            return
        record = self.records[row]
        path = str(record.get("path", ""))
        encoded = self.repository.image_data(str(record.get("_image_cache_key", "")))
        if not encoded:
            self.viewer.clear_image("没有可用的缓存原图")
            self.preview_title.setText(str(record.get("file") or Path(path).name))
            self.preview_info.setText(
                f"这条旧记录未保存 Base64 缓存。\n{path}\n"
                "请点击“重新定位原图”选择该图片，以创建缓存。"
            )
            return
        ok, error = self.viewer.load_base64_image(encoded)
        self.preview_title.setText(str(record.get("file") or Path(path).name))
        if not ok:
            self.preview_info.setText(f"无法预览：{error}\n{path}")
            return
        try:
            file_size = len(base64.b64decode(encoded))
            size_text = f"{file_size / 1024:.1f} KB" if file_size < 1024 * 1024 else f"{file_size / 1024 / 1024:.1f} MB"
        except (OSError, KeyError, ValueError, TypeError):
            size_text = "未知大小"
        source_text = "独立 Base64 缓存"
        compress_line = self._format_compress_info(record)
        self.preview_info.setText(
            f"{self.viewer.source.width()} × {self.viewer.source.height()} px  ·  {size_text}  ·  "
            f"{record.get('display_type') or MODE_NAMES.get(record.get('type'), record.get('type', ''))}  ·  "
            f"{record.get('line_count', len(record.get('lines', [])))} 行  ·  {source_text}\n"
            f"接口发送：{compress_line}\n"
            f"Ctrl + 鼠标滚轮可缩放；放大后可拖动滚动条查看"
        )

    @staticmethod
    def _format_byte_size(num_bytes: Any) -> str:
        try:
            size = int(num_bytes)
        except (TypeError, ValueError):
            return "未知大小"
        if size < 0:
            return "未知大小"
        if size < 1024:
            return f"{size} B"
        if size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        return f"{size / 1024 / 1024:.2f} MB"

    @classmethod
    def _format_compress_info(cls, record: dict[str, Any]) -> str:
        info = record.get("compress_info") or record.get("upload_info")
        if not isinstance(info, dict) or not info:
            return "旧记录未统计"
        orig_bytes = info.get("original_bytes", info.get("original_size"))
        if orig_bytes is None:
            return "旧记录未统计"
        orig_text = cls._format_byte_size(orig_bytes)
        if not info.get("compressed", False):
            return f"原图直传（{orig_text}）"
        sent_bytes = info.get("compressed_bytes", info.get("sent_bytes", info.get("compressed_size")))
        sent_text = cls._format_byte_size(sent_bytes)
        details: list[str] = []
        ratio_text = info.get("ratio_text")
        if ratio_text:
            details.append(str(ratio_text))
        else:
            try:
                orig_val = int(orig_bytes)
                sent_val = int(sent_bytes)
                if orig_val > 0 and sent_val >= 0:
                    details.append(f"压缩至 {sent_val / orig_val * 100:.1f}%")
            except (TypeError, ValueError):
                pass
        quality = info.get("quality")
        if quality is not None:
            details.append(f"画质 {quality}")
        details.append("灰度" if info.get("grayscale", False) else "彩色")
        if info.get("resized", False):
            orig_dims = info.get("original_dimensions") or info.get("orig_dimensions")
            sent_dims = info.get("compressed_dimensions") or info.get("sent_dimensions")
            if (
                isinstance(orig_dims, (list, tuple)) and len(orig_dims) == 2
                and isinstance(sent_dims, (list, tuple)) and len(sent_dims) == 2
            ):
                details.append(f"尺寸 {orig_dims[0]}×{orig_dims[1]}→{sent_dims[0]}×{sent_dims[1]}")
            else:
                details.append("已缩放尺寸")
        detail_str = "、".join(details)
        return f"{orig_text} → {sent_text}（{detail_str}）"

    def _show_fit(self) -> None:
        self.viewer.show_fit()

    def _show_actual(self) -> None:
        self.viewer.show_actual()

    def open_selected(self, *_args) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self.records):
            path = str(self.records[row]["path"])
            if not Path(path).exists():
                QMessageBox.information(self, "原图已移动", "原路径已失效，请使用“重新定位原图”选择移动后的文件。")
                return
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def locate_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.records):
            return
        path = Path(self.records[row]["path"])
        if not path.exists():
            QMessageBox.information(self, "原图已移动", "原路径已失效，请使用“重新定位原图”选择移动后的文件。")
            return
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def relink_selected(self) -> None:
        """Reconnect an old preview record to a source file the user moved."""
        row = self.table.currentRow()
        if not 0 <= row < len(self.records):
            QMessageBox.information(self, "重新定位原图", "请先在左侧选择一条图片记录。")
            return
        record = self.records[row]
        previous_path = str(record.get("path", ""))
        start_dir = str(Path(previous_path).parent) if previous_path else str(APP_DIR)
        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择移动后的原图",
            start_dir,
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tif *.tiff);;所有文件 (*.*)",
        )
        if not selected_path:
            return
        if record.get("_record_kind") == "ocr":
            expected_hash = str(record.get("hash", "") or "")
            try:
                actual_hash = image_hash(selected_path)
            except OSError as exc:
                QMessageBox.warning(self, "无法读取图片", str(exc))
                return
            if expected_hash and actual_hash != expected_hash:
                QMessageBox.warning(
                    self,
                    "图片不匹配",
                    "所选文件与这条 OCR 记录的原图内容不一致，未修改记录。",
                )
                return
            cache = self.repository.get("ocr_cache", {}) or {}
            cache_key = str(record.get("_cache_key", ""))
            cached = cache.get(cache_key)
            if not isinstance(cached, dict):
                QMessageBox.warning(self, "重新定位失败", "找不到对应的 OCR 缓存记录。")
                return
            cached["path"] = selected_path
            cached["file"] = Path(selected_path).name
            self.repository.set("ocr_cache", cache)
            self.repository.save_image_from_file(self.repository.ocr_image_key(cache_key), selected_path)
        else:
            history = list(self.repository.get("merge_history", []) or [])
            index = int(record.get("_merge_index", -1))
            if not 0 <= index < len(history) or not isinstance(history[index], dict):
                QMessageBox.warning(self, "重新定位失败", "找不到对应的拼接记录。")
                return
            old_key = self.repository.merge_image_key(previous_path)
            history[index]["output_path"] = selected_path
            history[index]["desc"] = Path(selected_path).name
            self.repository.set("merge_history", history)
            self.repository.remove_image_data(old_key)
            self.repository.save_image_from_file(self.repository.merge_image_key(selected_path), selected_path)

        self.refresh()
        show_bottom_right_toast(self, "重新定位成功", "已更新原图路径并保存独立图片缓存")

    def remove_selected(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.records):
            return
        if QMessageBox.question(self, "移出预览", "只移除预览与缓存记录，不删除图片文件。确定继续吗？") != QMessageBox.StandardButton.Yes:
            return
        record = self.records[row]
        if record.get("_record_kind") == "merge":
            target = os.path.normcase(os.path.abspath(str(record.get("path", ""))))
            history = list(self.repository.get("merge_history", []) or [])
            history = [
                item for item in history
                if os.path.normcase(os.path.abspath(str(item.get("output_path", "")))) != target
            ]
            self.repository.set("merge_history", history)
        else:
            cache = self.repository.get("ocr_cache", {}) or {}
            cache.pop(record.get("_cache_key", ""), None)
            self.repository.set("ocr_cache", cache)
        self.repository.remove_image_data(str(record.get("_image_cache_key", "")))
        self.refresh()
        show_bottom_right_toast(self, "移除成功", "已移出图片预览")


class KeysPage(QWidget):
    keysChanged = Signal()

    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.addWidget(section_label("密钥管理"))
        layout.addWidget(muted_label("密钥继续从原有 .env 文件加载，新旧界面完全共用。"))
        self.grid = QGridLayout()
        self.state_labels: dict[str, QLabel] = {}
        for row, (mode, name) in enumerate(MODE_NAMES.items()):
            frame = card()
            box = QHBoxLayout(frame)
            box.setContentsMargins(18, 16, 18, 16)
            box.addWidget(QLabel(name))
            box.addStretch()
            state = QLabel("● 已配置" if key_available(mode) else "○ 未配置")
            state.setStyleSheet("color:#16A269;" if key_available(mode) else "color:#C24A3A;")
            self.state_labels[mode] = state
            box.addWidget(state)
            self.grid.addWidget(frame, row // 2, row % 2)
        layout.addLayout(self.grid)
        buttons = QHBoxLayout()
        env_button = QPushButton("编辑密钥")
        env_button.setObjectName("primary")
        env_button.clicked.connect(self.edit_keys)
        raw_button = QPushButton("打开 .env")
        raw_button.clicked.connect(self.open_env)
        buttons.addWidget(env_button)
        buttons.addWidget(raw_button)
        buttons.addStretch()
        layout.addLayout(buttons)
        layout.addStretch()

    def open_env(self) -> None:
        password, ok = QInputDialog.getText(
            self, "密码验证", "请输入管理员密码：", QLineEdit.EchoMode.Password
        )
        if not ok:
            return
        if password != str(self.repository.get("unlock_password", "000")):
            QMessageBox.warning(self, "验证失败", "密码错误，无法打开 .env 文件")
            return
        env_path = APP_DIR / ".env"
        if not env_path.exists():
            env_path.touch()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(env_path)))

    def edit_keys(self) -> None:
        dialog = KeyEditorDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            self.keysChanged.emit()

    def refresh(self) -> None:
        for mode, label in self.state_labels.items():
            configured = key_available(mode)
            label.setText("● 已配置" if configured else "○ 未配置")
            label.setStyleSheet("color:#16A269;" if configured else "color:#C24A3A;")


class KeyEditorDialog(QDialog):
    ENV_FIELDS = [
        ("accurate", "高精度", "BAIDU_API_KEY", "BAIDU_SECRET_KEY"),
        ("basic", "快速", "BAIDU_API_KEY_BASIC", "BAIDU_SECRET_KEY_BASIC"),
        ("general", "通用", "BAIDU_API_KEY_GENERAL", "BAIDU_SECRET_KEY_GENERAL"),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("编辑 OCR 密钥")
        self.resize(650, 480)
        self.env_path = APP_DIR / ".env"
        self.values = self._read_values()
        self.inputs: dict[str, QLineEdit] = {}
        layout = QVBoxLayout(self)
        layout.addWidget(section_label("百度 OCR 接口密钥"))
        layout.addWidget(muted_label("内容保存到原有 .env 文件，新旧界面同时生效。", True))
        form = QFormLayout()
        for _mode, name, api_field, secret_field in self.ENV_FIELDS:
            heading = QLabel(name)
            heading.setStyleSheet("font-weight:700;margin-top:8px;")
            form.addRow(heading)
            api_input = QLineEdit(self.values.get(api_field, ""))
            secret_input = QLineEdit(self.values.get(secret_field, ""))
            api_input.setEchoMode(QLineEdit.EchoMode.Password)
            secret_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.inputs[api_field] = api_input
            self.inputs[secret_field] = secret_input
            form.addRow("API Key", api_input)
            form.addRow("Secret Key", secret_input)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("保存")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def _read_values(self) -> dict[str, str]:
        result: dict[str, str] = {}
        if self.env_path.exists():
            for raw in self.env_path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    result[key.strip()] = value.strip()
        return result

    def save(self) -> None:
        updates = {key: widget.text().strip() for key, widget in self.inputs.items()}
        original = self.env_path.read_text(encoding="utf-8").splitlines() if self.env_path.exists() else []
        output: list[str] = []
        handled: set[str] = set()
        for raw in original:
            stripped = raw.strip()
            key = stripped.split("=", 1)[0].strip() if "=" in stripped and not stripped.startswith("#") else ""
            if key in updates:
                output.append(f"{key}={updates[key]}")
                handled.add(key)
            else:
                output.append(raw)
        for key, value in updates.items():
            if key not in handled:
                output.append(f"{key}={value}")
        self.env_path.write_text("\n".join(output).rstrip() + "\n", encoding="utf-8")
        for key, value in updates.items():
            os.environ[key] = value
        qt_backend.update_credentials(updates)
        show_bottom_right_toast(self, "保存成功", "OCR 密钥已更新", prefer_main_window=True)
        self.accept()


class EditableRulesDialog(QDialog):
    """Reusable native table editor for rule collections."""

    def __init__(self, title: str, headers: list[str], rows: list[list[Any]],
                 save_callback, default_row: list[Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(max(720, len(headers) * 145), 620)
        self.save_callback = save_callback
        self.default_row = [str(value) for value in default_row]
        layout = QVBoxLayout(self)
        layout.addWidget(section_label(title))
        toolbar = QHBoxLayout()
        add = QPushButton("添加")
        add.clicked.connect(self.add_row)
        delete = QPushButton("删除选中")
        delete.clicked.connect(self.delete_rows)
        up = QPushButton("上移")
        up.clicked.connect(lambda: self.move_row(-1))
        down = QPushButton("下移")
        down.clicked.connect(lambda: self.move_row(1))
        toolbar.addWidget(add)
        toolbar.addWidget(delete)
        toolbar.addWidget(up)
        toolbar.addWidget(down)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.table)
        for row in rows:
            self._append([str(value) for value in row])
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("保存")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def _append(self, values: list[str]) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column in range(self.table.columnCount()):
            self.table.setItem(row, column, QTableWidgetItem(values[column] if column < len(values) else ""))

    def add_row(self) -> None:
        self._append(self.default_row)
        self.table.selectRow(self.table.rowCount() - 1)

    def delete_rows(self) -> None:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)

    def move_row(self, direction: int) -> None:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        if len(rows) != 1:
            return
        old = rows[0]
        new = old + direction
        if not 0 <= new < self.table.rowCount():
            return
        values = [self.table.item(old, column).text() if self.table.item(old, column) else ""
                  for column in range(self.table.columnCount())]
        self.table.removeRow(old)
        self.table.insertRow(new)
        for column, value in enumerate(values):
            self.table.setItem(new, column, QTableWidgetItem(value))
        self.table.selectRow(new)

    def save(self) -> None:
        rows = []
        for row in range(self.table.rowCount()):
            rows.append([
                self.table.item(row, column).text().strip() if self.table.item(row, column) else ""
                for column in range(self.table.columnCount())
            ])
        try:
            self.save_callback(rows)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "规则格式错误", str(exc))
            return
        show_bottom_right_toast(self, "保存成功", f"{self.windowTitle()}已更新", prefer_main_window=True)
        self.accept()


class ReportSettingsDialog(QDialog):
    def __init__(self, repository: Repository, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.setWindowTitle("报告格式")
        self.resize(480, 280)
        layout = QVBoxLayout(self)
        layout.addWidget(section_label("报告格式设置"))
        form = QFormLayout()
        self.format_combo = QComboBox()
        for format_key, format_name in REPORT_FORMAT_NAMES.items():
            self.format_combo.addItem(format_name, format_key)
        current_format = str(repository.get("report_format", "legacy"))
        current_index = self.format_combo.findData(current_format)
        self.format_combo.setCurrentIndex(current_index if current_index >= 0 else 0)
        self.separator_combo = QComboBox()
        self.separator_combo.addItems(["line", "blank"])
        current_separator = str(repository.get("report_separator", "line"))
        if self.separator_combo.findText(current_separator) < 0:
            self.separator_combo.addItem(current_separator)
        self.separator_combo.setCurrentText(current_separator)
        form.addRow("报告格式", self.format_combo)
        form.addRow("分类分隔", self.separator_combo)
        layout.addLayout(form)
        layout.addWidget(muted_label("Markdown 分组表格列顺序为：辈分、a组、c组、b组、d组；同组多条名称使用 <br> 放在同一单元格内。", True))
        save = QPushButton("保存")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        layout.addWidget(save, 0, Qt.AlignmentFlag.AlignRight)

    def save(self) -> None:
        self.repository.set("report_format", str(self.format_combo.currentData() or "legacy"))
        self.repository.set("report_separator", self.separator_combo.currentText())
        show_bottom_right_toast(self, "保存成功", "报告格式设置已更新", prefer_main_window=True)
        self.accept()


class RulesPage(QWidget):
    def __init__(self, repository: Repository) -> None:
        super().__init__()
        self.repository = repository
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        top = QHBoxLayout()
        top.addWidget(section_label("规则尺寸"))
        top.addStretch()
        layout.addLayout(top)
        layout.addWidget(muted_label("尺寸、清理、替换、字体、空格和报告规则均与经典版共用。"))
        frame = card()
        form = QGridLayout(frame)
        form.setContentsMargins(22, 20, 22, 20)
        form.addWidget(QLabel("模式"), 0, 0)
        form.addWidget(QLabel("最小宽度"), 0, 1)
        form.addWidget(QLabel("最大宽度"), 0, 2)
        form.addWidget(QLabel("最小高度"), 0, 3)
        form.addWidget(QLabel("最大高度"), 0, 4)
        self.inputs: dict[str, QSpinBox] = {}
        limits = self.repository.limits()
        for row, (mode, name) in enumerate(MODE_NAMES.items(), start=1):
            form.addWidget(QLabel(name), row, 0)
            for column, suffix in enumerate(("min_width", "max_width", "min_height", "max_height"), start=1):
                key = f"{mode}_{suffix}"
                spin = QSpinBox()
                if "width" in suffix:
                    spin.setRange(0, 8192)
                else:
                    spin.setRange(0, 100000)
                spin.setValue(int(limits[key]))
                self.inputs[key] = spin
                form.addWidget(spin, row, column)
        layout.addWidget(frame)
        save = QPushButton("保存规则")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        layout.addWidget(save, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addSpacing(8)
        layout.addWidget(section_label("数据处理规则"))
        rule_grid = QGridLayout()
        rule_actions = [
            ("过滤清理规则", self.edit_filters, "设置需要从报告中排除的文字或符号"),
            ("文字替换规则", self.edit_replacements, "按顺序执行查找与替换"),
            ("字体样式规则", self.edit_font_styles, "按前缀设置颜色、字体和自动分组"),
            ("空格规则预设", self.edit_space_presets, "维护自定义字符与规则预设"),
            ("报告格式", self.edit_report_settings, "设置报告格式与分类分隔方式"),
        ]
        for index, (title, handler, description) in enumerate(rule_actions):
            frame = card()
            box = QVBoxLayout(frame)
            box.setContentsMargins(16, 14, 16, 14)
            box.addWidget(QLabel(title))
            box.addWidget(muted_label(description, True))
            button = QPushButton("编辑")
            button.clicked.connect(handler)
            box.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
            rule_grid.addWidget(frame, index // 3, index % 3)
        layout.addLayout(rule_grid)
        layout.addStretch()

    def save(self) -> None:
        password, ok = QInputDialog.getText(self, "密码验证", "请输入管理员密码：", QLineEdit.EchoMode.Password)
        if not ok:
            return
        if password != str(self.repository.get("unlock_password", "000")):
            QMessageBox.warning(self, "验证失败", "密码错误")
            return
        values = {key: spin.value() for key, spin in self.inputs.items()}
        for mode in MODE_NAMES:
            if values[f"{mode}_min_width"] > values[f"{mode}_max_width"] or values[f"{mode}_min_height"] > values[f"{mode}_max_height"]:
                QMessageBox.warning(self, "规则错误", f"{MODE_NAMES[mode]}的最小值不能大于最大值")
                return
        self.repository.set("size_limits", values)
        show_bottom_right_toast(self, "保存成功", "尺寸规则已保存，新旧界面同时生效。")

    def edit_filters(self) -> None:
        values = self.repository.get("filter_rules", []) or []

        def save(rows):
            self.repository.set("filter_rules", [row[0] for row in rows if row[0]])

        EditableRulesDialog("过滤清理规则", ["过滤文字或符号"], [[value] for value in values],
                            save, [""], self).exec()

    def edit_replacements(self) -> None:
        rules = self.repository.get("replace_rules", []) or []
        rows = [[rule.get("find", ""), rule.get("replace", "")] for rule in rules if isinstance(rule, dict)]

        def save(new_rows):
            self.repository.set("replace_rules", [
                {"find": find, "replace": replace} for find, replace in new_rows if find
            ])

        EditableRulesDialog("文字替换规则", ["查找", "替换为"], rows,
                            save, ["", ""], self).exec()

    def edit_font_styles(self) -> None:
        rules = self.repository.get("font_style_rules", {}) or {}
        rows = []
        for prefix, rule in rules.items():
            rows.append([
                prefix, rule.get("font_family", "Microsoft YaHei UI"), rule.get("font_size", 18),
                rule.get("font_weight", "normal"), rule.get("color", "#FF0000"),
                rule.get("target_group", "auto"), rule.get("description", ""),
                "是" if rule.get("enabled", True) else "否",
            ])

        def save(new_rows):
            output = {}
            for prefix, family, size, weight, color, target, description, enabled in new_rows:
                if not prefix:
                    continue
                size_value = int(size)
                if size_value < 6 or size_value > 96:
                    raise ValueError(f"规则“{prefix}”的字号必须在 6～96 之间")
                if target not in {"auto", "none", "A", "B", "C", "D"}:
                    raise ValueError(f"规则“{prefix}”的目标分组无效")
                output[prefix] = {
                    "font_family": family or "Microsoft YaHei UI", "font_size": size_value,
                    "font_weight": weight or "normal", "color": color or "#000000",
                    "target_group": target, "description": description,
                    "enabled": enabled.lower() not in {"否", "false", "0", "no"},
                }
            self.repository.set("font_style_rules", output)

        headers = ["前缀", "字体", "字号", "粗细", "颜色", "目标组", "描述", "启用"]
        defaults = ["", "Microsoft YaHei UI", "18", "normal", "#FF0000", "auto", "", "是"]
        EditableRulesDialog("字体样式规则", headers, rows, save, defaults, self).exec()

    def edit_space_presets(self) -> None:
        presets = self.repository.get("space_presets", {}) or {}
        rows = []
        for name, preset in presets.items():
            rows.append([
                name, preset.get("description", ""), preset.get("custom_chars", ""),
                json.dumps(preset.get("rules", []), ensure_ascii=False),
            ])

        def save(new_rows):
            output = {}
            for name, description, custom_chars, rules_json in new_rows:
                if not name:
                    continue
                rules = json.loads(rules_json or "[]")
                if not isinstance(rules, list):
                    raise ValueError(f"预设“{name}”的规则必须是 JSON 列表")
                output[name] = {"custom_chars": custom_chars, "rules": rules, "description": description}
            self.repository.set("space_presets", output)

        EditableRulesDialog("空格规则预设", ["名称", "描述", "自定义字符", "规则 JSON"], rows,
                            save, ["新预设", "", "", "[]"], self).exec()

    def edit_report_settings(self) -> None:
        ReportSettingsDialog(self.repository, self).exec()


class ExportHistoryDialog(QDialog):
    def __init__(self, repository: Repository, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.setWindowTitle("导出历史管理")
        self.resize(1040, 680)
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(section_label("导出历史管理"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索文件名或内容")
        self.search.setMaximumWidth(300)
        self.search.textChanged.connect(self.apply_filter)
        top.addWidget(self.search)
        top.addStretch()
        self.limit = QSpinBox()
        self.limit.setRange(10, 10000)
        self.limit.setValue(int(repository.get("export_history_limit", 500) or 500))
        self.limit.valueChanged.connect(lambda value: repository.set("export_history_limit", value))
        top.addWidget(QLabel("记录上限"))
        top.addWidget(self.limit)
        layout.addLayout(top)

        body = QHBoxLayout()
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["时间", "文件", "行数", "字符", "大小", "备份"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.itemSelectionChanged.connect(self.show_preview)
        body.addWidget(self.table, 3)
        right = QVBoxLayout()
        right.addWidget(section_label("内容预览"))
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        right.addWidget(self.preview, 1)
        for title, handler in [
            ("打开文件", self.open_file), ("另存副本", self.save_copy),
            ("删除记录", self.delete_selected), ("打包全部备份", self.pack_backups),
            ("清空所有", self.clear_all),
        ]:
            button = QPushButton(title)
            button.clicked.connect(handler)
            right.addWidget(button)
        body.addLayout(right, 2)
        layout.addLayout(body, 1)
        self.all_records: list[dict[str, Any]] = []
        self.records: list[dict[str, Any]] = []
        self.refresh()

    def refresh(self) -> None:
        self.repository.reload()
        self.all_records = list(self.repository.get("export_history", []) or [])
        self.apply_filter()

    def apply_filter(self, *_args) -> None:
        query = self.search.text().strip().lower()
        self.records = [record for record in self.all_records
                        if not query or query in (str(record.get("file_name", "")) + " " + str(record.get("content", ""))).lower()]
        self.table.setRowCount(len(self.records))
        for row, record in enumerate(self.records):
            size = int(record.get("size_bytes", 0) or 0)
            values = [
                str(record.get("timestamp", ""))[:19].replace("T", " "),
                record.get("file_name", ""), record.get("line_count", 0),
                record.get("char_count", 0), f"{size / 1024:.1f} KB",
                "是" if record.get("backup_path") else "否",
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, column, cell)
        self.preview.clear()

    def selected_record(self) -> dict[str, Any] | None:
        row = self.table.currentRow()
        return self.records[row] if 0 <= row < len(self.records) else None

    def show_preview(self) -> None:
        record = self.selected_record()
        self.preview.setPlainText(str(record.get("content", "")) if record else "")

    def source_path(self, record: dict[str, Any]) -> Path | None:
        for key in ("file_path", "backup_path"):
            value = record.get(key)
            if value and Path(value).exists():
                return Path(value)
        return None

    def open_file(self) -> None:
        record = self.selected_record()
        source = self.source_path(record) if record else None
        if source:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(source)))
        else:
            QMessageBox.warning(self, "文件不存在", "原文件和备份文件均不存在")

    def save_copy(self) -> None:
        record = self.selected_record()
        if not record:
            return
        source = self.source_path(record)
        default = str(record.get("file_name", "导出记录.txt"))
        target, _ = QFileDialog.getSaveFileName(self, "另存副本", default)
        if not target:
            return
        if source:
            shutil.copy2(source, target)
        else:
            Path(target).write_text(str(record.get("content", "")), encoding="utf-8")
        show_bottom_right_toast(self, "另存成功", f"已保存至 {Path(target).name}")

    def _verify_password(self) -> bool:
        password, ok = QInputDialog.getText(self, "密码验证", "请输入管理员密码：", QLineEdit.EchoMode.Password)
        return bool(ok and password == str(self.repository.get("unlock_password", "000")))

    def delete_selected(self) -> None:
        record = self.selected_record()
        if not record:
            return
        if not self._verify_password():
            QMessageBox.warning(self, "验证失败", "密码错误或操作已取消")
            return
        for index, item in enumerate(self.all_records):
            if item is record or item == record:
                self.all_records.pop(index)
                break
        self.repository.set("export_history", self.all_records)
        self.apply_filter()
        show_bottom_right_toast(self, "删除成功", "导出记录已删除")

    def clear_all(self) -> None:
        if not self.all_records or not self._verify_password():
            return
        if QMessageBox.question(self, "确认清空", f"确定清空全部 {len(self.all_records)} 条导出记录吗？") != QMessageBox.StandardButton.Yes:
            return
        self.all_records = []
        self.repository.set("export_history", [])
        self.apply_filter()
        show_bottom_right_toast(self, "清空完成", "导出历史记录已全部清空")

    def pack_backups(self) -> None:
        sources = [self.source_path(record) for record in self.all_records]
        sources = [source for source in sources if source]
        if not sources:
            QMessageBox.information(self, "提示", "没有可打包的导出文件")
            return
        target, _ = QFileDialog.getSaveFileName(self, "打包导出历史", "导出历史.zip", "ZIP (*.zip)")
        if not target:
            return
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            used: set[str] = set()
            for source in sources:
                name = source.name
                if name in used:
                    name = f"{source.stem}_{len(used)}{source.suffix}"
                used.add(name)
                archive.write(source, name)
        show_bottom_right_toast(self, "打包完成", f"已打包 {len(sources)} 个文件")


class SettingsDialog(QDialog):
    def __init__(self, repository: Repository, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.setWindowTitle("设置")
        self.resize(720, 780)
        self.setMinimumSize(620, 420)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 18, 20, 18)
        scroll.setWidget(content)
        outer_layout.addWidget(scroll)
        app_section = CollapsibleSection("应用设置", expanded=True)
        layout.addWidget(app_section)
        form = QFormLayout()
        self.history_limit = QSpinBox()
        self.history_limit.setRange(10, 10000)
        self.history_limit.setValue(int(repository.get("history_limit", 100) or 100))
        self.gallery_limit = QSpinBox()
        self.gallery_limit.setRange(10, 1000)
        self.gallery_limit.setValue(int(repository.get("gallery_ocr_limit", 30) or 30))
        form.addRow("历史记录上限", self.history_limit)
        form.addRow("图片预览数量", self.gallery_limit)
        self.merge_path = QLineEdit(str(repository.get("merge_save_path", "") or ""))
        self.export_path = QLineEdit(str(repository.get("export_save_path", "") or ""))
        merge_row = QHBoxLayout()
        merge_row.addWidget(self.merge_path)
        merge_browse = QPushButton("浏览")
        merge_browse.clicked.connect(lambda: self.choose_dir(self.merge_path))
        merge_row.addWidget(merge_browse)
        export_row = QHBoxLayout()
        export_row.addWidget(self.export_path)
        export_browse = QPushButton("浏览")
        export_browse.clicked.connect(lambda: self.choose_dir(self.export_path))
        export_row.addWidget(export_browse)
        form.addRow("拼接图片目录", merge_row)
        form.addRow("导出文件目录", export_row)
        self.excel_export_format = QComboBox()
        for format_key, format_name in EXCEL_EXPORT_FORMAT_NAMES.items():
            self.excel_export_format.addItem(format_name, format_key)
        current_excel_format = str(repository.get("excel_export_format", "grouped") or "grouped")
        current_index = self.excel_export_format.findData(current_excel_format)
        self.excel_export_format.setCurrentIndex(
            current_index if current_index >= 0 else self.excel_export_format.findData("grouped")
        )
        form.addRow("Excel默认导出格式", self.excel_export_format)
        self.report_format = QComboBox()
        for format_key, format_name in REPORT_FORMAT_NAMES.items():
            self.report_format.addItem(format_name, format_key)
        current_report_format = str(repository.get("report_format", "legacy") or "legacy")
        report_format_index = self.report_format.findData(current_report_format)
        self.report_format.setCurrentIndex(report_format_index if report_format_index >= 0 else 0)
        form.addRow("文本报告展示格式", self.report_format)
        self.swap_bc_max_chars = QSpinBox()
        self.swap_bc_max_chars.setRange(1, 100)
        self.swap_bc_max_chars.setValue(
            max(1, int(repository.get("swap_bc_max_chars", 6) or 6))
        )
        self.swap_bc_max_chars.setToolTip(
            "按 Y 调换 A 上方 B/C 组时，仅当该 B/C 组字数严格小于此值才调换位置并改组"
        )
        form.addRow("调换 B/C 组字数上限（小于）", self.swap_bc_max_chars)
        self.c_below_b_prefixes = QLineEdit(
            str(repository.get("c_below_b_prefixes", "") or "")
        )
        self.c_below_b_prefixes.setPlaceholderText("多个开头字可用逗号、顿号或空格分隔，留空不启用")
        self.c_below_b_prefixes.setToolTip(
            "同分类中，若 C 组紧邻下方为 B 组，且该 B 组的下一条目开头匹配此处设置的字/词，则将该 B 组改为 C 组"
        )
        form.addRow("C 下 B→C 下一条开头字", self.c_below_b_prefixes)
        self.a_sort_x_height_factor = QDoubleSpinBox()
        self.a_sort_x_height_factor.setRange(0.0, 1.0)
        self.a_sort_x_height_factor.setSingleStep(0.1)
        self.a_sort_x_height_factor.setDecimals(2)
        try:
            factor_val = float(repository.get("a_sort_x_height_factor", 0.5))
        except (TypeError, ValueError):
            factor_val = 0.5
        self.a_sort_x_height_factor.setValue(max(0.0, min(1.0, factor_val)))
        self.a_sort_x_height_factor.setToolTip(
            "同分类按 X 从大到小排序时，A 组临时使用 x + 系数 × height 参与排序（不改动原坐标），便于 A 组排在 C 组前面"
        )
        form.addRow("A 组排序 X 偏移（×height）", self.a_sort_x_height_factor)
        self.grayscale_compress = QCheckBox("启用（超限压缩时先转为黑白灰度图）")
        self.grayscale_compress.setChecked(
            bool(repository.get("grayscale_compress", False))
        )
        self.grayscale_compress.setToolTip(
            "当图片体积或像素超过接口限制需要压缩发送时，先转为黑白灰度图再压缩，"
            "以便在相同体积上限下保留更高的文字清晰度；仅作用于临时发送图片，不会修改原图或本地图库缓存"
        )
        form.addRow("超限压缩时转为灰度图", self.grayscale_compress)
        app_section.add_layout(form)
        limit_section = CollapsibleSection("每日识别限制", expanded=True)
        layout.addWidget(limit_section)
        limit_form = QFormLayout()
        self.daily_limit_enabled: dict[str, QCheckBox] = {}
        self.daily_limit_count: dict[str, QSpinBox] = {}
        self.daily_limit_status: dict[str, QLabel] = {}
        for mode in ("accurate", "general"):
            daily_limit = repository.daily_ocr_limit_config(mode)
            enabled = QCheckBox("启用")
            enabled.setChecked(bool(daily_limit.get("enabled", False)))
            count = QSpinBox()
            count.setRange(1, 100000)
            try:
                count.setValue(max(1, int(daily_limit.get("max_count", 10))))
            except (TypeError, ValueError):
                count.setValue(10)
            enabled.setEnabled(False)
            count.setEnabled(False)
            self.daily_limit_enabled[mode] = enabled
            self.daily_limit_count[mode] = count
            limit_form.addRow(f"{MODE_NAMES[mode]}识别开关", enabled)
            limit_form.addRow(f"{MODE_NAMES[mode]}每日最多接口调用", count)
            status = muted_label("")
            self.daily_limit_status[mode] = status
            limit_form.addRow("今日剩余", status)
        unlock_limit = QPushButton("解锁修改")
        unlock_limit.clicked.connect(self.unlock_daily_limit)
        limit_form.addRow("", unlock_limit)
        limit_section.add_layout(limit_form)
        limit_section.add_widget(muted_label("快速识别不受限制；修改高精度或通用的每日限额、开关前需输入管理员密码。当天次数会在次日自动归零。", True))
        self.refresh_daily_limit_status()
        maintenance_section = CollapsibleSection("数据维护", expanded=False)
        layout.addWidget(maintenance_section)
        maintenance = QGridLayout()
        data_info = QPushButton("数据文件信息")
        data_info.clicked.connect(self.show_data_info)
        backup = QPushButton("备份全部数据")
        backup.clicked.connect(self.backup_data)
        clear_cache = QPushButton("清空 OCR 缓存")
        clear_cache.clicked.connect(self.clear_cache)
        export_history = QPushButton("导出历史管理")
        export_history.clicked.connect(lambda: ExportHistoryDialog(self.repository, self).exec())
        maintenance.addWidget(data_info, 0, 0)
        maintenance.addWidget(backup, 0, 1)
        maintenance.addWidget(clear_cache, 1, 0)
        maintenance.addWidget(export_history, 1, 1)
        maintenance_section.add_layout(maintenance)
        maintenance_section.add_widget(muted_label("备份会保存完整 ocr_data.json；清空缓存不会删除图片和识别历史。", True))
        security_section = CollapsibleSection("安全设置", expanded=False)
        layout.addWidget(security_section)
        password_form = QFormLayout()
        self.old_password = QLineEdit()
        self.old_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.old_password.setPlaceholderText("请输入当前管理员密码")
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_password.setPlaceholderText("请输入新密码")
        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password.setPlaceholderText("再次输入新密码")
        password_form.addRow("旧密码", self.old_password)
        password_form.addRow("新密码", self.new_password)
        password_form.addRow("确认新密码", self.confirm_password)
        security_section.add_layout(password_form)
        password_actions = QHBoxLayout()
        change_password = QPushButton("修改密码")
        change_password.clicked.connect(self.change_password)
        password_actions.addWidget(change_password)
        self.password_status = muted_label("")
        password_actions.addWidget(self.password_status)
        password_actions.addStretch()
        security_section.add_layout(password_actions)
        buttons = QHBoxLayout()
        save = QPushButton("保存")
        save.setObjectName("primary")
        save.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(save)
        buttons.setContentsMargins(20, 0, 20, 12)
        outer_layout.addLayout(buttons)

    def accept(self) -> None:
        self.repository.set("history_limit", self.history_limit.value())
        self.repository.set("gallery_ocr_limit", self.gallery_limit.value())
        self.repository.set("merge_save_path", self.merge_path.text().strip())
        self.repository.set("export_save_path", self.export_path.text().strip())
        self.repository.set(
            "excel_export_format", str(self.excel_export_format.currentData() or "grouped")
        )
        self.repository.set("report_format", str(self.report_format.currentData() or "legacy"))
        self.repository.set("swap_bc_max_chars", self.swap_bc_max_chars.value())
        self.repository.set("c_below_b_prefixes", self.c_below_b_prefixes.text().strip())
        self.repository.set("a_sort_x_height_factor", round(self.a_sort_x_height_factor.value(), 2))
        self.repository.set("grayscale_compress", self.grayscale_compress.isChecked())
        if getattr(self, "daily_limit_unlocked", False):
            limits = self.repository.get("daily_ocr_limits", {}) or {}
            limits = dict(limits) if isinstance(limits, dict) else {}
            for mode in ("accurate", "general"):
                previous = self.repository.daily_ocr_limit_config(mode)
                limits[mode] = {
                    "enabled": self.daily_limit_enabled[mode].isChecked(),
                    "max_count": self.daily_limit_count[mode].value(),
                    "date": str(previous.get("date", "")),
                    "used": previous.get("used", 0),
                }
            self.repository.set("daily_ocr_limits", limits)
            status_lines = []
            for mode in ("accurate", "general"):
                if self.daily_limit_enabled[mode].isChecked():
                    status_lines.append(
                        f"{MODE_NAMES[mode]}识别：已启用，每日最多 {self.daily_limit_count[mode].value()} 次接口调用"
                    )
                else:
                    status_lines.append(f"{MODE_NAMES[mode]}识别：未启用")
            show_bottom_right_toast(
                self, "每日识别限制已保存", "；".join(status_lines), prefer_main_window=True
            )
        else:
            show_bottom_right_toast(self, "设置已保存", "应用设置已更新", prefer_main_window=True)
        super().accept()

    def refresh_daily_limit_status(self) -> None:
        for mode in ("accurate", "general"):
            allowed, used, max_count = self.repository.daily_ocr_limit_status(mode)
            config = self.repository.daily_ocr_limit_config(mode)
            if not config.get("enabled", False):
                text = "未启用，不限额"
            else:
                remaining = max(0, max_count - used)
                text = f"已用 {used}/{max_count}，剩余 {remaining} 次"
            self.daily_limit_status[mode].setText(text)

    def unlock_daily_limit(self) -> None:
        if not self._verify_password():
            QMessageBox.warning(self, "验证失败", "密码错误或操作已取消")
            return
        self.daily_limit_unlocked = True
        for mode in ("accurate", "general"):
            self.daily_limit_enabled[mode].setEnabled(True)
            self.daily_limit_count[mode].setEnabled(True)
        self.daily_limit_count["accurate"].setFocus()

    def change_password(self) -> None:
        old = self.old_password.text()
        new = self.new_password.text()
        confirm = self.confirm_password.text()
        if old != str(self.repository.get("unlock_password", "000")):
            self.password_status.setStyleSheet("color:#C24A3A;")
            self.password_status.setText("旧密码错误")
            return
        if not new:
            self.password_status.setStyleSheet("color:#C24A3A;")
            self.password_status.setText("新密码不能为空")
            return
        if new != confirm:
            self.password_status.setStyleSheet("color:#C24A3A;")
            self.password_status.setText("两次新密码不一致")
            return
        self.repository.set("unlock_password", new)
        self.old_password.clear()
        self.new_password.clear()
        self.confirm_password.clear()
        self.password_status.setStyleSheet("color:#16A269;")
        self.password_status.setText("密码已修改")
        show_bottom_right_toast(self, "修改成功", "管理员密码已更新")

    def choose_dir(self, target: QLineEdit) -> None:
        directory = QFileDialog.getExistingDirectory(self, "选择目录", target.text() or str(APP_DIR))
        if directory:
            target.setText(directory)

    def _verify_password(self) -> bool:
        password, ok = QInputDialog.getText(self, "密码验证", "请输入管理员密码：", QLineEdit.EchoMode.Password)
        return bool(ok and password == str(self.repository.get("unlock_password", "000")))

    def backup_data(self) -> None:
        source = APP_DIR / "ocr_data.json"
        if not source.exists():
            QMessageBox.warning(self, "无法备份", "ocr_data.json 不存在")
            return
        default = f"ocr_data_backup_{datetime.now():%Y%m%d_%H%M%S}.json"
        target, _ = QFileDialog.getSaveFileName(self, "备份全部数据", default, "JSON (*.json)")
        if target:
            shutil.copy2(source, target)
            show_bottom_right_toast(self, "备份完成", "全部配置、历史、统计和缓存索引已备份。")

    def clear_cache(self) -> None:
        cache = self.repository.get("ocr_cache", {}) or {}
        if not cache:
            QMessageBox.information(self, "提示", "OCR 缓存已经为空")
            return
        if not self._verify_password():
            QMessageBox.warning(self, "验证失败", "密码错误或操作已取消")
            return
        if QMessageBox.question(self, "确认清空", f"确定清空 {len(cache)} 条 OCR 缓存吗？") == QMessageBox.StandardButton.Yes:
            self.repository.set("ocr_cache", {})
            show_bottom_right_toast(self, "清理完成", "OCR 缓存索引已清空，图片和识别历史未删除。")

    def show_data_info(self) -> None:
        data_path = APP_DIR / "ocr_data.json"
        size = data_path.stat().st_size if data_path.exists() else 0
        history = len(self.repository.get("history", []) or [])
        exports = len(self.repository.get("export_history", []) or [])
        cache = len(self.repository.get("ocr_cache", {}) or {})
        QMessageBox.information(
            self, "数据文件信息",
            f"数据文件：{data_path}\n文件大小：{size / 1024 / 1024:.2f} MB\n\n"
            f"识别历史：{history} 条\n导出历史：{exports} 条\nOCR 缓存：{cache} 条",
        )


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.repository = Repository()
        # Keep the native title bar controls and use the visible app icon for
        # the title bar and Windows taskbar entry.
        self.setWindowTitle("\u200b")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1000, 680)
        config = self.repository.get("qt_window_config", {}) or {}
        self.resize(int(config.get("width", 1050)), int(config.get("height", 730)))
        self._responsive_key: tuple[int, int] | None = None
        self._responsive_ui_scale = 1.0
        self._build()
        # Text-safe button widths increase the layout's true minimum width.
        # Keep the window above that value so Qt never compresses controls
        # into each other during a resize.
        safe_size = self.minimumSizeHint()
        self.setMinimumSize(
            max(1000, safe_size.width()),
            max(680, safe_size.height()),
        )

    def _build(self) -> None:
        root = QWidget()
        root.setObjectName("appRoot")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        header = QFrame()
        self.header = header
        header.setObjectName("header")
        header.setFixedHeight(48)
        header_layout = QHBoxLayout(header)
        self.header_layout = header_layout
        header_layout.setContentsMargins(18, 0, 14, 0)
        header_layout.setSpacing(8)
        menu = QLabel("☰")
        self.menu_label = menu
        menu.setFixedWidth(18)
        menu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        menu.setStyleSheet("font-size:16px;color:#4F545B;")

        logo = QWidget()
        self.logo_widget = logo
        logo.setFixedSize(18, 20)
        logo_layout = QHBoxLayout(logo)
        logo_layout.setContentsMargins(1, 2, 1, 2)
        logo_layout.setSpacing(2)
        self.logo_bars: list[QFrame] = []
        for height in (7, 12, 16):
            bar = QFrame()
            bar.setFixedSize(4, height)
            bar.setStyleSheet(f"background:{YELLOW};border-radius:1px;")
            logo_layout.addWidget(bar, 0, Qt.AlignmentFlag.AlignBottom)
            self.logo_bars.append(bar)

        title = QLabel("OCR 数据分类工具")
        title.setObjectName("appTitle")
        header_layout.addWidget(menu)
        header_layout.addSpacing(2)
        header_layout.addWidget(logo)
        header_layout.addSpacing(1)
        header_layout.addWidget(title)
        header_layout.addStretch()

        self.font_size_label = QLabel("字号")
        font_config = self.repository.get("font_config", {}) or {}
        initial_font_size = max(8, min(30, int(font_config.get("font_size", 11) or 11)))
        self.font_size = QComboBox()
        self.font_size.addItems([str(size) for size in range(8, 31)])
        self.font_size.setCurrentText(str(initial_font_size))
        self.font_size.setFixedSize(64, 30)
        self.font_size.setToolTip("调整分类表格和文本报告的字号")
        self.font_size.setStyleSheet(
            "QComboBox {min-height:0;max-height:28px;padding:0 7px;"
            "background:#FFFFFF;border:1px solid #E2E5E9;border-radius:6px;}"
        )

        settings = QPushButton("⚙  设置")
        self.settings_button = settings
        settings.setFixedHeight(30)
        settings.setStyleSheet(
            "border:0;background:transparent;padding:0 8px;"
            "font-size:12px;color:#4F545B;"
        )
        settings.clicked.connect(self.open_settings)
        help_button = QPushButton("ⓘ  帮助")
        self.help_button = help_button
        help_button.setFixedHeight(30)
        help_button.setStyleSheet(
            "border:0;background:transparent;padding:0 8px;"
            "font-size:12px;color:#4F545B;"
        )
        help_button.clicked.connect(self.show_help)
        header_layout.addWidget(self.font_size_label)
        header_layout.addWidget(self.font_size)
        header_layout.addSpacing(2)
        header_layout.addWidget(settings)
        header_layout.addWidget(help_button)
        root_layout.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        root_layout.addLayout(body, 1)

        sidebar = QFrame()
        self.sidebar = sidebar
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(150)
        sidebar_layout = QVBoxLayout(sidebar)
        self.sidebar_layout = sidebar_layout
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        self.sidebar_menu = QWidget()
        self.sidebar_menu.setFixedHeight(32)
        self.sidebar_menu_layout = QHBoxLayout(self.sidebar_menu)
        self.sidebar_menu_layout.setContentsMargins(16, 0, 0, 0)
        self.sidebar_menu_layout.setSpacing(0)
        self.sidebar_menu_icon = QLabel()
        self.sidebar_menu_qicon = sidebar_icon("menu")
        self.sidebar_menu_icon.setPixmap(
            self.sidebar_menu_qicon.pixmap(QSize(14, 14))
        )
        self.sidebar_menu_layout.addWidget(self.sidebar_menu_icon)
        self.sidebar_menu_layout.addStretch()
        sidebar_layout.addWidget(self.sidebar_menu)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.stack = QStackedWidget()

        self.home_page = HomePage(self.repository)
        self.ocr_page = OCRPage(self.repository)
        self.ocr_page.top_notice_bar.setParent(self)
        self.ocr_page.top_notice_bar.setFixedWidth(380)
        self.ocr_page.top_notice_bar.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum
        )
        self.ocr_page.top_notice_bar.hide()
        self.gallery_page = GalleryPage(self.repository)
        self.history_page = HistoryPage(self.repository)
        self.keys_page = KeysPage(self.repository)
        self.stats_page = StatsPage(self.repository)
        self.rules_page = RulesPage(self.repository)
        pages = [
            ("home", "首页", self.home_page),
            ("ocr", "OCR 识别", self.ocr_page),
            ("image", "图片预览", self.gallery_page),
            ("history", "历史记录", self.history_page),
            ("key", "密钥管理", self.keys_page),
            ("stats", "统计", self.stats_page),
            ("rules", "规则尺寸", self.rules_page),
        ]
        self.nav_buttons: list[QPushButton] = []
        for index, (icon, name, page) in enumerate(pages):
            self.stack.addWidget(page)
            button = QPushButton(f"  {name}")
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setIcon(sidebar_icon(icon))
            button.setIconSize(QSize(18, 18))
            button.clicked.connect(lambda _checked=False, i=index: self.open_page(i))
            self.nav_group.addButton(button)
            self.nav_buttons.append(button)
            sidebar_layout.addWidget(button)
        sidebar_layout.addStretch()

        self.status_frame = QFrame()
        self.status_frame.setStyleSheet("background:#FFFFFF;border-top:1px solid #E8EAED;")
        status_layout = QHBoxLayout(self.status_frame)
        self.status_layout = status_layout
        status_layout.setContentsMargins(16, 9, 10, 9)
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color:#3B82F6;")
        self._raw_status_text = "就绪"
        self.status_text = QLabel("就绪")
        self.status_text.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.status_text.setStyleSheet("color:#6F747C;font-size:12px;")
        status_layout.addWidget(self.status_dot)
        status_layout.addWidget(self.status_text, 1)
        sidebar_layout.addWidget(self.status_frame)
        body.addWidget(sidebar)
        body.addWidget(self.stack, 1)

        self.ocr_page.statusChanged.connect(self.set_status)
        self.ocr_page.dataChanged.connect(self.refresh_data_pages)
        self.stats_page.statsCleared.connect(self.home_page.refresh)
        self.font_size.currentTextChanged.connect(
            lambda value: self.ocr_page.set_shared_font_size(int(value))
        )
        self.history_page.parseRequested.connect(self.parse_history_record)
        self.keys_page.keysChanged.connect(self.ocr_page._refresh_key_states)
        self.nav_buttons[1].setChecked(True)
        self.open_page(1)
        self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        """Scale the shell and OCR workspace from the 1050 x 730 reference."""
        x_scale = max(0.90, min(1.60, self.width() / 1050.0))
        y_scale = max(0.90, min(1.45, self.height() / 730.0))
        ui_scale = min(x_scale, y_scale)
        key = (round(x_scale * 100), round(y_scale * 100))
        if key == self._responsive_key:
            return
        self._responsive_key = key
        self._responsive_ui_scale = ui_scale

        self.header.setFixedHeight(round(48 * y_scale))
        self.header_layout.setContentsMargins(
            round(18 * x_scale), 0, round(14 * x_scale), 0
        )
        self.header_layout.setSpacing(max(7, round(8 * ui_scale)))
        self.menu_label.setFixedWidth(round(18 * ui_scale))
        self.menu_label.setStyleSheet(
            f"font-size:{max(15, round(16 * ui_scale))}px;color:#4F545B;"
        )
        self.logo_widget.setFixedSize(
            round(18 * ui_scale), round(20 * ui_scale)
        )
        for bar, base_height in zip(self.logo_bars, (7, 12, 16)):
            bar.setFixedSize(
                max(3, round(4 * ui_scale)), max(6, round(base_height * ui_scale))
            )
        header_button_height = max(28, round(30 * y_scale))
        header_font_size = max(11, round(12 * ui_scale))
        header_padding = max(7, round(8 * x_scale))
        self.font_size_label.setStyleSheet(
            f"font-size:{header_font_size}px;color:#4F545B;background:transparent;"
        )
        self.font_size.setFixedSize(
            max(58, round(64 * x_scale)), header_button_height
        )
        self.font_size.setStyleSheet(
            f"QComboBox {{min-height:0;max-height:{max(26, header_button_height - 2)}px;"
            f"padding:0 {max(6, round(7 * x_scale))}px;"
            f"font-size:{max(10, round(11 * ui_scale))}px;background:#FFFFFF;"
            "border:1px solid #E2E5E9;border-radius:6px;}"
        )
        for button in (self.settings_button, self.help_button):
            button.setFixedHeight(header_button_height)
            button.setStyleSheet(
                f"border:0;background:transparent;padding:0 {header_padding}px;"
                f"font-size:{header_font_size}px;color:#4F545B;"
            )

        self.sidebar.setFixedWidth(round(150 * x_scale))
        self.sidebar_layout.setContentsMargins(0, 0, 0, 0)
        self.sidebar_menu.setFixedHeight(max(28, round(32 * y_scale)))
        self.sidebar_menu_layout.setContentsMargins(
            round(16 * x_scale), 0, 0, 0
        )
        menu_icon_size = max(13, round(14 * ui_scale))
        self.sidebar_menu_icon.setPixmap(
            self.sidebar_menu_qicon.pixmap(QSize(menu_icon_size, menu_icon_size))
        )
        nav_height = max(46, round(52 * y_scale))
        nav_font_size = max(12, round(13 * ui_scale))
        nav_padding = max(14, round(16 * x_scale))
        checked_padding = max(11, nav_padding - round(3 * x_scale))
        nav_icon_size = max(17, round(18 * ui_scale))
        compact_button_height = max(24, round(26 * y_scale))
        compact_input_height = max(25, round(27 * y_scale))
        for button in self.nav_buttons:
            button.setIconSize(QSize(nav_icon_size, nav_icon_size))
        self.setStyleSheet(
            f"QLabel#appTitle {{font-size:{max(14, round(15 * ui_scale))}px;"
            "font-weight:700;}"
            f"QLabel#sectionTitle {{font-size:{max(11, round(12 * ui_scale))}px;"
            "font-weight:700;}"
            f"QLabel#muted {{font-size:{max(9, round(10 * ui_scale))}px;color:{MUTED};}}"
            f"QPushButton#nav {{min-height:{nav_height}px;max-height:{nav_height}px;"
            f"padding-left:{nav_padding}px;font-size:{nav_font_size}px;}}"
            f"QPushButton#nav:checked {{background:#FFF7E3;color:#30343A;"
            f"border-left:{max(3, round(3 * x_scale))}px solid {YELLOW};"
            f"padding-left:{checked_padding}px;}}"
            f"QFrame#card {{background:#FFFFFF;border:1px solid #EEF0F2;"
            f"border-radius:{max(7, round(8 * ui_scale))}px;}}"
            f"QFrame#card[panelRole=\"parameters\"] {{background:#FFFFFF;"
            f"border:1px solid #E7E9EC;border-radius:{max(10, round(12 * ui_scale))}px;}}"
            f"QLineEdit,QSpinBox,QDoubleSpinBox {{min-height:{max(31, round(34 * y_scale))}px;"
            f"font-size:{max(11, round(12 * ui_scale))}px;}}"
            f"QRadioButton {{font-size:{max(11, round(12 * ui_scale))}px;}}"
            f"QPushButton[compactParam=\"true\"] {{min-height:{compact_button_height}px;"
            f"max-height:{compact_button_height}px;padding:0 {max(6, round(8 * x_scale))}px;}}"
            f"QLineEdit[compactParamInput=\"true\"],"
            f"QSpinBox[compactParamInput=\"true\"] {{min-height:{compact_input_height}px;"
            f"max-height:{compact_input_height}px;padding:0 {max(6, round(8 * x_scale))}px;}}"
        )
        self.status_layout.setContentsMargins(
            round(16 * x_scale), round(9 * y_scale),
            round(10 * x_scale), round(9 * y_scale),
        )
        status_font_size = max(10, round(12 * ui_scale))
        self.status_text.setStyleSheet(
            f"color:#6F747C;font-size:{status_font_size}px;"
        )
        self._refresh_status_text()
        toast_width = min(
            max(320, round(380 * ui_scale)), max(320, self.width() - 40)
        )
        self.ocr_page.top_notice_bar.setFixedWidth(toast_width)
        self.ocr_page.apply_layout_scale(x_scale, y_scale, ui_scale)
        ensure_button_text_minimums(self)
        self._position_notice_toast()

    def _position_notice_toast(self) -> None:
        if not hasattr(self, "ocr_page"):
            return
        toast = self.ocr_page.top_notice_bar
        toast.adjustSize()
        margin = max(16, round(20 * self._responsive_ui_scale))
        x = max(margin, self.width() - toast.width() - margin)
        y = max(self.header.height() + margin, self.height() - toast.height() - margin)
        toast.move(x, y)
        if toast.isVisible():
            toast.raise_()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "ocr_page"):
            self._apply_responsive_layout()

    def open_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.nav_buttons[index].setChecked(True)
        page = self.stack.currentWidget()
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _refresh_status_text(self) -> None:
        text = str(getattr(self, "_raw_status_text", "就绪") or "就绪")
        self.status_frame.setToolTip(text)
        self.status_text.setToolTip(text)
        available = self.status_text.width()
        if available <= 10:
            margins = self.status_layout.contentsMargins()
            available = max(
                40,
                self.sidebar.width()
                - margins.left()
                - margins.right()
                - self.status_dot.sizeHint().width()
                - self.status_layout.spacing()
                - 4,
            )
        elided = self.status_text.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideMiddle, available
        )
        self.status_text.setText(elided)

    def set_status(self, state: str, text: str) -> None:
        colors = {
            "running": ("#F59E0B", "#FFF7E8"),
            "done": ("#16A269", "#ECFDF5"),
            "error": ("#D14343", "#FFF1F1"),
        }
        foreground, background = colors.get(state, ("#3B82F6", "#FFFFFF"))
        self.status_frame.setStyleSheet(f"background:{background};border-top:1px solid #E8EAED;")
        self.status_dot.setStyleSheet(f"color:{foreground};")
        status_font_size = max(10, round(12 * self._responsive_ui_scale))
        self.status_text.setStyleSheet(
            f"color:{foreground};font-size:{status_font_size}px;"
        )
        self._raw_status_text = text
        self._refresh_status_text()

    def parse_history_record(
        self, text: str, source_name: str, source_results: list[dict[str, Any]]
    ) -> None:
        count = self.ocr_page.load_text_for_parsing(text, source_name, source_results)
        if not count:
            QMessageBox.warning(self, "解析失败", "历史记录中没有可解析的有效内容")
            return
        self.stack.setCurrentIndex(1)
        self.nav_buttons[1].setChecked(True)

    def refresh_data_pages(self) -> None:
        self.home_page.refresh()
        self.history_page.refresh()
        self.stats_page.refresh()
        self.gallery_page.refresh()

    def open_settings(self) -> None:
        SettingsDialog(self.repository, self).exec()
        self.ocr_page._sync_report_controls(regenerate_on_change=True)
        self.home_page.refresh()

    def show_help(self) -> None:
        QMessageBox.information(
            self, "帮助",
            "通过左侧导航切换功能页面，设置和帮助入口位于窗口右上角。\n\n"
            "分类表的“批量整理”会一次性应用已设置的替换、空格和清理规则：\n"
            "• 替换规则：将名称中的指定文字替换为目标文字。\n"
            "• 空格规则：为已配置的两个字词加入空格。\n"
            "• 清理规则：删除名称中匹配的内容；清理后为空的条目会移除。\n"
            "• A/B 组会按当前字体规则重新判断；C/D 组不会被自动改动。\n\n"
            "批量整理不会修改文字坐标，操作后可使用“撤销”恢复。\n\n"
            "导出 Excel 时会自动保存当前已校对的分类表；通过“分类表历史”恢复后可继续修改，再导出 Excel。",
        )

    def closeEvent(self, event) -> None:  # noqa: N802
        self.repository.set("qt_window_config", {
            "width": self.width(), "height": self.height(),
            "x": self.x(), "y": self.y(),
        })
        super().closeEvent(event)


def notify_startup_launcher_ready() -> None:
    """Tell the optional lightweight launcher that the Qt window is usable."""
    event_name = os.environ.pop("OCR_LAUNCH_READY_EVENT", "")
    if sys.platform != "win32" or not event_name:
        return
    kernel32 = ctypes.windll.kernel32
    open_event = kernel32.OpenEventW
    open_event.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p)
    open_event.restype = ctypes.c_void_p
    handle = open_event(0x0002, False, event_name)  # EVENT_MODIFY_STATE
    if handle:
        try:
            kernel32.SetEvent(ctypes.c_void_p(handle))
        finally:
            kernel32.CloseHandle(ctypes.c_void_p(handle))


def center_main_window(window: QMainWindow) -> None:
    """Place the initial main window in the center of the active screen."""
    screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
    if screen is None:
        return
    available = screen.availableGeometry()
    x = available.x() + max(0, (available.width() - window.width()) // 2)
    y = available.y() + max(0, (available.height() - window.height()) // 2)
    window.move(x, y)


def main() -> int:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("local.ocr.classifier")
    app = QApplication(sys.argv)
    app.setApplicationName("OCR")
    app.setWindowIcon(app_icon())
    app.setStyle(ComboBoxDropdownStyle("Fusion"))
    app.setStyleSheet(STYLE)
    # Applies to the main window and to dialogs created later in the session.
    app.button_text_minimum_size_filter = ButtonTextMinimumSizeFilter(app)
    app.installEventFilter(app.button_text_minimum_size_filter)
    app.combobox_popup_alignment_filter = ComboBoxPopupAlignmentFilter(app)
    app.installEventFilter(app.combobox_popup_alignment_filter)
    window = MainWindow()
    ensure_button_text_minimums(window)
    center_main_window(window)
    window.show()
    apply_windows_taskbar_icon(window)
    # The launcher hides its opening image on the first event-loop turn, when
    # the main window has been shown and is ready to accept user interaction.
    QTimer.singleShot(0, notify_startup_launcher_ready)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())