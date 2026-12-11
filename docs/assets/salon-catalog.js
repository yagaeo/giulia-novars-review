(() => {
  const catalog = document.querySelector('[data-salon-catalog]');
  if (!catalog) return;

  const filter = catalog.querySelector('[data-catalog-city]');
  if (filter) {
    const groups = [...catalog.querySelectorAll('[data-catalog-group]')];
    const mapLink = catalog.querySelector('[data-catalog-map-link]');
    const mapUrl = new URL(mapLink.href);
    const pageUrl = new URL(location.href);
    const initialCity = pageUrl.searchParams.get('city');
    filter.value = [...filter.options].some(option => option.value === initialCity) ? initialCity : '';

    const cityPage = () => filter.selectedOptions[0]?.dataset.catalogCityPage;
    const initialCityPage = cityPage();
    if (initialCityPage) {
      location.replace(new URL(initialCityPage, pageUrl));
      return;
    }

    function updateCity() {
      const city = filter.value;
      for (const group of groups) group.hidden = Boolean(city && group.dataset.catalogGroup !== city);
      for (const url of [pageUrl, mapUrl]) {
        if (city) url.searchParams.set('city', city);
        else url.searchParams.delete('city');
      }
      history.replaceState(null, '', pageUrl);
      mapLink.href = mapUrl;
    }

    filter.disabled = false;
    filter.addEventListener('change', () => {
      const target = cityPage();
      if (target) {
        filter.value = pageUrl.searchParams.get('city') || '';
        location.assign(new URL(target, pageUrl));
        return;
      }
      updateCity();
    });
    updateCity();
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
