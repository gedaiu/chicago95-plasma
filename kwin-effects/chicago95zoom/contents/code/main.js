"use strict";

// kwinrc [Effect-chicago95zoom]: Minimize, Maximize (setup/animations.conf), TitleBarHeight and WindowTextureTopDown.
const METRICS = { titleBarHeight: 18, durationMs: 260 };
const CLASSIC_STRIP_INSET = 4;
const UNCHOSEN = false;
const MINIMIZING = 1;
const RESTORING = 0;

class ZoomEffect {
  constructor() {
    effect.configChanged.connect(() => this.loadConfig());
    effect.animationEnded.connect((window, animation) => this.continueZoom(window, animation));
    effects.windowAdded.connect((window) => this.manage(window));
    effects.stackingOrder.forEach((window) => this.manage(window));
    this.loadConfig();
  }

  loadConfig() {
    this.duration = animationTime(METRICS.durationMs);
    this.zoomsMinimize = effect.readConfig("Minimize", UNCHOSEN);
    this.zoomsMaximize = effect.readConfig("Maximize", UNCHOSEN) && !effect.readConfig("InstantMaximize", UNCHOSEN);
    this.titleBarHeight = effect.readConfig("TitleBarHeight", METRICS.titleBarHeight);
    this.lunaTitleStrip = effect.readConfig("LunaTitleStrip", UNCHOSEN);
    this.classicStripSpeed = effect.readConfig("ClassicStripSpeed", 0);
    this.classicStripMaxMs = effect.readConfig("ClassicStripMaxMs", 0);
    this.textureTopDown = Number(effect.readConfig("WindowTextureTopDown", UNCHOSEN));
    const palette = effect.readConfig("ClassicStripPalette", "");
    this.classicStripPalette = /^(#[0-9a-f]{6})(,#[0-9a-f]{6})?$/i.test(palette)
      ? palette.split(",").map((color) => parseInt(color.slice(1), 16))
      : [];
  }

  manage(window) {
    window.minimizedChanged.connect(() => (window.minimized ? this.zoomToButton(window) : this.zoomFromButton(window)));
    window.windowMaximizedStateAboutToChange.connect((changing) => {
      changing.zoomFrom = Object.assign({}, changing.geometry);
    });
    window.windowMaximizedStateChanged.connect((changed) => this.zoomBetweenFrames(changed));
  }

  zoomToButton(window) {
    if (!this.zoomsMinimize || !hasButton(window) || effects.hasActiveFullScreenEffect) return;
    if (this.playTitleStrip(window, MINIMIZING)) return;
    this.play(
      window,
      minimizeKeyframes(window.geometry, window.iconGeometry, this.titleBarHeight),
      QEasingCurve.InCubic,
    );
  }

  zoomFromButton(window) {
    if (!this.zoomsMinimize || !hasButton(window) || effects.hasActiveFullScreenEffect) return;
    if (this.playTitleStrip(window, RESTORING)) return;
    this.play(
      window,
      restoreKeyframes(window.geometry, window.iconGeometry, this.titleBarHeight),
      QEasingCurve.OutCubic,
    );
  }

  zoomBetweenFrames(window) {
    if (!this.zoomsMaximize || !window.visible || !window.zoomFrom) return;
    // One size and translation pair for the whole resize: replacing it mid-maximize leaves stale frame parts on screen.
    this.play(window, [window.zoomFrom, window.geometry], QEasingCurve.OutCubic);
  }

  playTitleStrip(window, direction) {
    const inset = this.classicStripSpeed ? CLASSIC_STRIP_INSET : 0;

    if (!this.drawsTitleStrip(window, inset)) return false;
    if (window.zoomAnimation) cancel(window.zoomAnimation);
    delete window.zoomSteps;

    const { transform, uniforms } = titleStripGeometry(window, { titleHeight: this.titleBarHeight, inset }, direction);

    window.zoomAnimation = animate({
      window,
      duration: this.stripDuration(uniforms, window.screen),
      curve: QEasingCurve.Linear,
      fragmentShader: this.stripShader,
      keepAlive: false,
      animations: [
        { type: Effect.Size, from: transform.size, to: transform.size },
        { type: Effect.Translation, from: transform.translation, to: transform.translation },
      ].concat(
        uniformTracks(
          Object.assign(uniforms, this.classicColors(window, inset), { textureTopDown: this.textureTopDown }),
        ),
      ),
    });

    return true;
  }

  drawsTitleStrip(window, inset) {
    if (!this.lunaTitleStrip && !this.classicStripSpeed) return false;
    if (!window.normalWindow || !fitsTitleStrip(window, inset)) return false;
    if (this.stripShader === undefined) this.stripShader = loadTitleStripShader();

    return Boolean(this.stripShader);
  }

  stripDuration(uniforms, screen) {
    if (!this.classicStripSpeed) return this.duration;

    const outputScale = screen?.devicePixelRatio || screen?.scale || 1;
    const pace = { speed: this.classicStripSpeed, maximum: this.classicStripMaxMs };

    return animationTime(classicStripDuration(uniforms, outputScale, pace));
  }

  classicColors(window, inset) {
    const palette = inset && window.hasDecoration ? this.classicStripPalette : [];
    const [classicStart = -1, classicEnd = classicStart] = palette;

    return { classicStart, classicEnd };
  }

  play(window, keyframes, curve) {
    if (window.zoomAnimation) cancel(window.zoomAnimation);
    window.zoomSteps = segments(keyframes, window.geometry, this.duration);
    window.zoomCurve = curve;
    this.startStep(window);
  }

  // Each step holds its last frame until the next one starts, so the window never flashes back between them.
  startStep(window) {
    const step = window.zoomSteps.shift();

    window.zoomAnimation = animate({
      window: window,
      duration: step.duration,
      curve: window.zoomCurve,
      keepAlive: window.zoomSteps.length > 0,
      animations: [
        { type: Effect.Size, from: step.from.size, to: step.to.size },
        { type: Effect.Translation, from: step.from.translation, to: step.to.translation },
      ],
    });
  }

  continueZoom(window, animation) {
    if (firstAnimation(window.zoomAnimation) !== animation) return;
    const finished = window.zoomAnimation;

    if (!window.zoomSteps?.length) {
      delete window.zoomAnimation;

      return;
    }

    this.startStep(window);
    cancel(finished);
  }
}

function loadTitleStripShader() {
  try {
    return effect.addFragmentShader(Effect.MapTexture, "title-strip.frag");
  } catch (error) {
    console.warn("Window title strip shader unavailable:", error);

    return 0;
  }
}

function fitsTitleStrip(window, inset) {
  const texture = window.expandedGeometry;
  const frame = window.geometry;

  if (!texture?.width || !texture.height) return false;

  return frame.width > 2 * inset && frame.height > inset;
}

function uniformTracks(uniforms) {
  return Object.entries(uniforms).map(([uniform, value]) => ({
    type: Effect.ShaderUniform,
    from: value,
    to: value,
    uniform,
  }));
}

function titleStripGeometry(window, { titleHeight, inset = 0 }, direction) {
  const { geometry: frame, expandedGeometry: texture, iconGeometry: button } = window;
  const height = Math.min(titleHeight, frame.height - inset, button.height);
  const taskY = button.y + (button.height - height) / 2;
  const left = Math.min(texture.x, button.x);
  const top = Math.min(texture.y, taskY);
  const width = Math.max(texture.x + texture.width, button.x + button.width) - left;
  const canvas = { left, top, width, height: Math.max(texture.y + texture.height, taskY + height) - top };

  return {
    transform: frameWhoseTextureCovers(canvas, frame, texture),
    uniforms: {
      canvasX: left - texture.x,
      canvasY: top - texture.y,
      canvasWidth: canvas.width,
      canvasHeight: canvas.height,
      sourceWidth: texture.width,
      sourceHeight: texture.height,
      stripX: frame.x + inset - texture.x,
      stripY: frame.y + inset - texture.y,
      stripWidth: frame.width - 2 * inset,
      stripHeight: height,
      taskX: button.x - texture.x,
      taskY: taskY - texture.y,
      taskWidth: button.width,
      minimizing: direction,
    },
  };
}

// KWin scales the expanded texture, shadow included, about the frame.
function frameWhoseTextureCovers(canvas, frame, texture) {
  const scaleX = canvas.width / texture.width;
  const scaleY = canvas.height / texture.height;
  const corner = {
    left: canvas.left + (frame.x - texture.x) * scaleX,
    top: canvas.top + (frame.y - texture.y) * scaleY,
  };

  return placementAt(corner, { width: frame.width * scaleX, height: frame.height * scaleY }, frame);
}

// The native speed is measured on the main axis of travel.
function classicStripDuration({ stripX, stripY, taskX, taskY }, scale, pace) {
  const distance = Math.max(Math.abs(taskX - stripX), Math.abs(taskY - stripY));

  return Math.max(1, Math.min(pace.maximum || Infinity, Math.round((distance * scale) / pace.speed)));
}

function metrics() {
  return METRICS;
}

function hasButton(window) {
  return window.iconGeometry.width > 0 && window.iconGeometry.height > 0;
}

function minimizeKeyframes(frame, button, titleBarHeight = METRICS.titleBarHeight) {
  return [frame, titleBar(frame, titleBarHeight), button];
}

function restoreKeyframes(frame, button, titleBarHeight = METRICS.titleBarHeight) {
  return [button, titleBar(frame, titleBarHeight), frame];
}

// Equal steps between keyframes, each as the Size and Translation KWin draws the window's frame with.
function segments(keyframes, frame, duration) {
  const steps = keyframes.length - 1;

  return keyframes.slice(1).map((target, index) => ({
    from: placement(keyframes[index], frame),
    to: placement(target, frame),
    duration: Math.round(duration / steps),
  }));
}

function firstAnimation(animation) {
  return Array.isArray(animation) ? animation[0] : animation;
}

function titleBar(rect, titleBarHeight) {
  return Object.assign({}, rect, { height: Math.min(titleBarHeight, rect.height) });
}

function placement(rect, frame) {
  return placementAt({ left: rect.x, top: rect.y }, rect, frame);
}

// KWin scales a window about its centre, so the translation moves that centre onto the placed rect's.
function placementAt(corner, size, frame) {
  return {
    size: { value1: size.width, value2: size.height },
    translation: {
      value1: corner.left - frame.x - (frame.width - size.width) / 2,
      value2: corner.top - frame.y - (frame.height - size.height) / 2,
    },
  };
}

new ZoomEffect();
