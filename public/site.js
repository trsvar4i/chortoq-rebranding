const hero = document.querySelector('.hero');
const switches = [...document.querySelectorAll('[data-switch]')];
const scenes = document.querySelectorAll('[data-scene]');
const heroTitle = document.querySelector('#hero-line-title');
const heroText = document.querySelector('#hero-line-text');
const visualLabel = document.querySelector('#visual-label');
const visualFormat = document.querySelector('#visual-format');
const heroProducts = document.querySelector('#hero-products');
const heroBuy = document.querySelector('#hero-buy');

function selectLine(line) {
  const details = JSON.parse(hero.dataset.details)[line];
  hero.dataset.line = line;
  heroTitle.textContent = details.title;
  heroText.textContent = details.description;
  visualLabel.textContent = details.label;
  visualFormat.textContent = details.format;
  heroProducts.hash = 'line-' + line;
  heroBuy.search = '?sku=' + line;
  document.querySelector('.head-buy').search = '?sku=' + line;
  hero.querySelector('.secondary').search = '?sku=' + line;
  heroBuy.dataset.buy = line;

  for (const link of switches) {
    link.setAttribute('aria-pressed', String(link.dataset.switch === line));
  }
  for (const scene of scenes) {
    scene.hidden = scene.dataset.scene !== line;
  }
  hero.dispatchEvent(new Event('linechange'));
}

for (const [index, link] of switches.entries()) {
  link.removeAttribute('aria-current');
  link.setAttribute('role', 'button');
  link.setAttribute('aria-pressed', String(link.dataset.switch === hero.dataset.line));
  link.addEventListener('click', (event) => {
    event.preventDefault();
    selectLine(link.dataset.switch);
  });
  link.addEventListener('keydown', (event) => {
    if (event.key === ' ') {
      event.preventDefault();
      selectLine(link.dataset.switch);
    }
    const offsets = { ArrowLeft: -1, ArrowRight: 1 };
    if (event.key in offsets) {
      event.preventDefault();
      const nextIndex = (index + offsets[event.key] + switches.length) % switches.length;
      const next = switches[nextIndex];
      selectLine(next.dataset.switch);
      next.focus();
    }
  });
}

const menu = document.querySelector('.mobile-menu');
const summary = menu.querySelector('summary');
menu.addEventListener('click', (event) => {
  if (event.target.closest('a')) menu.open = false;
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && menu.open) {
    menu.open = false;
    summary.focus();
  }
});

// Reveal pairs while the Classic bottle stays in view. Native scrolling remains reversible.
(() => {
  const section = document.querySelector('#minerals');
  if (!section) return;

  const stage = section.querySelector('.mineral-stage');
  const facts = section.querySelectorAll('.mineral-facts > div');
  const motion = matchMedia('(min-height: 560px) and (prefers-reduced-motion: no-preference)');
  let pending = false;

  function renderMinerals() {
    pending = false;
    const bounds = section.getBoundingClientRect();
    if (bounds.bottom < 0 || bounds.top > innerHeight) return;
    const travel = bounds.height - stage.offsetHeight;
    if (travel <= 0) return;

    const progress = -bounds.top / travel;
    facts.forEach((fact, index) => {
      const start = Math.floor(index / 2) * 0.34 - 0.16 + (index % 2) * 0.06;
      const fraction = Math.min(1, Math.max(0, (progress - start) / 0.23));
      const reveal = fraction * fraction * (3 - 2 * fraction);
      fact.style.setProperty('--reveal', reveal);
    });
  }

  function queueMinerals() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(renderMinerals);
  }

  function setMotion() {
    section.toggleAttribute('data-animated', motion.matches);
    if (motion.matches) {
      window.addEventListener('scroll', queueMinerals, { passive: true });
      window.addEventListener('resize', queueMinerals);
      queueMinerals();
    } else {
      window.removeEventListener('scroll', queueMinerals);
      window.removeEventListener('resize', queueMinerals);
    }
  }

  motion.addEventListener('change', setMotion);
  setMotion();
})();

const languages = document.querySelector('.languages');
document.addEventListener('click', event => {
  if (!languages.contains(event.target)) languages.open = false;
  if (!menu.contains(event.target)) menu.open = false;
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && languages.open) {
    languages.open = false;
    languages.querySelector('summary').focus();
  }
});

const locale = document.documentElement.lang;
const prefix = locale === 'ru' ? '' : '/' + (locale === 'kk' ? 'kz' : locale);
let query = new URLSearchParams(location.search);
const stats = document.querySelector('#statistics');
stats.closest('label').hidden = false;
try { stats.checked = localStorage.getItem('stats-v1') === 'yes'; } catch {}
stats.addEventListener('change', () => {
  try { localStorage.setItem('stats-v1',stats.checked ? 'yes' : 'no'); } catch {}
});
function record(kind, sku, seller = '') {
  if (!stats.checked || navigator.globalPrivacyControl) return;
  try { if (localStorage.getItem('stats-v1') !== 'yes') return; } catch { return; }
  const data = new URLSearchParams({kind, sku, seller, city: query.get('city') || '', consent:'yes'});
  navigator.sendBeacon?.(prefix + '/events/', data);
}
document.addEventListener('click', event => {
  const store = event.target.closest('[data-store]');
  if (store) record('retailer', store.dataset.sku, store.dataset.store);
  const variant = event.target.closest('a.variant');
  if (variant) record('variant',new URL(variant.href).searchParams.get('sku'));
});
document.addEventListener('change', event => {
  if (!event.target.matches('.inquiry select[name=goal]')) return;
  const field = event.target.form.elements.city;
  field.required = event.target.value !== 'export';
  const caption = field.closest('label').firstChild;
  caption.textContent = caption.textContent.replace(/ *[*]$/, '') + (field.required ? ' *' : '');
});

// Retain the original form and its idempotency key if a response is lost.
if (document.querySelector('.filters, .inquiry') && window.fetch && window.AbortController) {
  const [waiting, failure, retry] = {
    ru: ['Загрузка…', 'Не удалось получить ответ. Проверьте подключение.', 'Повторить'],
    en: ['Loading…', 'No response. Check your connection.', 'Try again'],
    kk: ['Жүктелуде…', 'Жауап келмеді. Байланысты тексеріңіз.', 'Қайталау'],
    uz: ['Yuklanmoqda…', 'Javob kelmadi. Internetni tekshiring.', 'Qayta urinish']
  }[locale];
  let renderedSearch = location.search;
  window.addEventListener('popstate', event => {
    // A fragment traversal keeps the current filters and any unsent form values.
    if (!event.state?.filters && location.search === renderedSearch) return;
    if (new URLSearchParams(location.search).toString() !== query.toString()) location.reload();
  });
  document.addEventListener('submit', async event => {
    const current = event.target;
    if (!current.matches('.filters, .inquiry')) return;
    event.preventDefault();
    if (current.hasAttribute('aria-busy')) return;
    const post = current.method === 'post';
    const url = new URL(current.action);
    const fields = new URLSearchParams(new FormData(current));
    if (!post) url.search = fields.toString();
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), 15000);
    const status = document.createElement('p');
    current.parentNode.querySelector('.network-status')?.remove();
    status.className = 'network-status notice';
    status.setAttribute('role', 'status');
    current.after(status);
    status.textContent = waiting;
    current.setAttribute('aria-busy','true');
    const controls = [...current.elements].filter(control => !control.disabled);
    controls.forEach(control => control.disabled = true);
    try {
      const response = await fetch(url, {
        method: current.method, body: post ? fields : undefined, signal: abort.signal
      });
      if (response.status === 429) {
        status.textContent = {ru:'Слишком много запросов. Повторите через минуту.', en:'Too many requests. Try again in one minute.', uz:'So‘rovlar ko‘p. Bir daqiqadan keyin qayta urining.', kk:'Сұрау тым көп. Бір минуттан кейін қайталаңыз.'}[locale];
        return;
      }
      if (!response.ok && ![409,422].includes(response.status)) throw Error();
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = doc.querySelector('main .inner');
      if (!next) throw Error();
      if (post && next.querySelector('[role=status]')) record('request',fields.get('sku'));
      if (!post) {
        history.pushState({filters:true}, '', url);
        renderedSearch = location.search;
        query = url.searchParams;
        document.querySelectorAll('a[lang]').forEach(link => link.search = url.search);
        if (query.get('city') && query.get('sku')) record('search',query.get('sku'));
      }
      // Focus once below. Native autofocus is only needed on full-page submissions.
      next.querySelectorAll('[autofocus]').forEach(el => el.removeAttribute('autofocus'));
      document.querySelector('main .inner').replaceWith(next);
      next.dispatchEvent(new Event('contentready',{bubbles:true}));
      const target = next.querySelector('[aria-invalid=true], [role=alert], [role=status], .filters + *');
      if (target) {
        if (target.tabIndex < 0) target.tabIndex = -1;
        target.focus({preventScroll:true});
        target.scrollIntoView({block:'nearest'});
      }
    } catch {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'cta';
      button.textContent = retry;
      button.onclick = () => current.requestSubmit();
      status.replaceChildren(failure + ' ',button);
      button.focus();
    } finally {
      clearTimeout(timer);
      current.removeAttribute('aria-busy');
      controls.forEach(control => control.disabled = false);
    }
  });
}
