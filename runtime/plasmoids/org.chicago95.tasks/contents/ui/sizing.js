.pragma library

const LOOK_1995_BUTTON_WIDTH = 95;
const LATER_LOOKS_BUTTON_WIDTH = 160;
const LUNA_BUTTON_WIDTH = 160;

function maxButtonWidth(configuredWidth, look) {
  if (configuredWidth > 0) return configuredWidth;

  return look === "1995" ? LOOK_1995_BUTTON_WIDTH : LATER_LOOKS_BUTTON_WIDTH;
}

const SUPERBAR_BUTTON_WIDTH = 60; // Windows 7's buttons are icons only: always one TASKITEM wide

const DPI_120 = 120;
const DPI_120_BUTTON_WIDTH = 128; // 160 device pixels in the 120-DPI guests

function styledButtonWidth(lookWidth, configuredWidth, taskbar) {
  if (taskbar.style === "aero") return SUPERBAR_BUTTON_WIDTH;
  if (configuredWidth > 0) return lookWidth;
  if (taskbar.referenceDpi === DPI_120) return DPI_120_BUTTON_WIDTH;

  return taskbar.style === "luna" ? LUNA_BUTTON_WIDTH : lookWidth;
}
