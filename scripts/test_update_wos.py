"""Checks for wrong-profile reads, misleading counters and failure-safe caching."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import sys
from unittest.mock import patch

from update_wos import (EDITOR_LABEL, PROFILE_URL, RESEARCHER_ID, london_label, parse_counts,
                        parse_observation, refresh, render_panel, update_manual)

NOW = datetime(2026, 9, 26, 8, tzinfo=timezone.utc)


class ReviewSnapshotTests(unittest.TestCase):
    def observation(self, count='211'):
        return {'url': PROFILE_URL, 'name': 'WOS Top Header Xuekang  Liu',
                'identity': 'Web of Science ResearcherID : ' + RESEARCHER_ID,
                'rows': [{'label': 'Verified peer reviews', 'count': count}]}

    def test_exact_metric_and_profile(self):
        self.assertEqual(parse_observation(self.observation('1,211')), 1211)
        for key, value in [('url', 'https://www.webofscience.com/wos/author/record/OTHER'),
                           ('name', 'Another Researcher'), ('identity', 'OTHER')]:
            wrong = self.observation()
            wrong[key] = value
            with self.assertRaises(ValueError):
                parse_observation(wrong)
        wrong = self.observation()
        wrong['rows'][0]['label'] = 'Verified editor records'
        with self.assertRaises(ValueError):
            parse_observation(wrong)

    def test_loading_and_ambiguous_values_are_not_zero(self):
        for count in ('', '—', 'Loading', '211+', '-1', '21,1', '2.11'):
            with self.assertRaises(ValueError):
                parse_observation(self.observation(count))
        for rows in ([], self.observation()['rows'] * 2):
            wrong = self.observation()
            wrong['rows'] = rows
            with self.assertRaises(ValueError):
                parse_observation(wrong)

    def test_failure_preserves_count_and_original_date(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            refresh(output, lambda: 211, NOW)
            original = output.read_bytes()
            tomorrow = datetime(2026, 9, 27, 8, tzinfo=timezone.utc)
            def unavailable():
                raise TimeoutError('unavailable')
            for fetch in (unavailable, lambda: 0, lambda: None):
                with self.assertRaises((ValueError, TimeoutError)):
                    refresh(output, fetch, tomorrow)
                self.assertEqual(output.read_bytes(), original)

    def test_daily_skip_and_next_day_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            refresh(output, lambda: 211, NOW)
            def unnecessary():
                self.fail('Should not request WoS twice in the same UTC day')
            refresh(output, unnecessary, NOW)
            data = refresh(output, lambda: 212, datetime(2026, 9, 27, 8, tzinfo=timezone.utc))
            self.assertEqual(data['verified_peer_reviews'], 212)
            self.assertIn('27 Sep 2026', render_panel(output, NOW))

    def test_manual_seed_does_not_skip_first_automated_read(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            data = refresh(output, lambda: 211, NOW)
            data['method'] = 'public-profile-manual-check'
            output.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(refresh(output, lambda: 212, NOW)['verified_peer_reviews'], 212)
            stale = render_panel(output, datetime(2026, 10, 1, tzinfo=timezone.utc))
            self.assertIn('Update pending', stale)
            self.assertIn('26 Sep 2026, 09:00 BST', stale)
            self.assertIn(PROFILE_URL, stale)
            manual = json.loads(output.read_text(encoding='utf-8'))
            manual['method'] = 'public-profile-manual-check'
            output.write_text(json.dumps(manual), encoding='utf-8')
            self.assertNotIn('Update pending', render_panel(output, datetime(2026, 10, 1, tzinfo=timezone.utc)))
            output.write_text('{}', encoding='utf-8')
            fallback = render_panel(output, NOW)
            self.assertIn('View peer reviews', fallback)
            self.assertNotIn('<strong>0', fallback)

    def test_manual_change_dates_the_counts_without_redating_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            previous = refresh(output, lambda: {'verified_peer_reviews': 236, 'verified_editor_records': 3}, NOW)
            changed = datetime(2026, 12, 26, 15, 50, 57, tzinfo=timezone.utc)
            data = update_manual(output, reviews=237, now=changed)
            self.assertEqual(data['checked_at'], previous['checked_at'])
            self.assertEqual(data['verified_editor_records'], 3)
            self.assertEqual(update_manual(output, reviews=237, now=changed + timedelta(days=1)), data)
            panel = render_panel(output, changed + timedelta(days=5))
            self.assertIn('Last updated <time datetime="2026-12-26T15:50:57Z">26 Dec 2026, 15:50 GMT</time>', panel)
            self.assertNotIn('Update pending', panel)
            self.assertNotIn('Last verified', panel)
            self.assertEqual(update_manual(output, editor_records=4, now=changed + timedelta(days=1))['verified_peer_reviews'], 237)
            refresh(output, lambda: 238, changed + timedelta(days=2))
            self.assertIn('Last verified', render_panel(output, changed + timedelta(days=2)))

    def test_editor_records_exact_label_and_optional(self):
        page = self.observation('234')
        page['rows'] = [{'label': ' Total documents ', 'count': '33'},
                        {'label': 'Verified peer reviews', 'count': '234'},
                        {'label': 'Verified editor records', 'count': ' 2 '},
                        {'label': 'Awarded grants', 'count': '0'}]
        self.assertEqual(parse_counts(page), {'verified_peer_reviews': 234, 'verified_editor_records': 2})
        self.assertEqual(parse_observation(page, EDITOR_LABEL), 2)
        for rows in (page['rows'][:2], page['rows'][:3] + [page['rows'][2]],
                     page['rows'][:2] + [{'label': 'Verified editor records', 'count': 'Loading'}]):
            partial = dict(page, rows=rows)
            self.assertEqual(parse_counts(partial), {'verified_peer_reviews': 234, 'verified_editor_records': None})
        no_reviews = dict(page, rows=page['rows'][2:])
        with self.assertRaises(ValueError):
            parse_counts(no_reviews)

    def test_editor_records_snapshot_and_render(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            # Legacy snapshot without the field still validates and renders a single metric.
            refresh(output, lambda: 231, NOW)
            legacy = render_panel(output, NOW)
            self.assertIn('<strong>231</strong>', legacy)
            self.assertNotIn(EDITOR_LABEL, legacy)
            day = timedelta(days=1)
            data = refresh(output, lambda: {'verified_peer_reviews': 234, 'verified_editor_records': 2}, NOW + day)
            self.assertEqual(data['verified_editor_records'], 2)
            panel = render_panel(output, NOW + day)
            self.assertLess(panel.index('<strong>234</strong>'), panel.index('<strong>2</strong>'))
            self.assertIn(EDITOR_LABEL, panel)
            self.assertEqual(panel.count('Last verified'), 1)
            # Unreadable or suspicious editor counts keep the last good value; reviews still update.
            tomorrow = NOW + 2 * day
            for editor in (None, 0, -1, '3'):
                data = refresh(output, lambda: {'verified_peer_reviews': 235, 'verified_editor_records': editor}, tomorrow)
                self.assertEqual(data['verified_editor_records'], 2)
                self.assertEqual(data['verified_peer_reviews'], 235)
                tomorrow += day
            # The zero-drop guard for reviews still applies.
            with self.assertRaises(ValueError):
                refresh(output, lambda: {'verified_peer_reviews': 0, 'verified_editor_records': 2}, tomorrow)
            bad = json.loads(output.read_text(encoding='utf-8'))
            bad['verified_editor_records'] = -1
            output.write_text(json.dumps(bad), encoding='utf-8')
            self.assertIn('View peer reviews', render_panel(output, NOW))

    def test_last_verified_uses_london_time_and_zone(self):
        cases = {
            datetime(2026, 12, 7, 9, 30, 5, tzinfo=timezone.utc): '7 Dec 2026, 09:30 GMT',
            datetime(2026, 7, 1, 23, 5, tzinfo=timezone.utc): '2 Jul 2026, 00:05 BST',
            datetime(2026, 3, 29, 0, 59, tzinfo=timezone.utc): '29 Mar 2026, 00:59 GMT',
            datetime(2026, 3, 29, 1, 0, tzinfo=timezone.utc): '29 Mar 2026, 02:00 BST',
            datetime(2026, 10, 25, 0, 59, tzinfo=timezone.utc): '25 Oct 2026, 01:59 BST',
            datetime(2026, 10, 25, 1, 0, tzinfo=timezone.utc): '25 Oct 2026, 01:00 GMT',
        }
        # Same result with and without the tz database (Windows Python may lack tzdata).
        for without_tzdata in (False, True):
            with patch.dict(sys.modules, {'zoneinfo': None} if without_tzdata else {}):
                for moment, expected in cases.items():
                    with self.subTest(moment=moment, without_tzdata=without_tzdata):
                        self.assertEqual(london_label(moment), expected)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'wos.json'
            refresh(output, lambda: 234, datetime(2026, 12, 7, 9, 30, 5, tzinfo=timezone.utc))
            panel = render_panel(output, datetime(2026, 12, 7, 10, tzinfo=timezone.utc))
            self.assertIn('Last verified <time datetime="2026-12-07T09:30:05Z">7 Dec 2026, 09:30 GMT</time></p>', panel)


if __name__ == '__main__':
    unittest.main()
