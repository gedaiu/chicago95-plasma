"""Explorer's parts of the classic Control Panel: the bands at the top, the web view's pane and the icon captions.

Windows 98, 2000 and XP Classic share the arrangement and differ in measurements, which each ExplorerLook takes from
tests/references/themes/{win98,win2k,winxp-classic}/control-panel.png at 96 DPI."""

from dataclasses import dataclass, field

import chicago95ui
from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QIcon, QImage, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QLineEdit,
    QScrollArea,
    QStyle,
    QStyleOptionToolButton,
    QToolButton,
    QWidget,
)

SHADOW, WHITE = QColor("#808080"), QColor("#FFFFFF")
MENU_TITLE_PADDING = 8
CRUMB_SEPARATOR = " > "
# Windows leaves the near-white parts of an icon out of its disabled copy.
DISABLED_MASK_LIMIT = 250


@dataclass(frozen=True)
class ToolbarSlot:
    """A toolbar button's columns; label and arrow are where its caption and drop-down arrow start."""

    left: int
    right: int
    icon: int
    label: int | None = None
    arrow: int | None = None


@dataclass(frozen=True)
class ExplorerLook:
    look: str
    artwork: str
    menu: tuple
    toolbar: tuple
    address: tuple
    height: int
    frame_height: int
    menu_left: int
    menu_baseline: int
    slots: dict
    separators: tuple
    icon_side: int
    icon_top: int
    label_baseline: int
    arrow_top: int
    address_label: tuple
    address_box: tuple
    address_icon: tuple
    address_text: tuple
    grips: bool = True
    mnemonics: bool = False
    go: tuple = ()
    go_label: tuple = ()
    go_icon: tuple = ()
    box_edge: QColor = field(default_factory=lambda: QColor("#404040"))
    soft_black_icons: frozenset = frozenset()


WIN98 = ExplorerLook(
    look="1998",
    artwork="win98",
    menu=(2, 22),
    toolbar=(26, 40),
    address=(68, 22),
    height=95,
    frame_height=92,
    menu_left=11,
    menu_baseline=15,
    slots={
        "Back": ToolbarSlot(11, 79, 28, 25, 69),
        "Forward": ToolbarSlot(79, 146, 95, 86, 136),
        "Up": ToolbarSlot(146, 200, 162, 165),
        "Cut": ToolbarSlot(206, 260, 222, 224),
        "Copy": ToolbarSlot(260, 314, 276, 274),
        "Paste": ToolbarSlot(314, 368, 330, 326),
        "Undo": ToolbarSlot(374, 428, 390, 387),
        "Delete": ToolbarSlot(434, 488, 450, 444),
        "Properties": ToolbarSlot(488, 542, 504, 490),
        "Views": ToolbarSlot(548, 616, 564, 560, 605),
    },
    separators=(201, 369, 429, 543),
    icon_side=20,
    icon_top=3,
    label_baseline=35,
    arrow_top=19,
    address_label=(11, 15),
    address_box=(53, 794),
    address_icon=(56, 3),
    address_text=(76, 16),
    mnemonics=True,
    box_edge=QColor("#000000"),
)
WIN2000 = ExplorerLook(
    look="2000",
    artwork="win2k",
    menu=(2, 22),
    toolbar=(26, 22),
    address=(50, 22),
    height=77,
    frame_height=74,
    menu_left=11,
    menu_baseline=15,
    slots={
        "Back": ToolbarSlot(11, 74, 16, 34, 65),
        "Forward": ToolbarSlot(74, 111, 78, None, 102),
        "Up": ToolbarSlot(111, 135, 115),
        "Search": ToolbarSlot(142, 200, 146, 164),
        "Folders": ToolbarSlot(206, 266, 210, 228),
        "History": ToolbarSlot(272, 332, 276, 294),
        "Copy To Folder": ToolbarSlot(342, 366, 346),
        "Move To Folder": ToolbarSlot(366, 390, 370),
        "Delete": ToolbarSlot(390, 414, 394),
        "Undo": ToolbarSlot(414, 438, 418),
        "Views": ToolbarSlot(444, 474, 448, None, 466),
    },
    separators=(137, 338, 440),
    icon_side=16,
    icon_top=3,
    label_baseline=15,
    arrow_top=10,
    address_label=(11, 15),
    address_box=(54, 749),
    address_icon=(57, 3),
    address_text=(77, 16),
    go=(752, 797),
    go_icon=(756, 3),
    go_label=(774, 15),
    soft_black_icons=frozenset(("Up", "Folders", "Copy To Folder", "Move To Folder", "Delete", "Undo", "Views")),
)
XP_CLASSIC = ExplorerLook(
    look="2001",
    artwork="winxp-classic",
    menu=(2, 22),
    toolbar=(26, 30),
    address=(58, 22),
    height=81,
    frame_height=82,
    menu_left=2,
    menu_baseline=15,
    slots={
        "Back": ToolbarSlot(2, 74, 5, 33, 64),
        "Forward": ToolbarSlot(74, 119, 77, None, 109),
        "Up": ToolbarSlot(119, 150, 122),
        "Search": ToolbarSlot(156, 226, 159, 187),
        "Folders": ToolbarSlot(228, 300, 231, 259),
        "Views": ToolbarSlot(309, 346, 312, None, 338),
    },
    separators=(152, 304),
    icon_side=24,
    icon_top=3,
    label_baseline=19,
    arrow_top=14,
    address_label=(6, 15),
    address_box=(49, 733),
    address_icon=(52, 3),
    address_text=(72, 16),
    grips=False,
    go=(735, 789),
    go_icon=(738, 1),
    go_label=(762, 15),
)
LOOKS = {look.look: look for look in (WIN98, WIN2000, XP_CLASSIC)}


def explorer_text_font(look):
    return chicago95ui.classic_ui_font(look)


def paint_text(painter, text, font, x, baseline, *, mnemonics=False):
    """A caption from a whole-pixel origin; the 9x strike keeps its glyphs at their GDI advances."""
    if font.family().startswith("Chicago95 Windows 9") and chicago95ui.win9x_ui_font("1998", 1) is not None:
        chicago95ui.paint_win9x_bitmap_text(painter, text, font, x, baseline, mnemonics=mnemonics)
        return
    painter.setFont(font)
    painter.drawText(x, baseline, chicago95ui.without_mnemonic(text) if mnemonics else text)


def text_width(text, font):
    return QFontMetrics(font).horizontalAdvance(chicago95ui.without_mnemonic(text))


def paint_embossed(painter, enabled, ink, paint):
    """A disabled caption or arrow: the shadow colour over a white copy a pixel down and to the right."""
    if not enabled:
        painter.save()
        painter.translate(1, 1)
        painter.setPen(WHITE)
        paint()
        painter.restore()
    painter.setPen(ink if enabled else SHADOW)
    paint()


def disabled_silhouette(pixmap):
    """The parts of an icon that Windows 98 and 2000 emboss when its button is disabled."""
    image = pixmap.toImage().convertToFormat(QImage.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            colour = image.pixelColor(x, y)
            solid = colour.alpha() and sum(colour.getRgb()[:3]) / 3 < DISABLED_MASK_LIMIT
            image.setPixelColor(x, y, SHADOW if solid else QColor(Qt.transparent))
    return QPixmap.fromImage(image)


def soft_black(pixmap):
    """Windows 2000 shows the black of its Standard Buttons bitmap as #040404."""
    image = pixmap.toImage().convertToFormat(QImage.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixel(x, y) == 0xFF000000:
                image.setPixelColor(x, y, QColor("#040404"))
    return QPixmap.fromImage(image)


def rounded_share(colour, alpha):
    return (2 * colour * alpha + 255) // 510


def image_list_blend(value, alpha, backdrop):
    """A pixel of a 32-bit icon as XP's image lists put it on the screen: the backdrop comes out one level high."""
    if not alpha:
        return backdrop
    return min((value * alpha + 128 >> 8) + rounded_share(backdrop, 255 - alpha) + 1, 255)


def page_blend(value, alpha, backdrop):
    """The same on XP's web view page, which draws its pictures itself."""
    return value * alpha // 255 + rounded_share(backdrop, 255 - alpha)


def xp_dialog_icon(path, backdrop):
    """A 32-pixel icon as XP's dialogs draw it: their static control is 33 rows tall and repeats the seventeenth."""
    image = QImage(str(path)).convertToFormat(QImage.Format_ARGB32)
    stretched = QImage(image.width(), image.height() + 1, QImage.Format_ARGB32)
    for y in range(stretched.height()):
        for x in range(stretched.width()):
            stretched.setPixelColor(x, y, image.pixelColor(x, y if y <= image.height() // 2 else y - 1))
    return QPixmap.fromImage(blended(stretched, backdrop, page_blend))


DISABLED_STRENGTH = 150


def disabled_blend(value, alpha, backdrop):
    """A level of disabled_levels on the screen."""
    return rounded_share(value, DISABLED_STRENGTH) + rounded_share(backdrop, 255 - alpha)


def blended(image, backdrop, blend):
    """An icon mixed with a colour, or with an image of the same size, in the guest's rounding; clear pixels stay."""
    source = image.convertToFormat(QImage.Format_ARGB32)
    result = QImage(source.size(), QImage.Format_ARGB32)
    result.fill(Qt.transparent)
    for y in range(source.height()):
        for x in range(source.width()):
            colour = source.pixelColor(x, y)
            if not colour.alpha():
                continue
            behind = backdrop.pixelColor(x, y) if isinstance(backdrop, QImage) else backdrop
            channels = zip(colour.getRgb()[:3], behind.getRgb()[:3], strict=True)
            result.setPixelColor(x, y, QColor(*(blend(value, colour.alpha(), under) for value, under in channels)))
    return result


def has_soft_edges(image):
    return any(0 < image.pixelColor(x, y).alpha() < 255 for y in range(image.height()) for x in range(image.width()))


def image_list_picture(image, backdrop):
    """An icon as XP's image lists draw it: one without soft edges is copied, not blended."""
    return blended(image, backdrop, image_list_blend) if has_soft_edges(image) else image


def shown_icon(path, look, backdrop):
    """An icon file as the look's toolbars draw it. A QPixmap would round the colours of a soft pixel."""
    image = QImage(str(path))
    return QPixmap.fromImage(image_list_picture(image, backdrop) if look == "2001" else image)


def even_mix(own, veil):
    return (own + veil) * 128 // 255


def five_bit_mix(own, veil):
    """The same on the five bits a channel of Windows 2000's image lists."""
    half = (own >> 4) + (veil >> 4)
    return half << 3 | half >> 2


def veiled(image, colour, mix):
    """A selected icon: half its colour and half the highlight."""
    copy = image.convertToFormat(QImage.Format_ARGB32)
    for y in range(copy.height()):
        for x in range(copy.width()):
            pixel = copy.pixelColor(x, y)
            if pixel.alpha():
                channels = zip(pixel.getRgb()[:3], colour.getRgb()[:3], strict=True)
                copy.setPixelColor(x, y, QColor(*(mix(*pair) for pair in channels), pixel.alpha()))
    return copy


def tinted(pixmap, colour):
    copy = QPixmap(pixmap)
    painter = QPainter(copy)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.fillRect(copy.rect(), colour)
    painter.end()
    return copy


def xp_disabled(icon):
    """Common Controls 6 draws a disabled icon in grey at 150/255 strength, weighing red as blue and blue as red."""
    image = icon.convertToFormat(QImage.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            red, green, blue, alpha = image.pixelColor(x, y).getRgb()
            grey = int(0.0722 * red + 0.7152 * green + 0.2126 * blue + 0.5)
            image.setPixelColor(x, y, QColor(grey, grey, grey, rounded_share(alpha, DISABLED_STRENGTH)))
    return image


def disabled_levels(icon):
    """The same in the guest's own rounding, for disabled_blend: the grey of the levels its image lists put on black."""
    image = icon.convertToFormat(QImage.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            *colour, alpha = image.pixelColor(x, y).getRgb()
            red, green, blue = (image_list_blend(value, alpha, 0) for value in colour)
            grey = 19 * red + 183 * green + 54 * blue >> 8
            image.setPixelColor(x, y, QColor(grey, grey, grey, rounded_share(alpha, DISABLED_STRENGTH)))
    return image


def xp_toolbar_pictures(artwork, name):
    """One of Explorer's XP toolbar pictures with its hot copy and its grey one."""
    folder, stem = "native/winxp-classic/toolbar", name.lower()
    resting, hot = (QImage(str(artwork(f"{folder}/{stem}{suffix}.png"))) for suffix in ("", "-hot"))
    return {QIcon.Normal: resting, QIcon.Active: hot, QIcon.Disabled: xp_disabled(resting)}


def xp_toolbar_icon(pictures):
    icon = QIcon()
    for mode, picture in pictures.items():
        icon.addPixmap(QPixmap.fromImage(picture), mode)
    return icon


class ExplorerMenuStyle(chicago95ui.ClassicStyle):
    """The menu band's titles, each in a cell eight pixels wider than its text on both sides."""

    FLUSH_METRICS = (
        QStyle.PM_MenuBarPanelWidth,
        QStyle.PM_MenuBarItemSpacing,
        QStyle.PM_MenuBarVMargin,
        QStyle.PM_MenuBarHMargin,
    )

    def __init__(self, spec):
        super().__init__("Windows")
        self.spec = spec

    def pixelMetric(self, metric, option=None, widget=None):
        return 0 if metric in self.FLUSH_METRICS else super().pixelMetric(metric, option, widget)

    def sizeFromContents(self, contents, option, size, widget=None):
        grown = super().sizeFromContents(contents, option, size, widget)
        if contents != QStyle.CT_MenuBarItem:
            return grown
        width = text_width(option.text, explorer_text_font(self.spec.look)) + 2 * MENU_TITLE_PADDING
        return QSize(width, self.spec.menu[1])

    def drawControl(self, element, option, painter, widget=None):
        if element == QStyle.CE_MenuBarEmptyArea:
            return
        if element != QStyle.CE_MenuBarItem:
            super().drawControl(element, option, painter, widget)
            return
        chosen = option.state & QStyle.State_Selected
        painter.save()
        if chosen:
            painter.fillRect(option.rect, option.palette.highlight())
        painter.setPen(option.palette.color(QPalette.HighlightedText if chosen else QPalette.ButtonText))
        paint_text(
            painter,
            option.text if self.spec.mnemonics else chicago95ui.without_mnemonic(option.text),
            explorer_text_font(self.spec.look),
            option.rect.left() + MENU_TITLE_PADDING,
            option.rect.top() + self.spec.menu_baseline,
            mnemonics=self.spec.mnemonics,
        )
        painter.restore()


class ExplorerToolButton(QToolButton):
    def __init__(self, spec, slot, icon, hot_icon, disabled):
        super().__init__()
        self.spec, self.slot, self.picture, self.hot_picture = spec, slot, icon, hot_icon
        self.setAutoRaise(True)
        self.setAttribute(Qt.WA_Hover)
        self.disabled_picture = disabled

    def main_width(self):
        return self.width()

    def paintEvent(self, _event):
        painter = QPainter(self)
        spec, slot, enabled = self.spec, self.slot, self.isEnabled()
        hot = enabled and (self.underMouse() or self.isDown())
        if hot:
            option = QStyleOptionToolButton()
            self.initStyleOption(option)
            self.style().drawPrimitive(QStyle.PE_PanelButtonTool, option, painter, self)
        # The slot's columns count from the band's left edge.
        painter.translate(-slot.left + int(self.isDown()), int(self.isDown()))
        if enabled:
            painter.drawPixmap(slot.icon, spec.icon_top, self.hot_picture if hot else self.picture)
        else:
            if spec.look != "2001":
                painter.drawPixmap(slot.icon + 1, spec.icon_top + 1, tinted(self.disabled_picture, WHITE))
            painter.drawPixmap(slot.icon, spec.icon_top, self.disabled_picture)
        ink = self.palette().buttonText().color()
        if slot.label is not None:
            font = explorer_text_font(spec.look)
            paint_embossed(
                painter, enabled, ink, lambda: paint_text(painter, self.text(), font, slot.label, spec.label_baseline)
            )
        if slot.arrow is not None:
            paint_embossed(painter, enabled, ink, lambda: self.paint_arrow(painter, slot.arrow, spec.arrow_top))

    @staticmethod
    def paint_arrow(painter, left, top):
        for row in range(3):
            painter.drawLine(left + row, top + row, left + 4 - row, top + row)


class ExplorerToolbar(QWidget):
    def __init__(self, spec, artwork):
        super().__init__()
        self.spec, self.artwork = spec, artwork
        self.setFixedHeight(spec.toolbar[1])

    def add_button(self, name, action, popup=None):
        stem = name.removesuffix(" Folder").lower().replace(" ", "-")
        folder = f"native/{self.spec.artwork}/toolbar"
        face = self.palette().window().color()
        paths = [self.artwork(f"{folder}/{stem}{suffix}.png") for suffix in ("", "-hot")]
        icons = [shown_icon(path, self.spec.look, face) for path in paths]
        if name in self.spec.soft_black_icons:
            icons = [soft_black(icon) for icon in icons]
        if self.spec.look == "2001":
            icons.append(QPixmap.fromImage(blended(disabled_levels(QImage(str(paths[0]))), face, disabled_blend)))
        else:
            icons.append(disabled_silhouette(icons[0]))
        slot = self.spec.slots[name]
        button = ExplorerToolButton(self.spec, slot, *icons)
        button.setDefaultAction(action)
        if popup is not None:
            button.setPopupMode(popup)
        button.setParent(self)
        button.setGeometry(slot.left, 0, slot.right - slot.left, self.spec.toolbar[1])
        return button

    def paintEvent(self, _event):
        painter = QPainter(self)
        height = self.spec.toolbar[1] - 4
        for column in self.spec.separators:
            painter.fillRect(column, 2, 1, height, SHADOW)
            painter.fillRect(column + 1, 2, 1, height, WHITE)


class ExplorerGoButton(QToolButton):
    def __init__(self, spec, icon):
        super().__init__()
        self.spec, self.picture = spec, icon
        self.setText("Go")
        self.setAutoRaise(True)
        self.setAttribute(Qt.WA_Hover)

    def paintEvent(self, _event):
        painter = QPainter(self)
        spec = self.spec
        if self.underMouse() or self.isDown():
            option = QStyleOptionToolButton()
            self.initStyleOption(option)
            self.style().drawPrimitive(QStyle.PE_PanelButtonTool, option, painter, self)
        painter.translate(-spec.go[0], 0)
        painter.drawPixmap(*spec.go_icon, self.picture)
        painter.setPen(self.palette().buttonText().color())
        paint_text(painter, self.text(), explorer_text_font(spec.look), *spec.go_label)


class ExplorerPageFrame(QFrame):
    """The page's sunken frame, which XP Classic's page does without."""

    def __init__(self, spec):
        super().__init__()
        self.spec = spec
        if spec.look != "2001":
            self.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
            self.setLineWidth(2)

    def paintEvent(self, _event):
        if self.spec.look == "2001":
            return
        rings = [(SHADOW, WHITE), (self.spec.box_edge, address_light(self.spec, self.palette().window().color()))]
        chicago95ui.paint_bevel_rings(QPainter(self), self.rect(), rings)


class ExplorerDropButton(QToolButton):
    """The Address field's button: a face-coloured line outside the highlight, as Windows' combo boxes have it."""

    def __init__(self, spec):
        super().__init__()
        self.spec = spec
        self.setFixedSize(16, 18)
        self.setPopupMode(QToolButton.InstantPopup)

    def paintEvent(self, _event):
        painter = QPainter(self)
        face = self.palette().window().color()
        painter.fillRect(self.rect(), face)
        if self.isDown():
            chicago95ui.paint_bevel_rings(painter, self.rect(), [(SHADOW, SHADOW)])
        else:
            rings = [(address_light(self.spec, face), self.spec.box_edge), (WHITE, SHADOW)]
            chicago95ui.paint_bevel_rings(painter, self.rect(), rings)
        painter.translate(int(self.isDown()), int(self.isDown()))
        painter.setPen(self.palette().buttonText().color())
        for row in range(4):
            painter.drawLine(4 + row, 7 + row, 10 - row, 7 + row)


def address_light(spec, face):
    return chicago95ui.bevel_shades(face)[0] if spec.look == "1998" else face


class ExplorerAddressBand(QWidget):
    """The Address label, the field with the place's icon and its path (each part goes there when clicked), the
    button that lists the pages, and Go where the look has it."""

    navigate = Signal(tuple)
    go = Signal()

    def __init__(self, spec, icon, go_icon, pages_menu):
        super().__init__()
        self.spec, self.page = spec, ()
        self.icon = icon
        self.setAccessibleName("Address")
        self.dropdown = ExplorerDropButton(spec)
        self.dropdown.setParent(self)
        self.dropdown.setAccessibleName("Go to a Control Panel page")
        self.dropdown.setMenu(pages_menu)
        self.go_button = (
            ExplorerGoButton(spec, shown_icon(go_icon, spec.look, self.palette().window().color())) if spec.go else None
        )
        if self.go_button:
            self.go_button.setParent(self)
            self.go_button.clicked.connect(self.go)

    def show_page(self, page):
        self.page = tuple(page)
        self.update()

    def crumbs(self):
        return list(self.page)

    def box(self):
        """The field keeps its distance from the band's right edge, whose measurements are for the captured width."""
        left, right = self.spec.address_box
        return QRect(QPoint(left, 0), QPoint(self.width() - (CAPTURED_WIDTH[self.spec.look] - right) - 1, 21))

    def resizeEvent(self, _event):
        box = self.box()
        self.dropdown.move(box.right() - 1 - self.dropdown.width(), 2)
        if self.go_button:
            left, right = self.spec.go
            self.go_button.setGeometry(box.right() + 1 + left - self.spec.address_box[1], 0, right - left, 22)

    def crumb_cells(self):
        font = explorer_text_font(self.spec.look)
        cells, left = [], self.spec.address_text[0]
        for depth, part in enumerate(self.page, start=1):
            right = left + text_width(part, font)
            cells.append((left, right, self.page[:depth]))
            left = right + text_width(CRUMB_SEPARATOR, font)
        return cells

    def mousePressEvent(self, event):
        column = event.position().x()
        page = next((page for left, right, page in self.crumb_cells() if left <= column <= right), None)
        if page:
            self.navigate.emit(page)

    def paintEvent(self, _event):
        painter = QPainter(self)
        spec, box = self.spec, self.box()
        face = self.palette().window().color()
        painter.fillRect(box, self.palette().base())
        chicago95ui.paint_bevel_rings(painter, box, [(SHADOW, WHITE), (spec.box_edge, address_light(spec, face))])
        painter.drawPixmap(*spec.address_icon, self.icon)
        font = explorer_text_font(spec.look)
        painter.setPen(self.palette().windowText().color())
        label = "A&ddress" if spec.mnemonics else "Address"
        paint_text(painter, label, font, *spec.address_label, mnemonics=spec.mnemonics)
        painter.setPen(self.palette().text().color())
        paint_text(painter, CRUMB_SEPARATOR.join(self.page), font, *spec.address_text)


CAPTURED_WIDTH = {"1998": 800, "2000": 800, "2001": 792}


class ExplorerHeader(QWidget):
    LOGO_BOX_WIDTH = {"1998": 38, "2000": 38, "2001": 39}

    def __init__(self, spec, menu_bar, toolbar, address_band, paint_logo):
        super().__init__()
        self.spec, self.paint_logo = spec, paint_logo
        self.menu_bar, self.toolbar, self.address_band = menu_bar, toolbar, address_band
        for band in (menu_bar, toolbar, address_band):
            band.setParent(self)
        self.setFixedHeight(spec.height)

    def logo_box(self):
        width = self.LOGO_BOX_WIDTH[self.spec.look]
        return QRect(self.width() - 2 - width, self.spec.menu[0], width, self.spec.menu[1])

    def resizeEvent(self, _event):
        spec = self.spec
        self.menu_bar.setGeometry(spec.menu_left, spec.menu[0], self.logo_box().left() - 1 - spec.menu_left, 22)
        self.toolbar.setGeometry(0, spec.toolbar[0], self.width() - 2, spec.toolbar[1])
        self.address_band.setGeometry(0, spec.address[0], self.width(), spec.address[1])

    def paintEvent(self, _event):
        painter = QPainter(self)
        spec, right = self.spec, self.width() - 1
        painter.fillRect(self.rect(), self.palette().window())
        bottom = spec.frame_height - 1
        for top in (0, spec.toolbar[0] - 2, spec.address[0] - 2, bottom - 1):
            painter.fillRect(0, top, right, 1, SHADOW)
            painter.fillRect(1 if top != bottom - 1 else 0, top + 1, right, 1, WHITE)
        painter.fillRect(0, 0, 1, bottom, SHADOW)
        painter.fillRect(1, 1, 1, bottom - 2, WHITE)
        painter.fillRect(right - 1, 0, 1, bottom, SHADOW)
        painter.fillRect(right, 0, 1, bottom + 1, WHITE)
        logo = self.logo_box()
        painter.fillRect(logo.left() - 1, logo.top(), 1, logo.height() + spec.grips, WHITE)
        shadow_left = logo.left() - (2 if spec.grips else 1)
        painter.fillRect(shadow_left, logo.top(), 1, logo.height(), SHADOW)
        self.paint_logo(painter, logo)
        if not spec.grips:
            painter.fillRect(logo.left(), logo.bottom() + 1, 1, 1, WHITE)
        for top, height in (spec.menu, spec.toolbar, spec.address) if spec.grips else ():
            grip = QRect(4, top + 2, 3, height - 4)
            painter.fillRect(grip, self.palette().window())
            chicago95ui.paint_bevel_rings(painter, grip, [(WHITE, SHADOW)])


REPOSITORY = "https://github.com/gedaiu/chicago95-plasma"
PANE_INTRODUCTION = (
    "Use the settings in Control Panel to personalize your computer.\n\nSelect an item to view its description."
)
TEXT_ASCENT, TEXT_PITCH = 11, 13
SEARCH_FIELD_HEIGHT = 20


def wrapped(text, font, width):
    """The lines of a text, broken between words as DrawText breaks them."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if line and text_width(candidate, font) > width:
                lines.append(line)
                candidate = word
            line = candidate
        lines.append(line)
    return lines


@dataclass(frozen=True)
class WebPaneLook:
    """The web view's pane: positions count from the top left of the page, inside its frame."""

    width: int
    icon: tuple
    heading: tuple
    heading_size: int
    rule: tuple
    text: tuple
    text_width: int
    link_gap: int
    link_pitch: int
    links: tuple


WEB_PANES = {
    "1998": WebPaneLook(
        width=239,
        icon=(15, 15),
        heading=(15, 73),
        heading_size=21,
        rule=(0, 82, 223, 1),
        text=(15, 116),
        text_width=195,
        link_gap=41,
        link_pitch=18,
        links=(("Microsoft Home", REPOSITORY), ("Technical Support", f"{REPOSITORY}/issues")),
    ),
    "2000": WebPaneLook(
        width=199,
        icon=(12, 11),
        heading=(12, 66),
        heading_size=17,
        rule=(0, 72, 184, 2),
        text=(12, 100),
        text_width=172,
        link_gap=25,
        link_pitch=17,
        links=(("Windows Update", f"{REPOSITORY}/releases"), ("Windows 2000 Support", f"{REPOSITORY}/issues")),
    ),
}
# The rule under Windows 98's heading, WVLINE.GIF: where each of its colours ends.
WIN98_RULE = ((53, "#FF2E00"), (115, "#FFCC00"), (171, "#66CC33"), (223, "#0099FF"))
WIN2000_RULE = "#6699CC"


def web_pane_font(look, pixel_size=11, bold=False):
    if look != "1998":
        return chicago95ui.classic_ui_font(look, pixel_size, bold)
    font = QFont("Verdana")
    font.setPixelSize(pixel_size)
    font.setBold(bold)
    chicago95ui.font_rendering(font, QFont.NoAntialias)
    font.setHintingPreference(QFont.PreferFullHinting)
    font.setKerning(False)
    return font


class PaneLink(QAbstractButton):
    """A line of the pane that opens something: underlined blue on 98 and 2000, an icon and a caption on XP."""

    ICON_COLUMN = 23

    def __init__(self, text, font, colour, icon=None):
        super().__init__()
        self.setText(text)
        self.link_font, self.colour, self.icon_image = font, colour, icon
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAttribute(Qt.WA_Hover)

    def text_left(self):
        return self.ICON_COLUMN if self.icon_image else 0

    def text_baseline(self):
        return 13 if self.icon_image else TEXT_ASCENT

    def sizeHint(self):
        height = 20 if self.icon_image else TEXT_ASCENT + 3
        return QSize(self.text_left() + text_width(self.text(), self.link_font) + 1, height)

    def paintEvent(self, _event):
        painter = QPainter(self)
        if self.icon_image:
            painter.drawImage(0, 2, self.icon_image)
        painter.setPen(self.colour)
        left, baseline = self.text_left(), self.text_baseline()
        paint_text(painter, self.text(), self.link_font, left, baseline)
        if not self.icon_image or self.underMouse():
            painter.fillRect(left, baseline + 1, text_width(self.text(), self.link_font), 1, self.colour)
        if self.hasFocus() and self.icon_image:
            chicago95ui.paint_focus_dots(painter, self.rect().adjusted(left - 1, 0, 0, 0), self.colour)


def address_link(caption, address, font, colour, open_address, icon=None):
    link = PaneLink(caption, font, colour, icon)
    link.setToolTip(address)
    link.clicked.connect(lambda: open_address(address))
    return link


def pane_search_field(parent):
    field_ = QLineEdit(parent)
    field_.setAccessibleName("Search Control Panel")
    field_.setPlaceholderText("Search Control Panel")
    field_.hide()
    return field_


class PaneText:
    """A text that the pane paints; the pane follows its changes."""

    def __init__(self, pane):
        self.pane, self.words = pane, ""

    def text(self):
        return self.words

    def setText(self, words):  # noqa: N802
        self.words = words
        self.pane.place_links()


class ExplorerWebPane(QWidget):
    """The web view of 98 and 2000: the heading, what the selected applet does and two links."""

    LINK_COLOUR = QColor("#0000FF")

    def __init__(self, look, artwork, icon, open_address):
        super().__init__()
        self.look, self.spec, self.icon = look, WEB_PANES[look], icon
        self.background = QPixmap(str(artwork))
        self.setFixedWidth(self.spec.width)
        self.text_font = web_pane_font(look)
        self.links = [
            address_link(caption, address, self.text_font, self.LINK_COLOUR, open_address)
            for caption, address in self.spec.links
        ]
        for link in self.links:
            link.setParent(self)
        self.search = pane_search_field(self)
        self.search.installEventFilter(self)
        self.applet_title, self.description = PaneText(self), PaneText(self)
        self.show_applet(None)

    def show_applet(self, applet):
        self.applet_title.setText(applet.name if applet else "")
        self.description.setText(applet.description if applet else PANE_INTRODUCTION)
        self.setAccessibleDescription(self.description.text())

    def eventFilter(self, watched, event):
        if watched is self.search and event.type() in (QEvent.Show, QEvent.Hide):
            self.place_links()
        return super().eventFilter(watched, event)

    def text_top(self):
        baseline = self.spec.text[1]
        return baseline if self.search.isHidden() else baseline + SEARCH_FIELD_HEIGHT + 6

    def description_lines(self):
        return wrapped(self.description.text(), self.text_font, self.spec.text_width)

    def place_links(self):
        spec, left = self.spec, self.spec.text[0]
        self.search.setGeometry(left, spec.text[1] - TEXT_ASCENT, spec.text_width, SEARCH_FIELD_HEIGHT)
        rows = len(self.description_lines()) + bool(self.applet_title.text())
        baseline = self.text_top() + TEXT_PITCH * (rows - 1) + spec.link_gap
        for link in self.links:
            link.setGeometry(QRect(QPoint(left, baseline - TEXT_ASCENT), link.sizeHint()))
            baseline += spec.link_pitch
        self.update()

    def paint_rule(self, painter):
        left, top, width, height = self.spec.rule
        if self.look == "2000":
            painter.fillRect(left, top, width, height, QColor(WIN2000_RULE))
            return
        for right, colour in WIN98_RULE:
            painter.fillRect(left, top, right - left, height, QColor(colour))
            left = right

    def paint_heading(self, painter):
        font = web_pane_font(self.look, self.spec.heading_size, bold=True)
        left, baseline = self.spec.heading
        paint_text(painter, "Control Panel", font, left, baseline)
        if self.look == "2000" and font.family() == chicago95ui.NT_CLASSIC_FONT_FAMILIES["2000"]:
            # FreeType closes the one pixel GDI leaves open in the foot of this size's bold "a".
            letter = left + QFontMetrics(font).horizontalAdvance("Control P")
            painter.fillRect(letter + 5, baseline - 1, 1, 1, self.palette().base())

    def paintEvent(self, _event):
        painter = QPainter(self)
        spec = self.spec
        painter.fillRect(self.rect(), self.palette().base())
        painter.drawPixmap(0, 0, self.background)
        painter.drawPixmap(*spec.icon, self.icon)
        self.paint_rule(painter)
        painter.setPen(self.palette().text().color())
        self.paint_heading(painter)
        left, baseline = spec.text[0], self.text_top()
        if self.applet_title.text():
            paint_text(painter, self.applet_title.text(), web_pane_font(self.look, bold=True), left, baseline)
            baseline += TEXT_PITCH
        for line in self.description_lines():
            paint_text(painter, line, self.text_font, left, baseline)
            baseline += TEXT_PITCH


class XpTaskGroup(QWidget):
    """A folding box of XP Classic's task pane. The primary one's picture stands seven rows above its header."""

    HEADER_HEIGHT = 23
    PRIMARY_HEADER_HEIGHT = 25
    PICTURE_OVERHANG = 7
    FIRST_LINK = 31

    def __init__(self, title, links, picture=None):
        super().__init__()
        self.title, self.links, self.picture, self.opened = title, links, picture, True
        self.header_top = self.PICTURE_OVERHANG if picture else 0
        self.header_height = self.PRIMARY_HEADER_HEIGHT if picture else self.HEADER_HEIGHT
        self.setAccessibleName(title)
        self.setFocusPolicy(Qt.TabFocus)
        first = self.header_top + (33 if picture else self.FIRST_LINK)
        for row, link in enumerate(links):
            link.setParent(self)
            link.setGeometry(QRect(QPoint(13, first + 20 * row), link.sizeHint()))
        self.show_links()

    def colours(self):
        """The header, its text."""
        palette = self.palette()
        if self.picture:
            return palette.highlight().color(), palette.highlightedText().color()
        return palette.window().color(), palette.windowText().color()

    def show_links(self):
        for link in self.links:
            link.setVisible(self.opened)
        body = (37 if self.picture else 37 + 20 * len(self.links) - 20) if self.opened else 0
        self.setFixedHeight(self.header_top + self.header_height + body)

    def fold(self):
        self.opened = not self.opened
        self.show_links()
        self.update()

    def mousePressEvent(self, event):
        if event.position().y() < self.header_top + self.header_height:
            self.fold()

    def keyPressEvent(self, event):
        if event.key() not in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            super().keyPressEvent(event)
            return
        self.fold()

    def paint_chevrons(self, painter, left, top):
        for row in range(8):
            spread = row % 4 if self.opened else 3 - row % 4
            for column in {left - spread, left + spread}:
                inner = 1 if column < left else -1
                painter.fillRect(column, top + row, 1, 1, painter.pen().color())
                if spread:
                    painter.fillRect(column + inner, top + row, 1, 1, painter.pen().color())

    def paintEvent(self, _event):
        painter = QPainter(self)
        header, ink = self.colours()
        top, width = self.header_top, self.width()
        painter.fillRect(self.rect(), self.palette().base())
        painter.fillRect(0, top, width, self.height() - top, header)
        if self.opened:
            body = QRect(1, top + self.header_height, width - 2, self.height() - top - self.header_height - 1)
            painter.fillRect(body, self.palette().base())
        painter.setPen(ink)
        self.paint_chevrons(painter, 171, top + 7)
        font = chicago95ui.classic_ui_font("2001", bold=True)
        paint_text(painter, self.title, font, 34 if self.picture else 13, top + 17)
        if self.picture:
            painter.drawImage(0, 0, self.over_header(header))
        if self.hasFocus():
            chicago95ui.paint_focus_dots(painter, QRect(3, top + 3, width - 6, self.header_height - 6), ink)

    def over_header(self, header):
        backdrop = QImage(self.picture.size(), QImage.Format_RGB32)
        backdrop.fill(header)
        painter = QPainter(backdrop)
        painter.fillRect(0, 0, backdrop.width(), self.header_top, self.palette().base())
        painter.end()
        return blended(self.picture, backdrop, page_blend)


class XpClassicTaskPane(QWidget):
    view_requested = Signal()
    PAGE_WIDTH, GROUP_LEFT, GROUP_WIDTH = 211, 12, 186
    FIRST_GROUP_TOP, GROUP_GAP = 13, 15
    GROUP = XpTaskGroup

    def __init__(self, artwork, open_address):
        super().__init__()
        self.setFixedWidth(self.PAGE_WIDTH)
        font = chicago95ui.classic_ui_font("2001")
        ink, view_paper, links_paper = self.link_colours()

        def picture(name, paper):
            return blended(QImage(str(artwork(f"native/winxp-classic/{name}-16px.png"))), paper, page_blend)

        self.view_link = PaneLink("Switch to Category View", font, ink, picture("control-panel", view_paper))
        self.view_link.clicked.connect(self.view_requested)
        self.links = [
            address_link(caption, address, font, ink, open_address, picture(icon, links_paper))
            for caption, address, icon in (
                ("Windows Update", f"{REPOSITORY}/releases", "task-update"),
                ("Help and Support", f"{REPOSITORY}/issues", "task-help"),
            )
        ]
        header_picture = QImage(str(artwork("native/winxp-classic/pane-control-panel.png")))
        self.groups = [
            self.GROUP("Control Panel", [self.view_link], header_picture),
            self.GROUP("See Also", self.links),
        ]
        for group in self.groups:
            group.setParent(self)
            group.installEventFilter(self)
        self.search = pane_search_field(self)
        self.place_groups()

    def link_colours(self):
        """The links' colour, then the paper under the view link and under the others."""
        paper = self.palette().base().color()
        return self.palette().text().color(), paper, paper

    def eventFilter(self, watched, event):
        if watched in self.groups and event.type() == QEvent.Resize:
            self.place_groups()
        return super().eventFilter(watched, event)

    def place_groups(self):
        top = self.FIRST_GROUP_TOP
        for group in self.groups:
            group.setFixedWidth(self.GROUP_WIDTH)
            group.move(self.GROUP_LEFT, top)
            top += group.height() + self.GROUP_GAP
        self.search.setGeometry(self.GROUP_LEFT, top, self.GROUP_WIDTH, SEARCH_FIELD_HEIGHT)

    def paintEvent(self, _event):
        QPainter(self).fillRect(self.rect(), self.palette().base())


class XpCategory(QAbstractButton):
    """A category of XP Classic's Control Panel: its picture, then its name in bold beside the middle of it."""

    PICTURE_SIDE, TITLE_LEFT, TITLE_WIDTH, SINGLE_BASELINE = 48, 54, 205, 28
    HOVER_COLOUR = QColor("#000080")

    def __init__(self, title, picture):
        super().__init__()
        self.setText(title)
        self.picture = picture
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAttribute(Qt.WA_Hover)
        self.title_font = chicago95ui.classic_ui_font("2001", bold=True)

    def sizeHint(self):
        return QSize(self.TITLE_LEFT + self.TITLE_WIDTH, self.PICTURE_SIDE)

    def ink(self):
        return self.HOVER_COLOUR if self.underMouse() else self.palette().text().color()

    def paint_picture(self, painter):
        painter.drawImage(0, 0, self.picture)

    def paintEvent(self, _event):
        painter = QPainter(self)
        self.paint_picture(painter)
        ink = self.ink()
        painter.setPen(ink)
        lines = wrapped(self.text(), self.title_font, self.TITLE_WIDTH)
        baseline = self.SINGLE_BASELINE - TEXT_PITCH * (len(lines) - 1) // 2
        top = baseline - TEXT_ASCENT
        widths = [text_width(line, self.title_font) for line in lines]
        for line, width in zip(lines, widths, strict=True):
            paint_text(painter, line, self.title_font, self.TITLE_LEFT, baseline)
            if self.underMouse():
                painter.fillRect(self.TITLE_LEFT, baseline + 1, width, 1, ink)
            baseline += TEXT_PITCH
        if self.hasFocus():
            frame = QRect(self.TITLE_LEFT - 2, top - 1, max(widths) + 4, TEXT_PITCH * len(lines) + 2)
            chicago95ui.paint_focus_dots(painter, frame, ink)


class XpCategoryPage(QScrollArea):
    """XP Classic's category view: the heading over two columns of categories."""

    category_chosen = Signal(tuple)
    HEADING, FIRST, ROW_PITCH, ROWS = (24, 48), (21, 70), 62, 5
    LEAST_COLUMN_PITCH, SIDE_MARGINS = 262, 37
    CATEGORY = XpCategory

    def __init__(self, categories):
        super().__init__()
        self.setFrameShape(QFrame.NoFrame)
        self.setWidgetResizable(True)
        self.setBackgroundRole(QPalette.Base)
        self.page = QWidget()
        self.page.setBackgroundRole(QPalette.Base)
        self.page.setAutoFillBackground(True)
        self.categories = []
        for title, path, members in categories:
            category = self.CATEGORY(title, self.category_picture(path))
            category.setParent(self.page)
            category.clicked.connect(lambda _checked=False, names=members: self.category_chosen.emit(names))
            self.categories.append(category)
        self.page.setMinimumSize(
            self.SIDE_MARGINS + 2 * self.LEAST_COLUMN_PITCH, self.FIRST[1] + self.ROW_PITCH * self.ROWS
        )
        self.page.installEventFilter(self)
        self.setWidget(self.page)

    @staticmethod
    def heading_font():
        """The guest's Franklin Gothic Medium, whose free relative is Libre Franklin."""
        libre = "Libre Franklin" in QFontDatabase.families()
        font = QFont("Libre Franklin" if libre else "Tahoma")
        font.setPixelSize(26 if libre else 25)
        font.setWeight(QFont.Weight(650) if libre else QFont.Bold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 0.75)
        font.setHintingPreference(QFont.PreferNoHinting)
        return font

    def category_picture(self, path):
        return blended(QImage(str(path)), self.palette().base().color(), page_blend)

    def heading_colour(self):
        return self.palette().text().color()

    def paint_page(self, painter):
        painter.setFont(self.heading_font())
        painter.setPen(self.heading_colour())
        painter.drawText(*self.HEADING, "Pick a category")

    def eventFilter(self, watched, event):
        if watched is self.page and event.type() == QEvent.Resize:
            self.place_categories()
        if watched is self.page and event.type() == QEvent.Paint:
            self.paint_page(QPainter(self.page))
        return super().eventFilter(watched, event)

    def place_categories(self):
        pitch = max(self.LEAST_COLUMN_PITCH, (self.page.width() - self.SIDE_MARGINS) // 2)
        left, top = self.FIRST
        for index, category in enumerate(self.categories):
            column, row = divmod(index, self.ROWS)
            category.setGeometry(QRect(QPoint(left + column * pitch, top + row * self.ROW_PITCH), category.sizeHint()))
