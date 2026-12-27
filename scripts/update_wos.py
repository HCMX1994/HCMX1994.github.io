"""Render a dated WoS snapshot; public-profile collection is opt-in only.

The homepage uses an owner-maintained snapshot; CI does not call the collector.
Only the aggregate verified-review count is stored. No sign-in, private API,
saved cookies, or review-level records are used.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

RESEARCHER_ID = 'GLN-3431-2022'
PROFILE_URL = f'https://www.webofscience.com/wos/author/record/{RESEARCHER_ID}'
OUTPUT = Path(__file__).resolve().parents[1] / 'assets/data/wos.json'


def _london(moment):
    """Convert to UK local time; fall back to the UK DST rule without tzdata."""
    moment = moment.astimezone(timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        local = moment.astimezone(ZoneInfo('Europe/London'))
        return local, local.tzname()
    except Exception:
        def last_sunday(month):
            day = datetime(moment.year, month, 31, 1, tzinfo=timezone.utc)
            return day - timedelta(days=(day.weekday() + 1) % 7)
        if last_sunday(3) <= moment < last_sunday(10):
            return moment + timedelta(hours=1), 'BST'
        return moment, 'GMT'


def london_label(moment):
    """Format as '7 Dec 2026, 09:30 GMT' (24-hour London time, GMT or BST)."""
    local, zone = _london(moment)
    return f'{local.day} {local:%b %Y}, {local:%H:%M} {zone}'


REVIEWS_LABEL = 'Verified peer reviews'
EDITOR_LABEL = 'Verified editor records'


def parse_observation(observation, label=REVIEWS_LABEL):
    """Require the requested profile and the exact metric, not a nearby count."""
    url = urlsplit(observation['url'])
    if url.hostname != 'www.webofscience.com' or url.path.rstrip('/') != urlsplit(PROFILE_URL).path:
        raise ValueError('Unexpected profile URL')
    if RESEARCHER_ID not in observation['identity'] or not re.search(r'Xuekang\s+Liu', observation['name']):
        raise ValueError('Unexpected researcher')
    rows = [row for row in observation['rows'] if row['label'].strip() == label]
    if len(rows) != 1:
        raise ValueError(f'Missing or ambiguous count: {label}')
    value = rows[0]['count'].strip()
    if not re.fullmatch(r'\d+|\d{1,3}(?:,\d{3})+', value):
        raise ValueError('Count is not a whole number')
    return int(value.replace(',', ''))


def parse_counts(observation):
    """Peer reviews are required; editor records are optional (None if unreadable)."""
    counts = {'verified_peer_reviews': parse_observation(observation, REVIEWS_LABEL)}
    try:
        counts['verified_editor_records'] = parse_observation(observation, EDITOR_LABEL)
    except ValueError:
        counts['verified_editor_records'] = None
    return counts


def validate_snapshot(data):
    if data['researcher_id'] != RESEARCHER_ID or data['source'] != PROFILE_URL:
        raise ValueError('Unexpected snapshot source')
    count = data['verified_peer_reviews']
    if type(count) is not int or count < 0:
        raise ValueError('Invalid review count')
    if 'verified_editor_records' in data:
        editor = data['verified_editor_records']
        if type(editor) is not int or editor < 0:
            raise ValueError('Invalid editor record count')
    checked = datetime.fromisoformat(data['checked_at'].replace('Z', '+00:00'))
    if checked.tzinfo is None:
        raise ValueError('Verification time needs a timezone')
    if 'updated_at' in data:
        updated = datetime.fromisoformat(data['updated_at'].replace('Z', '+00:00'))
        if updated.tzinfo is None or updated < checked:
            raise ValueError('Invalid manual update time')
    if data['method'] not in ('public-profile-browser', 'public-profile-manual-check'):
        raise ValueError('Unknown verification method')
    return data


def fetch_count():
    # Import only when collecting: the website build and unit tests need no browser.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = None
        stage = 'open public profile'
        try:
            context = browser.new_context(locale='en-GB', timezone_id='UTC')
            page = context.new_page()
            response = page.goto(PROFILE_URL, wait_until='domcontentloaded', timeout=60000)
            if response is not None and response.status >= 400:
                raise ValueError(f'Public profile returned HTTP {response.status}')
            stage = 'wait for verified-review label'
            label = page.get_by_text(REVIEWS_LABEL, exact=True)
            label.wait_for(state='visible', timeout=60000)
            rows = page.locator('p.summary-item')
            observation = {
                'url': page.url,
                'name': ' '.join(page.get_by_role('heading', level=1).all_text_contents()),
                'identity': page.locator('body').inner_text(),
                'rows': rows.evaluate_all('''elements => elements.map(row => ({
                    label: row.querySelector('.summary-label')?.textContent || '',
                    count: row.querySelector('.summary-count')?.textContent || ''
                }))'''),
            }
            return parse_counts(observation)
        except Exception:
            # Public, signed-out page text helps distinguish loading failures from
            # access challenges. Never log cookies, network payloads or URL queries.
            diagnostic = {'stage': stage}
            if page is not None:
                try:
                    diagnostic['title'] = page.title()[:200]
                    text = page.locator('body').inner_text(timeout=5000)
                    diagnostic['visible_text'] = re.sub(r'https?://\S+', '[URL]', text)[:1600]
                except Exception:
                    diagnostic['visible_text'] = 'Page text unavailable'
            print('WoS public-page diagnostic: ' + json.dumps(diagnostic), file=sys.stderr)
            raise
        finally:
            browser.close()


def refresh(output=OUTPUT, fetch=fetch_count, now=None):
    now = now or datetime.now(timezone.utc)
    previous = None
    if output.exists():
        previous = validate_snapshot(json.loads(output.read_text(encoding='utf-8')))
        checked = datetime.fromisoformat(previous['checked_at'].replace('Z', '+00:00'))
        if previous['method'] == 'public-profile-browser' and checked.astimezone(timezone.utc).date() == now.date():
            print('WoS already verified today; keeping the daily snapshot.')
            return previous
    result = fetch()
    # fetch() returns a dict of counts; a bare int (reviews only) is still accepted.
    counts = result if isinstance(result, dict) else {'verified_peer_reviews': result}
    count = counts.get('verified_peer_reviews')
    if type(count) is not int or count < 0:
        raise ValueError('Invalid review count')
    # A login/loading page must never silently reset a populated total to zero.
    if previous and previous['verified_peer_reviews'] > 0 and count == 0:
        raise ValueError('Unexpected zero; previous snapshot preserved')
    editor = counts.get('verified_editor_records')
    previous_editor = previous.get('verified_editor_records') if previous else None
    if type(editor) is not int or editor < 0 or (editor == 0 and previous_editor):
        # Optional metric: an unreadable or suspicious value keeps the last good one.
        if editor is not None:
            print('WoS editor record count looked wrong; keeping the previous value.', file=sys.stderr)
        editor = previous_editor
    snapshot = {
        'researcher_id': RESEARCHER_ID,
        'verified_peer_reviews': count,
        'checked_at': now.isoformat(timespec='seconds').replace('+00:00', 'Z'),
        'source': PROFILE_URL,
        'method': 'public-profile-browser',
    }
    if editor is not None:
        snapshot['verified_editor_records'] = editor
    write_snapshot(output, snapshot)
    extra = f', {editor} editor records' if editor is not None else ''
    print(f'WoS public profile verified: {count} peer reviews{extra}.')
    return snapshot


def write_snapshot(output, snapshot):
    validate_snapshot(snapshot)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.tmp')
    temporary.write_text(json.dumps(snapshot, indent=2) + '\n', encoding='utf-8')
    temporary.replace(output)


def update_manual(output=OUTPUT, *, reviews=None, editor_records=None, now=None):
    """Save owner-supplied changes without claiming a new profile check."""
    data = validate_snapshot(json.loads(output.read_text(encoding='utf-8')))
    changed = False
    for key, count in (('verified_peer_reviews', reviews), ('verified_editor_records', editor_records)):
        if count is not None and data.get(key) != count:
            data[key] = count
            changed = True
    if changed:
        now = now or datetime.now(timezone.utc)
        data['updated_at'] = now.isoformat(timespec='seconds').replace('+00:00', 'Z')
        write_snapshot(output, data)
    return data


def render_panel(output=OUTPUT, now=None):
    """Render the saved value into HTML, including when JavaScript is disabled."""
    try:
        data = validate_snapshot(json.loads(output.read_text(encoding='utf-8')))
        timestamp = data.get('updated_at', data['checked_at'])
        moment = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        manual = 'updated_at' in data
        caption = 'Last updated' if manual else 'Last verified'
        now = now or datetime.now(timezone.utc)
        stale = not manual and data['method'] == 'public-profile-browser' and now - moment > timedelta(days=3)
        pending = ' · Update pending' if stale else ''
        label = london_label(moment)

        def metric(value, text):
            return (f'<a class="review-metric-link" href="{PROFILE_URL}">'
                    f'<strong>{value:,}</strong>'
                    f'<span>{text}<span class="review-metric-source">Web of Science '
                    '<span aria-hidden="true">↗</span></span></span></a>')

        items = metric(data['verified_peer_reviews'], REVIEWS_LABEL)
        aria = 'Web of Science verified peer reviews'
        if 'verified_editor_records' in data:
            items += metric(data['verified_editor_records'], EDITOR_LABEL)
            aria = 'Web of Science verified peer reviews and editor records'
        return (f'<div class="review-metric" aria-label="{aria}">'
                f'<div class="review-metric-items">{items}</div>'
                f'<p>{caption} <time datetime="{escape(timestamp)}">{label}</time>{pending}</p></div>')
    except (OSError, ValueError, KeyError, TypeError):
        return f'<p><a class="person-link" href="{PROFILE_URL}">View peer reviews on Web of Science ↗</a></p>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviews', type=int, help='Manually set the peer review count')
    parser.add_argument('--editor-records', type=int, help='Manually set the editor record count')
    args = parser.parse_args()
    try:
        if args.reviews is not None or args.editor_records is not None:
            update_manual(reviews=args.reviews, editor_records=args.editor_records)
        else:
            refresh()
        return 0
    except Exception as error:
        # Browser errors can include session URLs. Log only the error type.
        print(f'WoS refresh failed ({type(error).__name__}); previous count and verification date preserved.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
