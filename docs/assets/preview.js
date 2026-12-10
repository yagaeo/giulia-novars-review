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
  const filters = [...catalogControls.querySelectorAll('[data-project-filter]')];
  const sort = catalogControls.querySelector('[data-project-sort]');
  const total = catalogControls.querySelector('[data-project-count]');
  const empty = document.querySelector('[data-project-empty]');
  const row = cards[0].parentElement;

  let currentSort = 'popular';

  function refreshProjects() {
    const ordered = sort.value === 'date'
      ? [...cards].sort((first, second) => second.dataset.projectDate.localeCompare(first.dataset.projectDate))
      : cards;
    let visible = 0;
    for (const card of ordered) {
      card.hidden = !filters.every(filter => !filter.value ||
        card.getAttribute('data-project-' + filter.dataset.projectFilter).split('|').includes(filter.value));
      if (!card.hidden) visible += 1;
      if (sort.value !== currentSort) row.append(card);
    }
    currentSort = sort.value;
    total.textContent = 'Найдено: ' + visible + ' из ' + cards.length;
    empty.hidden = visible > 0;
  }

  catalogControls.addEventListener('change', refreshProjects);
  catalogControls.querySelector('[data-project-reset]').addEventListener('click', () => {
    for (const filter of filters) filter.value = '';
    refreshProjects();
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
