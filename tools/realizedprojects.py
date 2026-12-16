"""Render the review portfolio from the source facts and gallery inventory."""

from collections import Counter
import csv
from html import escape
import json
from pathlib import Path


PROJECT_FILTERS = (
    ('city', 'Город', 'Все города'),
    ('style', 'Стиль', 'Все стили'),
    ('models', 'Модели', 'Все модели'),
    ('complex', 'Комплексные проекты', 'Все проекты'),
    ('products', 'Изделия', 'Все изделия'),
    ('object', 'Тип недвижимости', 'Все типы'),
    ('materials', 'Материалы', 'Все материалы'),
)
METADATA = Path(__file__).resolve().parents[1] / 'docs-meta'


def normalize_object(value):
    """Use one house category while preserving the original source facts."""
    return 'Дом' if value == 'Загородный дом' else value


# Keep the header order for product categories represented in the portfolio.
PRODUCT_CATEGORIES = (
    'Современные кухни', 'Классические кухни', 'Кухня Outdoor',
    'Гардеробы', 'Гостиные', 'Стеновые панели', 'Двери',
)
PRODUCT_ALIASES = {
    'Гардеробные': 'Гардеробы',
    'Гостиная': 'Гостиные',
    'Межкомнатные двери': 'Двери',
}
KITCHEN_MODELS = {
    'Современные кухни': {
        'Nika', 'Ceramic', 'Maria', 'Asher', 'Ritz', 'Kant', 'Industrial', 'Loft',
        'Synthesis', 'Vitrum', 'L01', 'Maria Lucido', 'Maria Vega', 'Brio 2', 'Brio',
    },
    'Классические кухни': {'Petra', 'Nicole', 'Anna', 'Elisaveta', 'Elisaveta light'},
    'Кухня Outdoor': {'Outdoor', 'Кухня Outdoor'},
}


def product_categories(project):
    """Keep the original item list for captions, classify only the filter data."""
    categories = {PRODUCT_ALIASES.get(item, item) for item in project['products'].split('|')}
    if 'Кухня' in categories:
        # Interior style can differ from the kitchen collection (project 289).
        models = set(project['models'].split('|'))
        categories.update(name for name, group in KITCHEN_MODELS.items() if models & group)
    return '|'.join(category for category in PRODUCT_CATEGORIES if category in categories)


def filter_value(project, field):
    return product_categories(project) if field == 'products' else project[field]


def render_filter(projects, frequencies, field, label, all_label):
    counts = Counter(value for project in projects
                     for value in set(filter_value(project, field).split('|')) if value)
    if field == 'products':
        values = [category for category in PRODUCT_CATEGORIES if category in counts]
    else:
        values = sorted(counts, key=lambda value: (
            -max(counts[value], frequencies.get(field, {}).get(value, 0)),
            value.casefold(),
        ))
    if not values:
        return ''
    options = '\n'.join(
        f'<label class="project-filter-option"><input type="radio" name="project-filter-{field}" '
        f'value="{escape(value)}"{" checked" if not value else ""}><span>{escape(option)}</span></label>'
        for value, option in [('', all_label), *((value, 'Загородный дом' if field == 'object' and value == 'Дом' else value) for value in values)]
    )
    return f'''<details class="project-filter" data-project-filter="{field}">
        <summary>{label}</summary>
        <div class="project-filter-options" role="group" aria-label="{label}">
            {options}
        </div>
    </details>'''


def render_gallery(project, loading='lazy'):
    project_id = escape(project['id'])
    url = escape(project['source_url'])
    photos = json.loads(project['photos'])
    slides = []
    for index, photo in enumerate(photos):
        first = index == 0
        alt = escape(project['photo_alt']) if first else f'Проект {project_id}, фото {index + 1}'
        source = 'src' if first else 'data-src'
        priority = loading if first else 'lazy'
        tabindex = '' if first else ' tabindex="-1"'
        slides.append(f'''<swiper-slide>
            <a class="project-item preview-project-photo" href="{url}"{tabindex}>
                <img {source}="{escape(photo)}" alt="{alt}" loading="{priority}" decoding="async" width="478" height="478">
            </a>
        </swiper-slide>''')
    controls = ''
    options = ''
    if len(photos) > 1:
        options = ' loop="true" pagination="true" pagination-clickable="true" space-between="20"'
        controls = '''<button class="project-gallery-arrow project-gallery-prev" type="button" data-project-slide="prev"
            aria-label="Предыдущее фото"></button>
        <button class="project-gallery-arrow project-gallery-next" type="button" data-project-slide="next"
            aria-label="Следующее фото"></button>'''
    return f'''<div class="project-card-carousel" data-project-slider>
        <swiper-container{options}>
            {"".join(slides)}
        </swiper-container>
        {controls}
    </div>'''


def render_card(project):
    project_id = escape(project['id'])
    title = escape(project['title'])
    url = escape(project['source_url'])
    data = ' '.join(f'data-project-{field}="{escape(filter_value(project, field))}"'
                    for field in ('id', 'date', 'order', 'city', 'products', 'complex',
                                  'object', 'style', 'materials', 'models'))
    city = ' · ' + escape(project['city']) if project['city'] else ''
    designer = f'<p class="project-card-designer">Дизайн: {escape(project["designer"])}</p>' if project['designer'] else ''
    products = escape(', '.join(project['products'].lower().split('|')))
    products = products[:1].upper() + products[1:]
    gallery = render_gallery(project, 'eager' if int(project['order']) < 4 else 'lazy')
    return f'''    <article class="mb-25 mb-lg-75 col-lg-4 project-card" {data}>
        {gallery}
        <div class="project-card-copy">
            <p class="project-card-number">Проект {project_id}{city}</p>
            <h2 class="project-card-title"><a href="{url}">{title}</a></h2>
            <p class="project-card-products">{products}</p>
            {designer}
        </div>
    </article>'''


def read_projects():
    facts = METADATA / 'realizedprojects-facts.tsv'
    with facts.open(encoding='utf-8', newline='') as source:
        projects = list(csv.DictReader(source, delimiter='\t'))
    for project in projects:
        project['object'] = '|'.join(dict.fromkeys(
            normalize_object(value) for value in project['object'].split('|')
        ))
    return sorted(projects, key=lambda row: int(row['order']))


def render_catalog(projects):
    frequency_file = METADATA / 'realizedprojects-frequencies.json'
    frequencies = json.loads(frequency_file.read_text(encoding='utf-8'))['counts']
    object_counts = Counter()
    for value, count in frequencies.get('object', {}).items():
        object_counts[normalize_object(value)] += count
    frequencies['object'] = object_counts
    filters = '\n'.join(render_filter(projects, frequencies, *field) for field in PROJECT_FILTERS)
    cards = '\n'.join(render_card(project) for project in projects)
    return f'''<div class="container-xl project-catalog-controls" data-project-controls hidden>
    <div class="project-filter-bar">
        {filters}
        <details class="project-filter project-sort">
            <summary>Сортировка: <span data-project-sort-label>По популярности</span></summary>
            <div class="project-filter-options" role="group" aria-label="Сортировка">
                <label class="project-filter-option"><input type="radio" name="project-sort" value="popular" checked><span>По популярности</span></label>
                <label class="project-filter-option"><input type="radio" name="project-sort" value="date"><span>Сначала новые</span></label>
            </div>
        </details>
    </div>
    <div class="project-filter-actions" hidden>
        <button type="button" class="project-reset" data-project-reset>Сбросить фильтры</button>
    </div>
</div>
<div class="container-xl mb-75 mb-lg-15 list-projects-container">
    <div class="row">
{cards}
    </div>
    <p data-project-empty hidden>По этим параметрам проектов нет. Измени или сбрось фильтры.</p>
</div>'''


def render_related(projects, project_ids):
    by_id = {project['id']: project for project in projects}
    cards = []
    for project_id in project_ids:
        project = by_id[project_id]
        title = escape(project['title'])
        url = escape(project['source_url'])
        cards.append(f'''<article class="mb-25 col-lg-4">
            {render_gallery(project)}
            <h3 class="project-related-name"><a class="project-related-link" href="{url}">Проект {project_id}. {title}</a></h3>
        </article>''')
    return '\n'.join(cards)
