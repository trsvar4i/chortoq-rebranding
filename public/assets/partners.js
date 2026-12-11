(() => {
  const root = document.querySelector('.partner');
  const form = root.querySelector('.estimate');
  const total = form.querySelector('.total');
  const amount = form.elements.amount;
  const fmt = new Intl.NumberFormat(document.documentElement.lang);
  function update() {
    const size = Number(form.elements.sku.selectedOptions[0].dataset.size);
    form.querySelector('.multiple').textContent = '× ' + size;
    total.hidden = false;
    form.querySelector('.load > div').hidden = false;
    total.querySelector('output').value = amount.validity.valid ? fmt.format(size * amount.valueAsNumber) : '—';
  }
  form.addEventListener('input', update);
  window.addEventListener('pageshow', update);
  update();

  const stage = root.querySelector('.showcase');
  const pool = stage.querySelector('.pool');
  const chapters = [...stage.querySelectorAll('.pitch')];
  const frames = [...pool.querySelectorAll('.edition')];
  const names = [...pool.querySelectorAll('.index span')];
  const hero = root.querySelector('.overture');
  const photo = root.querySelector('.inspection');
  const motion = matchMedia('(prefers-reduced-motion:no-preference) and (min-height:560px)');
  const mobile = matchMedia('(max-width:760px)');
  const clamp = x => Math.max(0, Math.min(1,x));
  let pending = false;
  function draw() {
    pending = false;
    if (!motion.matches) return;
    const h = innerHeight;
    const intro = hero.getBoundingClientRect();
    const factory = photo.getBoundingClientRect();
    const bounds = stage.getBoundingClientRect();
    const baseline = mobile.matches ? (pool.offsetHeight + h)/2 : h/2;
    const centers = chapters.map(node => {
      const box = node.getBoundingClientRect();
      return box.top + box.height/2;
    });
    if (intro.bottom > 0) hero.firstElementChild.style.transform = 'scale('+(1+.09*clamp(-intro.top/intro.height))+')';
    if (factory.top < h && factory.bottom > 0) {
      const progress = clamp((h-factory.top)/(h+factory.height));
      photo.firstElementChild.style.transform = 'translateY('+(progress-.5)*13+'%) scale(1.15)';
    }
    if (bounds.bottom < 0 || bounds.top > h) return;
    let at = 0;
    for(let i=1;i<centers.length;i++) {
      const distance = centers[i]-centers[i-1];
      const t = clamp((baseline-centers[i-1])/distance);
      at += t*t*(3-2*t);
    }
    const current = Math.round(at);
    pool.dataset.current = String(current);
    pool.style.setProperty('--pulse',String(.94+.12*Math.sin(at*Math.PI)));
    frames.forEach((frame,i) => {
      const delta = Math.max(-1,Math.min(1,i-at));
      const weight = Math.abs(delta);
      frame.style.opacity = String(1-clamp((weight-.33)/.34));
      frame.style.transform = 'translateY('+delta*19+'%) rotate('+delta*5+'deg) scale('+(1-weight*.18)+')';
      names[i].classList.toggle('lit',i===current);
    });
  }
  function schedule() {
    if (pending || !motion.matches) return;
    pending = true;
    requestAnimationFrame(draw);
  }
  function sync() {
    stage.classList.toggle('rolling',motion.matches);
    hero.firstElementChild.style.transform = photo.firstElementChild.style.transform = '';
    draw();
  }
  window.addEventListener('scroll',schedule,{passive:true});
  window.addEventListener('resize',schedule);
  window.addEventListener('pageshow',schedule);
  motion.addEventListener('change',sync);
  document.fonts.ready.then(schedule);
  sync();
})();
