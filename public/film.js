(() => {
  const hero = document.querySelector('#film');
  const video = hero.querySelector('.film-video');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let deadline;

  function reveal() {
    clearTimeout(deadline);
    hero.removeAttribute('data-intro');
  }

  function finishIntro() {
    reveal();
    video.pause();
  }

  hero.addEventListener('linechange', finishIntro);
  const control = hero.querySelector('.playback');
  control.hidden = false;
  function syncControl() {
    control.textContent = video.paused ? '▷' : 'Ⅱ';
    control.setAttribute('aria-label', video.paused ? control.dataset.play : control.dataset.pause);
  }
  control.addEventListener('click', () => {
    if (video.paused) video.play().catch(reveal);
    else finishIntro();
  });
  video.addEventListener('pause', syncControl);
  video.addEventListener('play', syncControl);
  syncControl();
  hero.addEventListener('focusin', event => {
    if (event.target !== control) finishIntro();
  });
  reducedMotion.addEventListener('change', finishIntro);
  video.addEventListener('error', () => {
    hero.setAttribute('data-film-failed', '');
    reveal();
  });
  video.addEventListener('ended', reveal);
  video.addEventListener('timeupdate', () => {
    if (video.duration - video.currentTime <= 1.65) reveal();
  });

  if (reducedMotion.matches || hero.dataset.line !== 'premium') return;
  hero.setAttribute('data-intro', '');
  video.muted = true;
  // A stalled download must never keep the navigation hidden.
  deadline = setTimeout(finishIntro, 3500);
  video.addEventListener('playing', () => {
    clearTimeout(deadline);
    deadline = setTimeout(reveal, 11500);
  }, { once: true });
  video.play().catch(reveal);
})();
