"""Render the review portfolio from the source facts and gallery inventory."""

import csv
from html import escape
import json
from pathlib import Path


PRIMARY_FILTERS = (
    ('city', 'Город', 'Все города'),
    ('products', 'Изделия', 'Все изделия'),
    ('complex', 'Тип проекта', 'Все проекты'),
)
MORE_FILTERS = (
    ('object', 'Тип недвижимости', 'Все типы'),
    ('style', 'Стиль', 'Все стили'),
    ('materials', 'Материалы', 'Все материалы'),
    ('models', 'Модель мебели', 'Все модели'),
)


def render_filter(projects, field, label, all_label):
    values = sorted({value for project in projects for value in project[field].split('|') if value},
                    key=str.casefold)
    if not values:
        return ''
    options = ''.join(f'<option>{escape(value)}</option>' for value in values)
    return (f'<label>{label}<select class="form-select" data-project-filter="{field}">'
            f'<option value="">{all_label}</option>{options}</select></label>')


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
    data = ' '.join(f'data-project-{field}="{escape(project[field])}"'
                    for field in ('id', 'date', 'order', 'city', 'products', 'complex',
                                  'object', 'style', 'materials', 'models'))
    city = ' · ' + escape(project['city']) if project['city'] else ''
    designer = f'<p class="project-card-designer">Дизайн: {escape(project["designer"])}</p>' if project['designer'] else ''
    products = escape(', '.join(project['products'].lower().split('|')))
    products = products[:1].upper() + products[1:]
    gallery = render_gallery(project, 'eager' if int(project['order']) < 4 else 'lazy')
    return f'''    <article class="mb-25 mb-lg-75 col-lg-3 project-card" {data}>
        {gallery}
        <div class="project-card-copy">
            <p class="project-card-number">Проект {project_id}{city}</p>
            <h2 class="project-card-title"><a href="{url}">{title}</a></h2>
            <p class="project-card-products">{products}</p>
            {designer}
        </div>
    </article>'''


def read_projects():
    facts = Path(__file__).resolve().parents[1] / 'docs-meta' / 'realizedprojects-facts.tsv'
    with facts.open(encoding='utf-8', newline='') as source:
        return sorted(csv.DictReader(source, delimiter='\t'), key=lambda row: int(row['order']))


def render_catalog(projects):
    primary = '\n'.join(render_filter(projects, *field) for field in PRIMARY_FILTERS)
    additional = '\n'.join(render_filter(projects, *field) for field in MORE_FILTERS).strip()
    more = f'''<details class="project-more-filters"><summary>Еще фильтры</summary>
            <div class="preview-filters">{additional}</div>
        </details>''' if additional else ''
    cards = '\n'.join(render_card(project) for project in projects)
    return f'''<div class="container-xl project-catalog-controls" data-project-controls hidden>
    <div class="preview-filters project-primary-filters">
        {primary}
        <label>Сортировка<select class="form-select" data-project-sort>
            <option value="popular">По популярности</option>
            <option value="date">Сначала новые</option>
        </select></label>
    </div>
    {more}
    <div class="project-filter-status">
        <p data-project-count role="status">Найдено: {len(projects)} из {len(projects)}</p>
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
