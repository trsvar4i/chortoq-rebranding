// Native adaptations of Scroll Pill Header, Chapter Rail and Reveal Footer.
// Reference: https://github.com/aliakseych/components (see MOTION.md).
(() => {
  const bar = document.querySelector('.topbar');
  const inner = bar.querySelector('.header-inner');
  const boundary = document.querySelector('#film, .overture, .vista, .banner, .cover');
  const pinned = document.querySelector('.showcase, #minerals');
  const footer = document.querySelector('.footer');
  const motion = matchMedia('(prefers-reduced-motion:no-preference)');
  const large = matchMedia('(min-width:1280px) and (min-height:590px)');
  let lastY = scrollY, frame = 0, leaving = 0;

  // Reuse the original controls so language, selected SKU and keyboard focus persist.
  function undock() {
    if (!bar.classList.contains('docked')) return;
    clearTimeout(leaving);
    leaving = 0;
    bar.classList.remove('docked','leaving');
    bar.style.removeProperty('height');
  }
  function dock() {
    clearTimeout(leaving);
    leaving = 0;
    bar.classList.remove('leaving');
    if (bar.classList.contains('docked')) return;
    bar.style.height = bar.offsetHeight + 'px';
    bar.classList.add('docked');
  }
  function readHeader(y) {
    if (y <= 0 || innerHeight < 430) return undock();
    const past = boundary?.isConnected ? boundary.getBoundingClientRect().bottom < 0 : y > 260;
    const keep = bar.querySelector('details[open],:focus-visible');
    if (keep && past) return dock();
    // Leave the full stage free while the bottle or its facts are pinned.
    if (pinned?.matches('.rolling, [data-animated]')) {
      const box = pinned.getBoundingClientRect();
      if (box.top < 80 && box.bottom > 80 && (innerWidth <= 760 || pinned.id === 'minerals')) {
        return undock();
      }
    }
    if (y < lastY - 12 && past && !document.activeElement.matches('input,textarea,select')) dock();
    if ((!past || y > lastY + 8) && bar.classList.contains('docked') && !leaving && !keep) {
      if (!motion.matches) return undock();
      bar.classList.add('leaving');
      leaving = setTimeout(undock,210);
    }
  }
  bar.addEventListener('focusin', () => {
    if (scrollY > 260 || leaving) dock();
  });
  bar.addEventListener('focusout', () => requestAnimationFrame(() => {
    if (!bar.contains(document.activeElement)) {
      bar.querySelectorAll('details[open]').forEach(el => el.open=false);
    }
  }));

  const story = document.querySelector('.partner');
  let rail, chapters, dots, active = -1;
  if (story) {
    chapters = [...story.querySelectorAll('#intro,.pitch,#estimate,#bottling,#export')];
    rail = document.createElement('nav');
    rail.className = 'chapter-rail';
    rail.setAttribute('aria-label',story.querySelector('h1').textContent);
    dots = chapters.map(chapter => {
      const link = document.createElement('a');
      link.href = '#' + chapter.id;
      const label = document.createElement('span');
      label.textContent = chapter.querySelector('h1,h2').textContent;
      link.append(label,document.createElement('i'));
      rail.append(link);
      return link;
    });
    story.before(rail);
  }
  function readRail() {
    if (!rail || !large.matches) return;
    const middle = innerHeight * .5;
    const bounds = chapters.map(node => node.getBoundingClientRect());
    let index = 0;
    bounds.forEach(({top},i) => { if (top <= middle) index=i; });
    const start = bounds[index].top;
    const end = bounds[index+1]?.top ?? bounds[index].bottom;
    const progress = Math.min(1,Math.max(0,(middle-start)/Math.max(1,end-start)));
    rail.toggleAttribute('data-end',footer.getBoundingClientRect().top < middle+150);
    if (active !== index) {
      dots[active]?.removeAttribute('aria-current');
      active = index;
      dots[index].setAttribute('aria-current','location');
    }
    dots[index].style.setProperty('--progress',progress.toFixed(3));
  }
  function draw() {
    frame = 0;
    const y = Math.max(0,scrollY);
    readHeader(y);
    if (Math.abs(y-lastY)>12 || !y) lastY=y;
    readRail();
  }
  function schedule() { if (!frame) frame=requestAnimationFrame(draw); }
  addEventListener('scroll',schedule,{passive:true});
  addEventListener('pageshow',schedule);
  addEventListener('resize',() => {
    if (!bar.querySelector('details[open]')) undock();
    schedule();
  });
  document.fonts.ready.then(schedule);
  document.addEventListener('contentready',undock);

  const tabs = document.querySelector('.line-switch');
  if (tabs) {
    const hero = document.querySelector('#film');
    function align() {
      const selected = tabs.querySelector('[aria-pressed=true],[aria-current=true]');
      if (!selected) return;
      const rect = selected.getBoundingClientRect();
      tabs.style.setProperty('--tab-x',rect.left-tabs.getBoundingClientRect().left+'px');
      tabs.style.setProperty('--tab-size',rect.width+'px');
      tabs.classList.add('tracking');
    }
    hero.addEventListener('linechange',() => {
      align();
      if (!motion.matches) return;
      hero.setAttribute('data-switching','');
    });
    hero.addEventListener('animationend',e => {
      if (e.target.matches('.hero-description')) hero.removeAttribute('data-switching');
    });
    if ('ResizeObserver' in window) new ResizeObserver(align).observe(tabs);
    document.fonts.ready.then(align);
  }

  const tide = footer.querySelector('.tide');
  let lightFrame = 0, x = 0;
  tide.addEventListener('pointermove',event => {
    if (!motion.matches || event.pointerType !== 'mouse') return;
    x = event.clientX;
    if (!lightFrame) lightFrame=requestAnimationFrame(() => {
      lightFrame=0;
      tide.style.setProperty('--light',x+'px');
    });
  });
  tide.addEventListener('pointerleave',() => {
    cancelAnimationFrame(lightFrame);
    lightFrame=0;
    tide.style.removeProperty('--light');
  });
})();
