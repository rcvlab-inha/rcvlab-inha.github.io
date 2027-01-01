// The small trail mascot is drawn separately from the original RCV artwork.
(() => {
  const find = id => document.getElementById(id);
  const hero = find('home'), trail = find('monkey-trail');
  const scene = find('monkey'), walker = find('walker'), toggle = find('motion-toggle');
  if (document.documentElement.classList.contains('cover-view')) {
    scene.disabled = true;
    return;
  }

  const canvas = walker.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const tau = Math.PI * 2;
  const dark = '#702d12', cream = '#fff0c9', fur = '#ff8c28', shade = '#d65a15';
  const eyes = '#371909';
  ctx.scale(canvas.width / 112, canvas.height / 105);
  ctx.lineCap = ctx.lineJoin = 'round';

  function oval(x, y, rx, ry, fill, outline = false, tilt = 0) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, tilt, 0, tau);
    ctx.fillStyle = fill;
    ctx.fill();
    if (outline) {
      ctx.strokeStyle = dark;
      ctx.lineWidth = 2.6;
      ctx.stroke();
    }
  }

  function line(path, color, width) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke(path);
  }

  function limb(x, y, bendX, bendY, endX, endY, color) {
    const path = new Path2D();
    path.moveTo(x, y);
    path.quadraticCurveTo(bendX, bendY, endX, endY);
    line(path, dark, 13);
    line(path, color, 8);
  }

  function face(tilt, blink, happy, front) {
    ctx.save();
    ctx.translate(64, 36);
    ctx.rotate(tilt);
    for (const side of [-1, 1]) {
      oval(26 * side, 2, 11, 12, fur, true);
      oval(27 * side, 2, 6, 7, '#ffc485');
    }
    const coat = ctx.createRadialGradient(-6, -19, 0, 0, 0, 32);
    coat.addColorStop(0, '#ffbe56');
    coat.addColorStop(.65, fur);
    coat.addColorStop(1, shade);
    oval(0, 0, 29, 28, coat, true);
    ctx.translate(front ? 0 : 5, 2);
    oval(-9, -1, 13, 17, cream, false, -.18);
    oval(9, -1, 13, 17, cream, false, .18);
    oval(0, 10, 23, 12, cream);
    for (const side of [-1, 1]) {
      const x = 10 * side;
      if (happy) {
        const arc = new Path2D();
        arc.moveTo(x - 3.5, 0);
        arc.quadraticCurveTo(x, -6, x + 3.5, 0);
        line(arc, eyes, 2.6);
      } else {
        oval(x, -2, 3.4, blink ? .8 : 5.2, eyes);
        if (!blink) oval(x + 1, -4.3, 1.3, 1.5, '#fff');
      }
      oval(side * 2.2, 5, 1.15, 1.5, dark);
      oval(side * 16, 8, 3.5, 2, '#ffb078');
    }
    const smile = new Path2D('M-10 10 Q0 20 10 10');
    line(smile, dark, 2.7);
    ctx.restore();
  }

  // Keep the planted foot on the ground. Each airborne foot lifts on its return.
  function draw(time, stride, facing, action, progress) {
    const walking = action === 'walk', wave = action === 'wave';
    const airborne = action === 'flip' || action === 'leap';
    const lift = airborne ? Math.sin(progress * Math.PI) : 0;
    const step = walking ? Math.sin(stride) : 0;
    const bob = walking ? -3 * step * step : Math.sin(time * 3) * .8;
    const sway = Math.sin(time * 4);
    const spin = action === 'flip' ? tau * progress * progress * (3 - 2 * progress) : 0;
    ctx.clearRect(0, 0, 112, 105);
    ctx.save();
    ctx.translate(56, 53);
    ctx.scale(facing, 1);
    ctx.rotate(spin);
    ctx.translate(-56, -53);
    const tail = new Path2D();
    tail.moveTo(49, 77 + bob);
    tail.bezierCurveTo(6, 95, 1, 50 + 6 * sway, 20, 51 + 6 * sway);
    tail.bezierCurveTo(31, 51 + 6 * sway, 29, 66 + 4 * sway, 21, 62 + 4 * sway);
    line(tail, dark, 11);
    line(tail, fur, 6.3);
    for (const side of [1, -1]) {
      const swing = side * step;
      const x = 59 + side * (6 + 7 * lift) + 13 * swing;
      const y = 96 - (walking ? 8 * Math.max(0, side * Math.cos(stride)) : 0) - lift * 7;
      limb(59 + side * 6, 78 + bob, x + 5, y - 9, x, y, side === 1 ? shade : fur);
      oval(x + 2, y, 8.4, 4.8, cream, true, swing * -.2);
    }
    ctx.translate(0, bob);
    const reach = wave ? Math.sin(time * 15) * 5 : 0;
    const handY = wave ? 50 : 75 - 24 * lift;
    const handX = wave ? 97 + reach : 81 - 9 * step + 7 * lift;
    limb(69, 62, 87, wave ? 71 : 65, handX, handY, shade);
    oval(handX, handY, 6, 7, cream, true);
    oval(59, 68, 17, 18.5, fur, true);
    oval(63, 70, 10, 13, cream);
    const wrist = 43 + 14 * step - 12 * lift;
    limb(49, 60, 39 + 6 * step, 66, wrist, 78 - 21 * lift, fur);
    oval(wrist, 78 - 21 * lift, 6, 6, cream, true);
    face(wave ? -.11 : .045 * step + .03 * sway, time % 3.7 < .12, lift > .34 || wave, !walking);
    ctx.restore();
    canvas.style.transform = 'translateY(' + (-lift * (action === 'flip' ? 119 : 84)) + '%)';
  }

  let paused = reduced.matches, visible = false, hovered = false;
  let position = 0, direction = 1, limit = 0, scale = 1, initialized = false;
  let elapsed = 0, stride = 0, rest = 0, nextRest = 4.4;
  let action = '', started = 0, clicks = 0, timer, frame = 0, lastTime = 0;
  const durations = {flip: .92, wave: 1.35, leap: .74};
  const canRun = () => visible && !document.hidden && !paused;

  function layout() {
    if (!trail.clientWidth) return;
    scale = walker.clientHeight / 105;
    limit = Math.max(0, toggle.offsetLeft - walker.offsetWidth - 6);
    position = initialized ? Math.min(position, limit) : limit * .14;
    initialized = true;
    walker.style.transform = 'translateX(' + position + 'px)';
  }

  function tick(now) {
    const dt = lastTime ? Math.min((now - lastTime) / 1000, .06) : 0;
    lastTime = now;
    elapsed += dt;
    if (action && elapsed - started >= durations[action]) action = '';
    const watching = hovered || walker.matches(':focus-visible');
    const pose = action || (watching ? 'idle' : rest > 0 ? 'wave' : 'walk');
    if (pose === 'walk') {
      const travel = dt * 64;
      position += travel * scale * direction;
      stride += travel * Math.PI / 26;
      if ((direction < 0 && position <= 0) || (direction > 0 && position >= limit)) {
        position = Math.min(limit, Math.max(0, position));
        direction *= -1;
        rest = 1.1;
        nextRest = 5;
      } else if ((nextRest -= dt) <= 0) {
        rest = 1.25;
        nextRest = 5.5;
      }
      walker.style.transform = 'translateX(' + position + 'px)';
    } else if (!action) rest = Math.max(0, rest - dt);
    draw(elapsed, stride, direction, pose, action ? (elapsed - started) / durations[action] : 0);
    frame = requestAnimationFrame(tick);
  }

  function sync() {
    cancelAnimationFrame(frame);
    lastTime = 0;
    if (canRun()) frame = requestAnimationFrame(tick);
    else if (!visible || paused) {
      action = '';
      delete walker.dataset.reaction;
      scene.classList.remove('scanning');
      draw(1, 0, direction, 'idle', 0);
    }
  }

  function setPaused(value) {
    paused = value;
    toggle.classList.toggle('stopped', paused);
    toggle.title = paused ? 'Play mascot' : 'Pause mascot';
    toggle.setAttribute('aria-label', toggle.title);
    sync();
  }

  function play() {
    const hello = find('hello');
    clearTimeout(timer);
    if (canRun()) {
      action = ['flip', 'wave', 'leap'][clicks++ % 3];
      walker.dataset.reaction = action;
      started = elapsed;
      scene.classList.remove('scanning');
      void scene.offsetWidth;
      scene.classList.add('scanning');
    } else draw(1, 0, direction, 'wave', 0);
    hello.textContent = 'Hi, RCV!';
    hello.classList.add('on');
    timer = setTimeout(() => {
      hello.classList.remove('on');
      hello.textContent = '';
      scene.classList.remove('scanning');
      delete walker.dataset.reaction;
      if (!canRun()) draw(1, 0, direction, 'idle', 0);
    }, 1650);
  }

  trail.hidden = false;
  layout();
  setPaused(paused);
  walker.addEventListener('pointerenter', e => { hovered = e.pointerType === 'mouse'; });
  walker.addEventListener('pointerleave', () => { hovered = false; });
  walker.addEventListener('click', play);
  scene.addEventListener('click', play);
  toggle.addEventListener('click', () => setPaused(!paused));
  reduced.addEventListener('change', event => setPaused(event.matches));
  document.addEventListener('visibilitychange', sync);
  new ResizeObserver(layout).observe(trail);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  }).observe(hero);
})();
