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
  const network = navigator.connection;
  if (reducedMotion.matches || video.dataset.save || network?.saveData ||
      ['slow-2g','2g','3g'].includes(network?.effectiveType) || hero.dataset.line !== 'premium') return;
  const mobile = matchMedia('(max-width:760px)').matches;
  // Mobile stays on the poster until the visitor opts in to video.
  if (mobile) return;
  let repeat = false;
  try { repeat = sessionStorage.getItem('chortoq-intro') === '1'; } catch {}
  if (repeat) return;
  video.muted = true;
  hero.setAttribute('data-intro', '');
  deadline = setTimeout(reveal, 550);
  video.addEventListener('playing', () => {
    try { sessionStorage.setItem('chortoq-intro','1'); } catch {}
  }, {once:true});
  video.play().catch(reveal);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) finishIntro();
    });
    observer.observe(hero);
  }
})();
