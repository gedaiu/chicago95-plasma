"use strict";

// KWin skips the desktop beneath a fully opaque window, and the blur of its glass frame then reads stale pixels.
const OPAQUE = 1;
const PAINTED_OVER_DESKTOP = 0.9999;

function watchWindow(window) {
  const update = () => paintDesktopBeneath(window);
  window.decorationChanged.connect(update);
  window.fullScreenChanged.connect(update);
  update();
}

function paintDesktopBeneath(window) {
  if (window.opacity < PAINTED_OVER_DESKTOP) return;
  window.opacity = window.decorationHasAlpha && !window.fullScreen ? PAINTED_OVER_DESKTOP : OPAQUE;
}

workspace.windowAdded.connect(watchWindow);
workspace.windowList().forEach(watchWindow);
