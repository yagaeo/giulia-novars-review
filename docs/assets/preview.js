const page = document.querySelector('#page');
const header = document.querySelector('#page-header');
const navigation = document.querySelector('#page-nav');
const menuButtons = [...document.querySelectorAll('[data-action="open-nav"]')];
let activeAside = null;

const headerTopBuffer = 80;
const headerRevealScrollEvents = 10;
const getHeaderFixedThreshold = () => 2 * (header.getBoundingClientRect().height + headerTopBuffer);
let headerFixedThreshold = 0;
let previousHeaderScroll = window.scrollY;
let upwardHeaderEvents = 0;

function updateHeaderPosition(scrollY) {
  const fixed = scrollY > headerFixedThreshold;
  header.classList.toggle('fixed', fixed);
  page?.classList.toggle('fixed', fixed);

  if (fixed) {
    for (const submenu of header.querySelectorAll('.main-menu-holder.active')) {
      submenu.classList.remove('active');
    }
  } else {
    header.classList.remove('show', 'hide');
  }
}

if (header) {
  headerFixedThreshold = getHeaderFixedThreshold();
  updateHeaderPosition(previousHeaderScroll);
  document.fonts.ready.then(() => {
    // Font loading can change how the desktop navigation wraps.
    headerFixedThreshold = getHeaderFixedThreshold();
    if (!navigation?.classList.contains('show')) updateHeaderPosition(window.scrollY);
  });

  window.addEventListener('scroll', () => {
    if (navigation?.classList.contains('show')) return;

    const scrollY = window.scrollY;
    updateHeaderPosition(scrollY);

    if (scrollY > previousHeaderScroll) {
      upwardHeaderEvents = 0;
    } else {
      upwardHeaderEvents = Math.min(upwardHeaderEvents + 1, headerRevealScrollEvents);
    }

    if (upwardHeaderEvents === headerRevealScrollEvents) {
      header.classList.add('show');
      header.classList.remove('hide');
    } else if (header.classList.contains('show')) {
      header.classList.remove('show');
      header.classList.add('hide');
    }

    previousHeaderScroll = Math.max(0, scrollY);
  }, { passive: true });
}

function toggleNavigation(open) {
  if (!navigation || navigation.classList.contains('show') === open) return;

  upwardHeaderEvents = 0;
  previousHeaderScroll = window.scrollY;
  navigation.classList.toggle('show', open);
  document.body.classList.toggle('preview-menu-open', open);
  header?.classList.toggle('open-menu', open);
  page?.classList.toggle('show-nav', open);
  for (const button of menuButtons) {
    button.setAttribute('aria-expanded', String(open));
    button.setAttribute('aria-label', open ? 'Закрыть меню' : 'Меню');
    const label = open ? button.dataset.closetitle : button.dataset.opentitle;
    if (label) button.innerHTML = label;
  }
}

for (const button of menuButtons) {
  button.addEventListener('click', event => {
    event.preventDefault();
    toggleNavigation(button.getAttribute('aria-expanded') !== 'true');
  });
}
navigation?.addEventListener('click', event => {
  if (event.target.closest('a[href]:not([href="#"])')) toggleNavigation(false);
});
for (const heading of navigation?.querySelectorAll('.expand-item-heading') ?? []) {
  heading.tabIndex = 0;
  heading.setAttribute('role','button');
  heading.setAttribute('aria-expanded','false');
  heading.addEventListener('click', () => {
    const open = heading.parentElement.classList.toggle('preview-expanded');
    heading.setAttribute('aria-expanded',String(open));
  });
  heading.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      heading.click();
    }
  });
}
document.addEventListener('click', event => {
  if (!event.composedPath().some(node => node instanceof HTMLElement && node.matches('header'))) toggleNavigation(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    toggleNavigation(false);
    activeAside?.classList.remove('show');
    activeAside = null;
  }
});

for (const trigger of document.querySelectorAll('[data-aside-form]')) {
  trigger.addEventListener('click', event => {
    event.preventDefault();
    activeAside = document.querySelector(trigger.dataset.asideForm + ' .page-aside');
    activeAside?.classList.add('show');
    activeAside?.querySelector('input, button')?.focus();
  });
}
for (const close of document.querySelectorAll('.page-aside-close')) {
  close.tabIndex = 0;
  close.setAttribute('role', 'button');
  close.setAttribute('aria-label', 'Закрыть форму');
  close.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') close.click();
  });
  close.addEventListener('click', () => {
    close.closest('.page-aside').classList.remove('show');
    activeAside = null;
  });
}
document.addEventListener('submit', event => {
  if (!event.target.matches('[data-demo]')) return;
  event.preventDefault();
  const status = event.target.querySelector('[role="status"]');
  if (status) status.textContent = 'Предпросмотр формы. Данные не отправлены.';
});

const topButton = document.querySelector('#page-top');
topButton?.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
window.addEventListener('scroll', () => topButton?.classList.toggle('show', window.scrollY > 650), { passive: true });

for (const video of document.querySelectorAll('video')) {
  video.muted = true;
  if (video.autoplay) video.play().catch(() => {});
}

const salonSelect = document.querySelector('[data-salon-city]');
salonSelect?.addEventListener('change', () => {
  let count = 0;
  for (const salon of document.querySelectorAll('[data-salon-code]')) {
    const show = salonSelect.value ? salon.dataset.salonCode === salonSelect.value : salon.hasAttribute('data-salon-start');
    salon.hidden = !show;
    if (show) count += 1;
  }
  document.querySelector('[data-salon-empty]').hidden = count > 0;
});

const catalogControls = document.querySelector('[data-project-controls]');
if (catalogControls) {
  const cards = [...document.querySelectorAll('[data-project-order]')];
  const filterBar = catalogControls.querySelector('.project-filter-bar');
  const menus = [...filterBar.querySelectorAll('details')];
  const filters = [...catalogControls.querySelectorAll('[data-project-filter]')];
  const sortLabel = catalogControls.querySelector('[data-project-sort-label]');
  const reset = catalogControls.querySelector('[data-project-reset]');
  const empty = document.querySelector('[data-project-empty]');
  const row = cards[0].parentElement;
  const projectValues = new Map(cards.map(card => [
    card,
    Object.fromEntries(filters.map(({ dataset: { projectFilter: field } }) => [
      field, card.getAttribute('data-project-' + field).split('|'),
    ])),
  ]));

  let currentSort = 'popular';

  function closeMenus(except) {
    for (const menu of menus) {
      if (menu !== except) menu.open = false;
    }
  }

  for (const menu of menus) {
    menu.addEventListener('pointerenter', event => {
      if (event.pointerType !== 'mouse') return;
      closeMenus(menu);
      menu.open = true;
    });
    menu.addEventListener('pointerleave', event => {
      if (event.pointerType === 'mouse' && !menu.querySelector(':focus-visible')) menu.open = false;
    });
    menu.addEventListener('toggle', () => {
      if (menu.open) closeMenus(menu);
    });
    menu.querySelector('summary').addEventListener('click', event => {
      if (event.pointerType === 'mouse' && menu.open && menu.matches(':hover')) event.preventDefault();
    });
  }
  filterBar.addEventListener('focusout', event => {
    const menu = event.target.closest('details');
    if (menu && !menu.contains(event.relatedTarget) && !menu.matches(':hover')) menu.open = false;
  });
  document.addEventListener('click', event => {
    if (!filterBar.contains(event.target)) closeMenus();
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.defaultPrevented) return;
    const menu = menus.find(item => item.open);
    if (!menu) return;
    if (menu.contains(document.activeElement)) menu.querySelector('summary').focus();
    closeMenus();
  });

  function refreshProjects() {
    const activeFilters = [];
    for (const filter of filters) {
      const { value } = filter.querySelector('input:checked');
      filter.toggleAttribute('data-selected', Boolean(value));
      if (value) activeFilters.push([filter.dataset.projectFilter, value]);
    }

    for (const filter of filters) {
      const field = filter.dataset.projectFilter;
      const otherFilters = activeFilters.filter(([activeField]) => activeField !== field);
      const available = new Set();
      for (const values of projectValues.values()) {
        if (otherFilters.every(([key, value]) => values[key].includes(value))) {
          for (const value of values[field]) available.add(value);
        }
      }
      for (const input of filter.querySelectorAll('input')) {
        input.disabled = Boolean(input.value) && !available.has(input.value);
      }
    }

    const sort = catalogControls.querySelector('[name="project-sort"]:checked');
    const ordered = sort.value === 'date'
      ? [...cards].sort((first, second) => second.dataset.projectDate.localeCompare(first.dataset.projectDate))
      : cards;
    let hasMatches = false;
    for (const card of ordered) {
      card.hidden = !activeFilters.every(([field, value]) => projectValues.get(card)[field].includes(value));
      if (!card.hidden) hasMatches = true;
      if (sort.value !== currentSort) row.append(card);
    }
    currentSort = sort.value;
    sortLabel.textContent = sort.nextElementSibling.textContent;
    empty.hidden = hasMatches;
    reset.parentElement.hidden = activeFilters.length === 0;
  }

  catalogControls.addEventListener('change', event => {
    refreshProjects();
    if (!event.target.matches(':focus-visible')) {
      event.target.closest('details').querySelector('summary').focus();
      closeMenus();
    }
  });
  reset.addEventListener('click', () => {
    for (const input of filterBar.querySelectorAll('[data-project-filter] input[value=""]')) input.checked = true;
    refreshProjects();
    menus[0]?.querySelector('summary').focus();
  });
  catalogControls.hidden = false;
  refreshProjects();
}

for (const gallery of document.querySelectorAll('[data-project-slider]')) {
  const carousel = gallery.querySelector('swiper-container');
  function showCurrentPhoto() {
    const swiper = carousel.swiper;
    if (!swiper?.initialized) return;
    const activeSlide = swiper.slides[swiper.activeIndex];
    for (const slide of swiper.slides) {
      slide.querySelector('a').tabIndex = slide === activeSlide ? 0 : -1;
    }
    const photo = activeSlide?.querySelector('img[data-src]');
    if (photo) {
      photo.src = photo.dataset.src;
      photo.removeAttribute('data-src');
    }
  }

  carousel.addEventListener('swiperslidechange', showCurrentPhoto);
  carousel.addEventListener('swiperinit', showCurrentPhoto);
  showCurrentPhoto();

  function move(direction) {
    const swiper = carousel.swiper;
    if (direction === 'prev') swiper?.slidePrev();
    else swiper?.slideNext();
  }

  for (const button of gallery.querySelectorAll('[data-project-slide]')) {
    button.addEventListener('click', () => move(button.dataset.projectSlide));
  }
  gallery.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    if (!carousel.swiper?.initialized) return;
    event.preventDefault();
    move(event.key === 'ArrowLeft' ? 'prev' : 'next');
  });
}
