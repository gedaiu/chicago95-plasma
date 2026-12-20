.pragma library

const DPI_120_SCALE = 1.25;
const TWO_DIGIT_YEAR = -2;
const DPI_SUFFIXES = new Map([
  [1, ""],
  [DPI_120_SCALE, " 120 DPI"],
]);
const SCALABLE_FAMILIES = { 2000: "Chicago95 Windows 2000 Tahoma", 2001: "Tahoma" };
const NT_MENU_LOOKS = ["2000", "2001", "luna"];
const NT_MENU_STRIKE = "Chicago95 Windows XP Menu 120 DPI";

function nativeFamily(look, scale, families) {
  const family = look === "1995" || look === "1998" ? bitmapFamily(look, scale) : SCALABLE_FAMILIES[look];

  return families.includes(family) ? family : "";
}

// The bitmap strikes exist only for the two measured scales.
function bitmapFamily(look, scale) {
  if (!DPI_SUFFIXES.has(scale)) return "";

  return "Chicago95 Windows " + look.slice(TWO_DIGIT_YEAR) + DPI_SUFFIXES.get(scale);
}

// Windows 2000 and XP draw their menus with the same 14-pixel Tahoma strike at 120 DPI.
function menuStrikeFamily(look, scale, families) {
  const measured = scale === DPI_120_SCALE && NT_MENU_LOOKS.includes(look) && families.includes(NT_MENU_STRIKE);

  return measured ? NT_MENU_STRIKE : "";
}
