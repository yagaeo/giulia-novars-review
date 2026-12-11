"""Render the salon directory from the same data used by the interactive maps."""

from collections import defaultdict
from html import escape
import json
from posixpath import relpath
import re
from urllib.parse import urlencode

ORIGIN = 'https://giulianovars.ru'
BRAND = {'@type': 'Brand', '@id': ORIGIN + '/#brand', 'name': 'Giulia Novars'}
MOSCOW = 'moskva'
DIRECTORY_ROUTES = {'/shops/', '/shops/moskva/'}
DOM_ROUTE = '/shops/salon/moskva-dom/'


def map_url(salon):
    return '/map/?' + urlencode({'salon': salon['slug']})


def directions_url(salon):
    latitude, longitude = salon['coordinates']
    return 'https://yandex.ru/maps/?' + urlencode({
        'rtext': f'~{latitude},{longitude}', 'mode': 'routes', 'rtt': 'auto',
    })


def telephone(phone):
    return re.sub(r'[^+\d]', '', phone)


def links(entries):
    return '\n'.join(
        f'<a class="link link--black_border" href="{escape(url)}">{escape(label)}</a>'
        for label, url in entries
    )


def phones(salon):
    return '<br>'.join(
        f'<a href="tel:{telephone(phone)}">{escape(phone)}</a>' for phone in salon['phones']
    )


def hours(salon):
    return '<br>'.join(escape(hour) for hour in salon['hours'])


def photo(salon, *, eager=False):
    if 'photo' not in salon:
        return ''
    loading = 'eager' if eager else 'lazy'
    alt = salon.get('photoAlt', f'{salon["name"]}. Фото салона')
    return (
        f'<img src="{escape(salon["photo"])}" alt="{escape(alt)}" '
        f'loading="{loading}" decoding="async">'
    )


def card(salon, *, regional):
    title_tag = 'h3' if regional else 'h4'
    marker = map_url(salon)
    actions = [('Подробнее о салоне', salon['source']), ('Показать на карте', marker)]
    if regional:
        actions.append(('Построить маршрут', directions_url(salon)))
    profiles = links(salon.get('profiles', {}).items()) if regional else ''
    profile_block = f'<div class="salon-links">{profiles}</div>' if profiles else ''
    picture = photo(salon)
    return f'''<article class="salon-card" id="salon-{escape(salon['slug'])}">
  {picture if regional else ''}
  <{title_tag} class="text-h5">{escape(salon['name'])}</{title_tag}>
  <address>{escape(salon['address'])}</address>
  <p class="salon-card-phones">{phones(salon)}</p>
  <p class="salon-card-hours">{hours(salon)}</p>
  <div class="salon-links">{links(actions)}</div>
  {profile_block}
  {'' if regional else picture}
</article>'''


def store_id(salon):
    return salon['source'] + '#salon'


def schema(salon, route):
    latitude, longitude = salon['coordinates']
    store = {
        '@type': 'FurnitureStore',
        '@id': store_id(salon),
        'name': salon['name'],
        'url': salon['source'],
        'address': {
            '@type': 'PostalAddress',
            'addressLocality': salon['city'],
            'streetAddress': salon['address'].removeprefix(salon['city'] + ', '),
            'addressCountry': 'RU',
        },
        'geo': {'@type': 'GeoCoordinates', 'latitude': latitude, 'longitude': longitude},
        'telephone': [telephone(phone) for phone in salon['phones']],
        'brand': BRAND,
    }
    if 'photo' in salon:
        image = salon['photo']
        store['image'] = relpath(image, route) if image.startswith('/assets/') else image
    return store


def json_ld(*entities):
    data = json.dumps({'@context': 'https://schema.org', '@graph': entities},
                      ensure_ascii=False, indent=2)
    return '<script type="application/ld+json">\n' + data.replace('<', '\\u003c') + '\n</script>'


def count_label(count):
    last_two = count % 100
    last = count % 10
    noun = 'салонов'
    if not 11 <= last_two <= 14:
        if last == 1:
            noun = 'салон'
        elif 2 <= last <= 4:
            noun = 'салона'
    return f'{count} {noun}'


def render_directory(markup, route, salons):
    regional = route != '/shops/'
    groups = defaultdict(list)
    for salon in salons:
        if not regional or salon['cityCode'] == MOSCOW:
            groups[salon['cityCode']].append(salon)
    cities = sorted(groups, key=lambda city: groups[city][0]['city'].casefold())
    cards = []
    ordered = []
    for city in cities:
        members = groups[city]
        label = escape(members[0]['city'])
        grid = '\n'.join(card(salon, regional=regional) for salon in members)
        if regional or len(members) > 1:
            grid = '<div class="salon-directory">\n' + grid + '\n</div>'
        if not regional:
            heading = f'<a class="link link--black_border" href="/shops/moskva/">{label}</a>' if city == MOSCOW else label
            group_class = 'salon-group salon-group--multiple' if len(members) > 1 else 'salon-group'
            grid = (f'<section class="{group_class}" data-catalog-group="{escape(city)}" aria-labelledby="city-{escape(city)}">\n'
                    f'<h3 id="city-{escape(city)}" class="text-h4">{heading}</h3>\n{grid}\n</section>')
        cards.append(grid)
        ordered.extend(members)
    organization = {'@type': 'Organization', '@id': ORIGIN + '/#organization',
                    'name': 'Giulia Novars', 'url': ORIGIN + '/', 'brand': {'@id': BRAND['@id']}}
    item_list = {
        '@type': 'ItemList',
        'url': ORIGIN + route,
        'numberOfItems': len(ordered),
        'itemListElement': [
            {'@type': 'ListItem', 'position': position, 'item': {'@id': store_id(salon)}}
            for position, salon in enumerate(ordered, 1)
        ],
    }
    options = '\n'.join(
        f'<option value="{escape(city)}">{escape(groups[city][0]["city"])}</option>' for city in cities
    )
    directory = '\n'.join(cards)
    if not regional:
        directory = '<div class="salon-groups">\n' + directory + '\n</div>'
    return (markup.replace('<!-- salon-directory -->', directory)
            .replace('<!-- salon-city-options -->', options)
            .replace('<!-- moscow-count -->', count_label(len(ordered)))
            .replace('</main>', json_ld(organization, item_list, *(schema(salon, route) for salon in ordered))
                     + '\n</main>', 1))


def render_dom(markup, salon):
    profiles = salon.get('profiles', {})
    dealer = 'https://' + salon['websites'][0] + '/'
    contact_links = [('Показать на карте', map_url(salon)), ('Построить маршрут', directions_url(salon))]
    website_links = [('Сайт салона', dealer), *profiles.items()]
    email = salon['emails'][0]
    contact = f'''{photo(salon, eager=True)}
<div>
  <h2 class="text-h3">Адрес и контакты</h2>
  <address>{escape(salon["address"])}</address>
  <dl>
    <dt>Режим работы</dt><dd>{hours(salon)}</dd>
    <dt>Телефон</dt><dd>{phones(salon)}</dd>
    <dt>Электронная почта</dt><dd><a href="mailto:{escape(email)}">{escape(email)}</a></dd>
  </dl>
  <div class="salon-links">{links(contact_links)}</div>
  <div class="salon-links mt-15">{links(website_links)}</div>
  <div class="mt-15"><a href="#consultation" class="btn btn--black btn--sm">Записаться на консультацию</a></div>
</div>'''
    entity = schema(salon, DOM_ROUTE)
    entity['email'] = email
    entity['sameAs'] = [dealer, *profiles.values()]
    if match := re.fullmatch(r'ежедневно:\s*(\d{2}:\d{2})-(\d{2}:\d{2})', salon['hours'][0]):
        entity['openingHoursSpecification'] = {
            '@type': 'OpeningHoursSpecification',
            'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
            'opens': match[1],
            'closes': match[2],
        }
    return (markup.replace('<!-- salon-contact -->', contact)
            .replace('</main>', json_ld(entity) + '\n</main>', 1))
