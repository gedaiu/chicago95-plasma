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

// Device pixels of the classic frame at 120 DPI: the artwork in decoration-120.svg.
const CLASSIC_120_PIXELS = { border: 4, top: 28 };

// Where each piece of that artwork goes in a frame of the given device size.
function deviceFramePieces(width, height) {
  const { border, top } = CLASSIC_120_PIXELS;
  const columns = [
    { suffix: "left", x: 0, width: border },
    { suffix: "", x: border, width: width - 2 * border },
    { suffix: "right", x: width - border, width: border },
  ];
  const rows = [
    { prefix: "top", y: 0, height: top },
    { prefix: "", y: top, height: height - top - border },
    { prefix: "bottom", y: height - border, height: border },
  ];

  const pieces = [];

  for (const row of rows) {
    for (const column of columns) {
      const name = row.prefix + column.suffix;

      if (name !== "") pieces.push({ name, x: column.x, y: row.y, width: column.width, height: row.height });
    }
  }

  return pieces;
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
