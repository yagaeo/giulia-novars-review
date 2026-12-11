(() => {
  const catalog = document.querySelector('[data-salon-catalog]');
  if (!catalog) return;

  const filter = catalog.querySelector('[data-catalog-city]');
  if (filter) {
    const trigger = filter.querySelector('.salon-city-trigger');
    const label = trigger.querySelector('[data-city-label]');
    const popup = filter.querySelector('.salon-city-popup');
    const options = new Map(Array.from(popup.querySelectorAll('[data-city-option]'),
      option => [option.dataset.cityOption, option]));
    const cards = catalog.querySelectorAll('[data-catalog-city-code]');
    const mapLink = catalog.querySelector('[data-catalog-map-link]');
    const mapUrl = new URL(mapLink.href);
    const pageUrl = new URL(location.href);
    const initialOption = options.get(pageUrl.searchParams.get('city')) ?? options.get('');
    if (initialOption.matches('a')) {
      location.replace(initialOption.href);
      return;
    }

    function setOpen(open) {
      popup.hidden = !open;
      trigger.setAttribute('aria-expanded', String(open));
    }

    function updateCity(option) {
      const city = option.dataset.cityOption;
      popup.querySelector('[aria-current]')?.removeAttribute('aria-current');
      option.setAttribute('aria-current', 'true');
      label.textContent = option.textContent;
      for (const card of cards) card.hidden = Boolean(city && card.dataset.catalogCityCode !== city);
      for (const url of [pageUrl, mapUrl]) {
        if (city) url.searchParams.set('city', city);
        else url.searchParams.delete('city');
      }
      history.replaceState(null, '', pageUrl);
      mapLink.href = mapUrl;
    }

    filter.addEventListener('pointerenter', event => {
      if (event.pointerType === 'mouse') setOpen(true);
    });
    filter.addEventListener('pointerleave', event => {
      if (event.pointerType === 'mouse' && !popup.contains(document.activeElement)) setOpen(false);
    });
    trigger.addEventListener('click', event => {
      if (event.pointerType !== 'mouse') setOpen(popup.hidden);
    });
    popup.addEventListener('click', event => {
      const choice = event.target.closest('[data-city-option]');
      if (!choice) return;
      setOpen(false);
      if (choice.matches('button')) {
        updateCity(choice);
        trigger.focus();
      }
    });
    document.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || popup.hidden) return;
      event.preventDefault();
      setOpen(false);
      if (filter.contains(document.activeElement)) trigger.focus();
    });
    filter.addEventListener('focusout', event => {
      if (!filter.contains(event.relatedTarget)) setOpen(false);
    });
    document.addEventListener('pointerdown', event => {
      if (!filter.contains(event.target)) setOpen(false);
    });

    updateCity(initialOption);
    trigger.disabled = false;
    return;
  }

  const map = catalog.querySelector('[data-map-city]');
  if (!map || !window.L?.markerClusterGroup) return;

  const list = catalog.querySelector('[data-region-directory]');
  const listLink = catalog.querySelector('[data-region-list]');
  const mapLink = catalog.querySelector('[data-region-map]');
  const params = new URLSearchParams(location.search);
  const showingMap = params.get('view') === 'map';
  mapLink.href = '?view=map';
  for (const link of list.querySelectorAll('a[href*="?salon="]')) {
    const salon = new URL(link.href).searchParams.get('salon');
    link.href = '?' + new URLSearchParams({ view: 'map', salon });
  }

  list.hidden = showingMap;
  map.hidden = !showingMap;
  if (showingMap) {
    listLink.removeAttribute('aria-current');
    listLink.classList.replace('btn--black', 'btn--grey');
    mapLink.setAttribute('aria-current', 'true');
    mapLink.classList.replace('btn--grey', 'btn--black');
  }
})();
