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

  function refreshProjects() {
    const ordered = sort.value === 'date'
      ? [...cards].sort((first, second) => second.dataset.projectDate.localeCompare(first.dataset.projectDate))
      : cards;
    let visible = 0;
    for (const card of ordered) {
      card.hidden = !filters.every(filter => !filter.value ||
        card.getAttribute('data-project-' + filter.dataset.projectFilter).split('|').includes(filter.value));
      if (!card.hidden) visible += 1;
      row.append(card);
    }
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

const galleryLinks = [...document.querySelectorAll('[data-project-gallery]')];
if (galleryLinks.length) {
  const gallery = document.createElement('dialog');
  gallery.className = 'preview-gallery';
  gallery.innerHTML = `<form method="dialog"><button class="preview-gallery-close" aria-label="Закрыть">×</button></form>
    <button class="preview-gallery-prev" type="button" aria-label="Предыдущее фото">‹</button>
    <figure><img alt=""><figcaption><a></a><span></span></figcaption></figure>
    <button class="preview-gallery-next" type="button" aria-label="Следующее фото">›</button>`;
  document.body.append(gallery);
  let current = 0;
  let images = [];
  let activeLink;
  const image = gallery.querySelector('img');
  const project = gallery.querySelector('figcaption a');
  const position = gallery.querySelector('figcaption span');
  const show = index => {
    current = (index + images.length) % images.length;
    image.src = images[current];
    image.alt = current === 0 ? activeLink.querySelector('img').alt :
      'Проект ' + activeLink.dataset.projectId + ', фото ' + (current + 1);
    position.textContent = (current + 1) + ' / ' + images.length;
  };
  gallery.querySelector('.preview-gallery-prev').addEventListener('click', () => show(current - 1));
  gallery.querySelector('.preview-gallery-next').addEventListener('click', () => show(current + 1));
  gallery.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') show(current - 1);
    if (event.key === 'ArrowRight') show(current + 1);
  });
  gallery.addEventListener('click', event => { if (event.target === gallery) gallery.close(); });
  for (const link of galleryLinks) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      images = JSON.parse(link.dataset.projectGallery);
      if (!images.length) return;
      event.preventDefault();
      activeLink = link;
      project.textContent = link.dataset.projectName;
      project.href = link.dataset.projectLink;
      gallery.showModal();
      show(0);
    });
  }
}
