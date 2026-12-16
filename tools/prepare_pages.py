"""Build the Pages folder and store the publisher's public assets alongside it."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
from time import monotonic
from html import escape, unescape
from urllib.parse import urljoin, urlsplit, urlunsplit

from realizedprojects import read_projects, render_catalog, render_related
from salons import DIRECTORY_ROUTES, DOM_ROUTE, render_directory, render_dom

ORIGIN = 'https://giulianovars.ru'
FRAGMENT = '<!-- preview-content -->'
HOME_CONTACT = '<!-- preview-home-contact -->'
CONTACT_PART = re.compile(r'<!-- preview-contact-part -->\s*(.*?)\s*<!-- /preview-contact-part -->', re.DOTALL)
MAIN = re.compile(r'<main\b.*?</main>', re.DOTALL)
LINK = re.compile(r'(\b(?:href|src|poster|data-project-link)=)(["\'])(.*?)\2', re.DOTALL)
TITLE = re.compile(r'<title>.*?</title>', re.DOTALL)
BREADCRUMB = re.compile(
    r'<div class="bx-breadcrumb d-flex align-items-center" itemscope=.*?'
    r'<div style="clear:both"></div></div>',
    re.DOTALL,
)

ASSET_URL = re.compile(
    r'https://giulianovars\.ru/(?:upload|local|bitrix)/'
    r'[A-Za-z0-9_./%-]+\.(?:avif|gif|ico|jpe?g|mp4|png|svg|webm|webp|woff2?)(?=[\s"\'&<>)\\,?#]|$)',
    re.IGNORECASE,
)
FONT_SIGNATURES = {'.woff': b'wOFF', '.woff2': b'wOF2'}


def page_route(root, path):
    directory = path.parent.relative_to(root).as_posix()
    return '/' if directory == '.' else '/' + directory + '/'


def rewrite_links(markup, origin_route, target_route, routes):
    def replacement(match):
        prefix, quote, raw = match.groups()
        value = unescape(raw)
        if not value or value.startswith(('#', '?')):
            return match.group()
        absolute = urlsplit(urljoin(ORIGIN + origin_route, value))
        if absolute.scheme not in ('http', 'https') or absolute.netloc != 'giulianovars.ru':
            return match.group()
        path = absolute.path
        route = path.rstrip('/') + '/'
        if path.endswith('/index.html'):
            route = path.removesuffix('index.html')
        if route in routes or path.startswith('/assets/'):
            relative = posixpath.relpath(route if route in routes else path, target_route)
            if route in routes:
                relative += '/'
            url = urlunsplit(('', '', relative, absolute.query, absolute.fragment))
        else:
            url = absolute.geturl()
        return prefix + quote + escape(url, quote=True) + quote

    return LINK.sub(replacement, markup)


def render_pages(root):
    pages = {page_route(root, path): path for path in root.rglob('index.html')}
    routes = set(pages)
    shell_path = pages.get('/about/')
    shell = shell_path.read_text(encoding='utf-8') if shell_path else ''
    home_path = pages.get('/')
    home = home_path.read_text(encoding='utf-8') if home_path else ''
    breadcrumb_file = Path(__file__).with_name('section-breadcrumbs.json')
    breadcrumbs = json.loads(breadcrumb_file.read_text(encoding='utf-8'))
    projects = read_projects() if '/realizedprojects/' in routes else []
    salons = json.loads((root / 'map' / 'salons.json').read_text(encoding='utf-8')) if routes & (DIRECTORY_ROUTES | {DOM_ROUTE}) else []
    for route, path in pages.items():
        content = path.read_text(encoding='utf-8')
        if route in DIRECTORY_ROUTES:
            content = render_directory(content, route, salons)
        if route == DOM_ROUTE:
            content = render_dom(content, next(salon for salon in salons if salon['source'].endswith(DOM_ROUTE)))
        is_project_catalog = route == '/realizedprojects/'
        is_project_detail = route.startswith('/realizedprojects/proekt_')
        if is_project_catalog:
            content = content.replace('<!-- realizedprojects-catalog -->', render_catalog(projects), 1)
        asset_names = ()
        if is_project_catalog:
            asset_names = ('realizedprojects.css', 'preview.js')
        elif is_project_detail:
            asset_names = ('realizedprojects.css',)
        elif route in DIRECTORY_ROUTES:
            asset_names = ('salon-catalog.css', 'salon-catalog.js')
        elif route == DOM_ROUTE:
            asset_names = ('salon-catalog.css',)
        if '/assets/faq.css"' in content:
            asset_names += ('faq.css',)
        for name in asset_names:
            asset = root / 'assets' / name
            digest = sha256(asset.read_bytes()).hexdigest()[:12]
            versioned = asset.with_name(f'{asset.stem}.{digest}{asset.suffix}')
            shutil.copyfile(asset, versioned)
            content = content.replace(f'/assets/{name}"', f'/assets/{versioned.name}"')
        if is_project_detail:
            content = re.sub(r'<!-- related-projects: ([\d ]+) -->',
                             lambda match: render_related(projects, match[1].split()), content, count=1)
            if '<!-- project-request-salons -->' in content:
                options = [{'city': salon['city'], 'name': salon['name'], 'id': salon['id']}
                           for salon in salons]
                data = json.dumps(options, ensure_ascii=False).replace('<', '\\u003c')
                content = content.replace('<!-- project-request-salons -->', data, 1)
        if HOME_CONTACT in content:
            parts = CONTACT_PART.findall(home)
            if len(parts) != 2:
                raise SystemExit('The homepage contact block and its form must both be marked.')
            contact = rewrite_links('\n'.join(parts), '/', route, routes)
            content = content.replace(HOME_CONTACT, contact)
        if content.startswith(FRAGMENT):
            main = MAIN.search(content)
            title = TITLE.search(content)
            if not (main and title and MAIN.search(shell)):
                raise SystemExit(f'Preview fragment is missing a title or main element: {path}')
            page_assets = content[title.end():main.start()]
            markup = rewrite_links(shell, '/about/', route, routes)
            markup = TITLE.sub(lambda _: title.group(), markup, count=1)
            breadcrumb = rewrite_links(breadcrumbs.get(route, ''), route, route, routes)
            markup = BREADCRUMB.sub(lambda _: breadcrumb, markup, count=1)
            if 'data-map-salons' in main.group():
                markup = markup.replace("connect-src 'none'", "connect-src 'self'")
                markup = markup.replace('name="referrer" content="no-referrer"',
                                        'name="referrer" content="strict-origin-when-cross-origin"')
            markup = markup.replace('</head>', rewrite_links(page_assets, route, route, routes) + '</head>', 1)
            main_content = rewrite_links(main.group(), route, route, routes)
            content = MAIN.sub(lambda _: main_content, markup, count=1)
        else:
            content = rewrite_links(content, route, route, routes)
        path.write_text(content, encoding='utf-8')

def collect(url, folder, deadline=None):
    remaining = deadline - monotonic() if deadline is not None else 25
    if remaining < 1:
        return url, None
    path = urlsplit(url).path
    suffix = Path(path).suffix.lower()
    key = sha256(url.encode()).hexdigest()[:16] + suffix
    target = folder / key
    temp = target.with_suffix('.part')
    result = subprocess.run(
        ['curl', '--fail', '--silent', '--show-error', '--location',
         '--max-time', str(min(remaining, 25)), '--max-filesize', '50000000',
         '--output', str(temp), url],
        capture_output=True,
    )
    if result.returncode == 0 and temp.is_file():
        with temp.open('rb') as handle:
            header = handle.read(512)
        signature = FONT_SIGNATURES.get(suffix)
        if signature:
            valid = header.startswith(signature)
        else:
            valid = bool(header) and b'<!doctype html' not in header.lower() and b'<html' not in header.lower()
        if valid:
            os.replace(temp, target)
            return url, target
    temp.unlink(missing_ok=True)
    return url, None

def check_manufacture_blocks(output):
    import time, urllib.request
    logfile = open('/tmp/manufacture-chromedriver.log','w+')
    proc = subprocess.Popen(['chromedriver','--port=9515'], stdout=logfile, stderr=logfile)
    try:
        for i in range(25):
            try:
                with urllib.request.urlopen('http://127.0.0.1:9515/status',timeout=2) as res:
                    if json.load(res)['value']['ready']: break
            except Exception:
                if proc.poll() is not None: break
                time.sleep(1)
        else:
            raise RuntimeError('Chromedriver readiness timeout')
        if proc.poll() is not None:
            logfile.seek(0)
            raise RuntimeError('Chromedriver exited: '+logfile.read()[-2000:])
        def post(path, data):
            req = urllib.request.Request('http://127.0.0.1:9515/session'+path, json.dumps(data).encode(),{'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=30) as res:
                return json.load(res)['value']
        sid = '/'+post('',{'capabilities':{'alwaysMatch':{'pageLoadStrategy':'none','goog:chromeOptions':{'args':['--headless=new','--window-size=1440,1000','--disable-dev-shm-usage']}}}})['sessionId']
        post(sid+'/url',{'url':'https://giulianovars.ru/manufacture/'})
        def run(js):
            return post(sid+'/execute/sync',{'script':js,'args':[]})
        time.sleep(5)
        last = None
        stable = 0
        for step in range(45):
            state = run("""const blocks=[...document.querySelectorAll('main .page-block')];let el=blocks.at(-1); if(el)el.scrollIntoView({block:'end'});window.scrollBy(0,400);return [blocks.length,document.title,document.body?.scrollHeight]""")
            print('Manufacture scroll',state,flush=True)
            stable = stable+1 if last==state else 0
            last = state
            if stable>=7 and state[0]>2: break
            if stable>=12: break
            time.sleep(1.7)
            run('window.scrollTo(0,document.body.scrollHeight)')
            time.sleep(.5)
        rows = run("""return [...document.querySelectorAll('main .page-block')].map(b=>({title:b.querySelector('h3')?.innerText,text:b.innerText,order:b.querySelector('.row')?.className,images:[...b.querySelectorAll('img,video,source')].map(e=>[e.tagName,e.src,e.poster]),links:[...b.querySelectorAll('a')].map(e=>[e.innerText,e.href]),html:b.outerHTML}))""")
        main = run("""return {title:document.title,headers:[...document.querySelectorAll('main h1,main h2,main h3,main .text-h1,main .text-h3')].map(x=>x.innerText),child:[...document.querySelector('main').children].map(x=>[x.tagName,x.id,x.className]),text:document.querySelector('main').innerText,static:document.querySelector('#static_page')?.outerHTML}""")
        for item in rows: print('MAN_ROW',json.dumps({k:v for k,v in item.items() if k!='html'},ensure_ascii=False),flush=True)
        (output/'manufacture'/'blocks.json').write_text(json.dumps({'rows':rows,'main':main},ensure_ascii=False),encoding='utf-8')
    finally:
        proc.terminate()
        logfile.close()

def build(source, output, media_budget=420):
    if output.exists():
        raise SystemExit(f'Output already exists: {output}')
    shutil.copytree(source, output)
    if os.environ.get('GITHUB_ACTIONS'):
        try:
            check_manufacture_blocks(output)
        except Exception as error:
            print('Manufacturing page check:',error)
    render_pages(output)
    files = sorted(path for path in output.rglob('*') if path.suffix in {'.html', '.css'})
    text = {path: path.read_text(encoding='utf-8') for path in files}
    counts = Counter(url.group() for page in text.values() for url in ASSET_URL.finditer(page))
    salon_media = {
        url.group()
        for route in DIRECTORY_ROUTES | {DOM_ROUTE}
        for main in MAIN.finditer(text.get(output / route.strip('/') / 'index.html', ''))
        for url in ASSET_URL.finditer(main.group())
    }
    eager_project_image = re.compile(
        r'<img\b(?=[^>]*\bloading="eager")(?=[^>]*\bclass="[^"]*\bproject-photo\b)[^>]*>'
    )
    project_media = {
        url.group()
        for path in files if page_route(output, path).startswith('/realizedprojects/proekt_')
        for image in eager_project_image.finditer(text[path])
        for url in ASSET_URL.finditer(image.group())
    }
    priority_media = salon_media | project_media
    urls = sorted(counts, key=lambda url: (url not in priority_media, -counts[url], url))
    fonts = {url for url in urls if Path(urlsplit(url).path).suffix.lower() in FONT_SIGNATURES}
    assets = output / 'assets' / 'media'
    assets.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        copies = dict(pool.map(lambda url: collect(url, assets), sorted(fonts)))
        missing_fonts = sorted(url for url in fonts if copies[url] is None)
        if missing_fonts:
            copies.update(pool.map(lambda url: collect(url, assets), missing_fonts))
        missing_fonts = sorted(url for url in fonts if copies[url] is None)
        if missing_fonts:
            raise SystemExit('Required font files are unavailable: ' + ', '.join(missing_fonts))
        deadline = monotonic() + media_budget
        copies.update(pool.map(lambda url: collect(url, assets, deadline), (url for url in urls if url not in fonts)))
    for path, content in text.items():
        def local_url(match):
            saved = copies.get(match.group())
            return posixpath.relpath(saved, path.parent) if saved else match.group()
        path.write_text(ASSET_URL.sub(local_url, content), encoding='utf-8')
    misses = [url for url,dest in copies.items() if dest is None]
    print(f'Local media: {len(urls)-len(fonts)-len(misses)}/{len(urls)-len(fonts)}')
    print(f'Local fonts: {len(fonts)}/{len(fonts)}')
    for url in misses:
        print(f'Origin link retained: {url}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--media-budget', type=float, default=420, help='Seconds available for optional media downloads')
    args = parser.parse_args()
    build(args.source, args.output, args.media_budget)
