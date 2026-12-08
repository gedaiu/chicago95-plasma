.pragma library
.import "Layout.js" as Layout

const NO_SIDE_BORDERS = 1;
const NORMAL_BORDERS = 3;
// Aurorae clamps the theme's SVG margins to the user's KWin border preset.
const BORDER_LIMITS = [
  { minimum: 0, maximum: 0 },
  { minimum: 1, maximum: 4 },
  { minimum: 1, maximum: 4 },
  { minimum: 4, maximum: 6 },
  { minimum: 6, maximum: 8 },
  { minimum: 8, maximum: 12 },
  { minimum: 12, maximum: 20 },
  { minimum: 23, maximum: 30 },
  { minimum: 36, maximum: 48 },
];
const BUTTON_SIZE_FACTORS = { 0: 0.8, 1: 1, 2: 1.2, 3: 1.4, 4: 1.6, 5: 1.8, 6: 2 };
const NORMAL_BUTTONS = 1;
const AERO_144_DPI_SCALE = 1.5;
// Device pixels of the Aero frame in the 144 DPI guest, whose caption buttons are 45, 40 and 75 wide.
const AERO_144_PIXELS = { resizeBorder: 11, maximizeRestoreWidth: 40, titleBar: 44 };
// Half a logical pixel of overlap aligns all three glyphs on the 96 DPI grid.
const AERO_96_BUTTON_SPACING = -0.5;

// Device pixels of the classic frame at 120 DPI: the artwork in decoration-120.svg and the caption buttons.
const CLASSIC_120_PIXELS = {
  border: 4,
  top: 28,
  title: 23,
  icon: 20,
  button: 21,
  closeGap: 2,
  titleEdge: 2,
  captionGap: 4,
};
const CLASSIC_120_SCALE = 1.25;

// KWin clips a frame's fractional last row and column: the right and bottom borders end in a transparent remainder.
function classicLayoutAt120Dpi() {
  const { border, title, icon, button, closeGap, titleEdge, captionGap } = CLASSIC_120_PIXELS;
  const borders = { borderLeft: 3, borderRight: 4, borderBottom: 5 };
  const remainder = (borders.borderLeft + borders.borderRight) * CLASSIC_120_SCALE - 2 * border;
  const buttonWidth = button / CLASSIC_120_SCALE;

  return Object.assign(borders, {
    buttonWidthMinimize: buttonWidth,
    buttonWidthMaximizeRestore: buttonWidth,
    buttonWidthClose: (button + closeGap) / CLASSIC_120_SCALE,
    titleEdgeRight: (remainder + border + titleEdge) / CLASSIC_120_SCALE,
    titleEdgeLeft: (border + titleEdge) / CLASSIC_120_SCALE,
    titleEdgeTop: (border + Math.floor((title - icon) / 2)) / CLASSIC_120_SCALE,
    titleBorderLeft: captionGap / CLASSIC_120_SCALE,
  });
}

// The device row where caption text of the given device height starts: centred in the title, like the icon.
function captionTopAt120Dpi(textHeight) {
  const { border, title } = CLASSIC_120_PIXELS;

  return border + Math.floor((title - textHeight) / 2);
}

// The imported Tahoma Bold strikes hold GDI's monochrome glyphs and advances of the NT captions at 120 DPI.
const CAPTION_STRIKES_120 = {
  "Chicago95 Windows 2000 Tahoma": "Chicago95 Windows 2000 Taskbar 120 DPI",
  Tahoma: "Chicago95 Windows XP Taskbar 120 DPI",
};

function captionFamilyAt120Dpi(family, installedFamilies) {
  const strike = CAPTION_STRIKES_120[family];

  return installedFamilies.includes(strike) ? strike : family;
}

// Captions the decoration can lay out one glyph at a time: no shaping, surrogate pairs or control characters.
function isPrintableLatin1(text) {
  return /^[\x20-\x7e\xa0-\xff]*$/.test(text);
}

// Where each piece of that artwork goes around a client of the given device size.
function deviceFramePieces(clientWidth, clientHeight) {
  const { border, top: clientTop } = CLASSIC_120_PIXELS;
  const clientRight = border + clientWidth;
  const clientBottom = clientTop + clientHeight;

  return [
    { name: "topleft", left: 0, top: 0, width: border, height: clientTop },
    { name: "top", left: border, top: 0, width: clientWidth, height: clientTop },
    { name: "topright", left: clientRight, top: 0, width: border, height: clientTop },
    { name: "left", left: 0, top: clientTop, width: border, height: clientHeight },
    { name: "right", left: clientRight, top: clientTop, width: border, height: clientHeight },
    { name: "bottomleft", left: 0, top: clientBottom, width: border, height: border },
    { name: "bottom", left: border, top: clientBottom, width: clientWidth, height: border },
    { name: "bottomright", left: clientRight, top: clientBottom, width: border, height: border },
  ];
}

function metrics(borderSize, buttonSize, aeroScale = 0) {
  const theme = Object.assign({}, Layout.values, aeroButtons(aeroScale), {
    horizontalAlignment: Qt.AlignLeft,
    verticalAlignment: Qt.AlignVCenter,
    buttonSizeFactor: BUTTON_SIZE_FACTORS[buttonSize] ?? 1,
  });

  return Object.assign(theme, borders(borderSize, aeroScale, theme), titleBar(theme, buttonSize, aeroScale));
}

function aeroButtons(aeroScale) {
  if (aeroScale >= AERO_144_DPI_SCALE) {
    return { buttonSpacing: 0, buttonWidthMaximizeRestore: AERO_144_PIXELS.maximizeRestoreWidth / AERO_144_DPI_SCALE };
  }

  return aeroScale > 0 ? { buttonSpacing: AERO_96_BUTTON_SPACING } : {};
}

// Thin and oversized KWin presets stay explicit; only the normal Aero frame takes the guest's resize border.
function borders(borderSize, aeroScale, theme) {
  const aero144 = borderSize === NORMAL_BORDERS && aeroScale === AERO_144_DPI_SCALE;
  const widths = {};

  for (const edge of ["Left", "Right", "Bottom"]) {
    const clamped = clampedBorder(edge, borderSize, theme);

    widths["border" + edge] = aero144 ? AERO_144_PIXELS.resizeBorder / aeroScale : clamped;
    widths["border" + edge + "Maximized"] = 0;
  }

  return widths;
}

function clampedBorder(edge, borderSize, theme) {
  if (borderSize === NO_SIDE_BORDERS && edge !== "Bottom") return 0;

  const limits = BORDER_LIMITS[borderSize] ?? BORDER_LIMITS[NORMAL_BORDERS];
  const width = theme["border" + edge];
  const followsScheme = borderSize === NORMAL_BORDERS && theme.followsScheme;
  const minimum = followsScheme ? Math.min(limits.minimum, width) : limits.minimum;

  return Math.min(limits.maximum, Math.max(minimum, width));
}

function titleBar(theme, buttonSize, aeroScale) {
  const height = Math.max(theme.titleHeight, theme.buttonHeight * theme.buttonSizeFactor + theme.buttonMarginTop);
  const aero144 = aeroScale === AERO_144_DPI_SCALE && buttonSize === NORMAL_BUTTONS;

  return {
    borderTop: aero144 ? AERO_144_PIXELS.titleBar / aeroScale : height + theme.titleEdgeTop + theme.titleEdgeBottom,
    borderTopMaximized: height + theme.titleEdgeTopMaximized + theme.titleEdgeBottomMaximized,
    // Raise the optical centre of the lettering one pixel within the full glass frame.
    titleHeight: aeroScale > 0 ? theme.titleHeight - 2 : theme.titleHeight,
  };
}
