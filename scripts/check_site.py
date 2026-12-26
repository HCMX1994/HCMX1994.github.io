"""Verify the complete generated website and preservation of source collections."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_site'

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.images = []
        self.h1 = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'h1':
            self.h1 += 1
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
        if tag == 'img':
            self.images.append(attrs)
        if tag in ('source', 'img') and attrs.get('srcset'):
            for candidate in attrs['srcset'].split(','):
                if candidate.strip():
                    self.links.append(candidate.split()[0])
        if tag in ['script', 'link']:
            if tag == 'link' and attrs.get('rel') == 'canonical':
                return
            src = attrs.get('src') or attrs.get('href')
            if src:
                self.links.append(src)

def target_file(path):
    candidate = OUT / unquote(path).lstrip('/')
    return candidate if candidate.suffix else candidate / 'index.html'

def main():
    manifest = json.loads((ROOT / 'tmp/site-manifest.json').read_text(encoding='utf-8'))
    pages = {}
    failures = []
    for file in OUT.rglob('*.html'):
        page = Page()
        text = file.read_text(encoding='utf-8')
        page.feed(text)
        pages[file.resolve()] = page
        if 'data-owner-only=' in text or re.search(r'<details\b[^>]*\bclass="[^"]*\bbd-model\b', text):
            failures.append(f'Local owner notes leaked into public output: {file}')
        if 'id="bd-lab"' in text or '/__local-bd-ris/' in text or re.search(r'<script\b[^>]*\bsrc="[^"]*bd-ris-', text):
            failures.append(f'Local-only demonstration leaked into public output: {file}')
        if '{{' in text or '{%' in text:
            failures.append(f'Unresolved template: {file}')
    checked = 0
    # A visitor must see all Scholar numbers and their timestamp before JS runs.
    from lxml import html
    home = html.parse(str(OUT / 'index.html'))
    from visitor_live import CLOUD, ENDPOINT, PUBLIC_ORIGIN, SITE
    # Redirects and the archived report must not generate their own pageviews.
    tracked = {target_file(entry['url']).resolve() for entry in manifest['pages']}
    tracked.add((OUT / '404.html').resolve())
    for path in pages:
        trackers = html.parse(str(path)).xpath('//script[@data-website-id]')
        if not trackers and path not in tracked:
            continue
        if (path not in tracked or len(trackers) != 1 or trackers[0].get('src') or
                trackers[0].get('data-host-url') != PUBLIC_ORIGIN or
                trackers[0].get('data-website-id') != SITE or
                trackers[0].get('data-domains') != 'hcmx1994.github.io' or
                any(trackers[0].get(key) != 'true' for key in ('data-exclude-hash', 'data-exclude-search')) or
                '/api/send' not in (trackers[0].text or '')):
            failures.append(f'Unexpected Umami tracker configuration: {path}')
    visitor_data = json.loads(home.xpath('//*[@id="visitor-map-data"]')[0].text)
    service = visitor_data['service']
    baseline, live = service['baseline'], service['snapshot']
    if (service['url'] != ENDPOINT or service['website_id'] != SITE or
            live['website_id'] != SITE or baseline['website_id'] != CLOUD or
            visitor_data['visits'] != baseline['totals']['visits'] + live['totals']['visits'] or
            sum(row['visits'] for row in visitor_data['countries']) != visitor_data['visits']):
        failures.append('Visitor map must use the tracker site and add the archive exactly once')
    if home.xpath('//a[@data-nav or @class="connect"][not(starts-with(@href, "#"))]'):
        failures.append('Homepage tabs must preserve query strings without reloading')
    snapshot = json.loads((OUT / 'assets/data/scholar.json').read_text(encoding='utf-8'))
    for key in ('citations', 'h_index', 'i10_index'):
        if home.xpath(f'//*[@id="publications"]//*[@data-scholar="{key}"]/text()') != [f'{snapshot[key]:,}']:
            failures.append('Missing or stale inline Scholar metric: ' + key)
    if home.xpath('//*[@id="scholar-status"]/time/@datetime') != [snapshot.get('checked_at') or snapshot['updated_at']]:
        failures.append('Missing or stale Scholar verification date')
    if home.xpath('//script[contains(@src, "profile-stats.")]'):
        failures.append('Scholar metrics must not rely on an additional browser request')
    if (OUT / 'local').exists():
        failures.append('Local-only directory must not be included in public output')
    if any((OUT / 'assets/js').glob('bd-ris-*.js')):
        failures.append('Local-only demonstration scripts must not be included in public output')
    if 'publications' in manifest['collections']:
        failures.append('Publication records should be maintained on Google Scholar')
    if any(file != OUT / 'publications/index.html' for file in (OUT / 'publications').rglob('*.html')):
        failures.append('Retired publication detail pages remain in the output')
    for entry in manifest['pages']:
        file = target_file(entry['url']).resolve()
        if file not in pages:
            failures.append('Missing page: ' + entry['url'])
            continue
        page = pages[file]
        if page.h1 != 1:
            failures.append(f'Expected one H1: {entry["url"]} ({page.h1})')
        for image in page.images:
            if not image.get('alt'):
                failures.append('Image without alternative text: ' + entry['url'])
        for href in page.links + [i.get('src', '') for i in page.images]:
            parsed = urlsplit(href)
            if parsed.hostname and parsed.hostname.lower() == 'hcmx1994.github.io':
                failures.append(f'Hardcoded old-site link: {entry["url"]} -> {href}')
            if parsed.scheme or parsed.netloc or not href:
                continue
            full = urlsplit(urljoin(entry['url'], href))
            dest = target_file(full.path).resolve()
            checked += 1
            if not dest.is_relative_to(OUT.resolve()) or not dest.is_file():
                failures.append(f'Broken internal link: {entry["url"]} -> {href}')
            elif full.fragment and dest in pages and unquote(full.fragment) not in pages[dest].ids:
                failures.append(f'Missing section: {entry["url"]} -> {href}')
    homepage = pages[(OUT / "index.html").resolve()]
    for collection, items in manifest['collections'].items():
        sources = {p.relative_to(ROOT).as_posix() for p in (ROOT / ('_' + collection)).glob('*.md')}
        migrated = {i['source'] for i in items}
        if sources != migrated:
            failures.append(f'Source collection incomplete: {collection}')
        for item in items:
            if not target_file(item['url']).is_file():
                failures.append(f'Unbuilt record: {item["source"]}')
            if collection == 'teaching' and homepage.links.count(item['url']) != 1:
                failures.append(f'Expected one homepage link to teaching record: {item["url"]}')
    if failures:
        raise SystemExit('\n'.join(failures))
    print(f'PASS: {len(manifest["pages"])} pages, {checked} internal links/assets, all selected collections built, no old-site links or standalone publication records.')

if __name__ == '__main__':
    main()
