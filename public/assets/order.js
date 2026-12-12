(() => {
  const numbers = new Intl.NumberFormat(document.documentElement.lang);
  function init() {
    const form = document.querySelector('.inquiry');
    if (!form) return;
    const sheet = form.querySelector('.order-sheet');
    const packs = JSON.parse(sheet.dataset.packs);
    const {sku, unit, amount, unknown} = form.elements;
    const print = sheet.querySelector('.order-print');
    function refresh() {
      amount.disabled = unit.disabled = unknown.checked;
      const pack = packs[sku.value];
      sheet.hidden = !pack;
      if (!pack) return;
      sheet.querySelector('[data-product]').textContent = sku.selectedOptions[0].text.replaceAll(' · ', '\u00a0· ');
      const complete = !unknown.checked && unit.value && /^[1-9][0-9]{0,8}$/.test(amount.value);
      const quantity = Number(amount.value);
      const size = unit.value === 'pieces' ? 1 : pack[unit.value];
      const input = numbers.format(quantity) + ' ' + unit.selectedOptions[0].text;
      const total = sheet.querySelector('[data-order-total]');
      const equation = sheet.querySelector('[data-equation]');
      total.textContent = sheet.dataset.missing;
      equation.textContent = '';
      print.hidden = !complete;
      if (complete) {
        total.textContent = size ? numbers.format(quantity * size) + ' ' + sheet.dataset.pieces : input;
        if (!size) equation.textContent = sheet.dataset.unavailable;
        else if (unit.value !== 'pieces') equation.textContent = input + ' × ' + numbers.format(size) + ' ' + sheet.dataset.pieces;
      }
    }
    print.addEventListener('click', () => window.print());
    form.addEventListener('input', e => {
      if ([sku, unit, amount, unknown].includes(e.target)) refresh();
    });
    refresh();
  }
  document.addEventListener('contentready',init);
  init();
})();
