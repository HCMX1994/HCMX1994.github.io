"""Checks for wrong-profile reads, misleading counters and failure-safe caching."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from update_wos import (EDITOR_LABEL, PROFILE_URL, RESEARCHER_ID, parse_counts, parse_observation,
                        refresh, render_panel)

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
            self.assertIn('26 Sep 2026', stale)
            self.assertIn(PROFILE_URL, stale)
            manual = json.loads(output.read_text(encoding='utf-8'))
            manual['method'] = 'public-profile-manual-check'
            output.write_text(json.dumps(manual), encoding='utf-8')
            self.assertNotIn('Update pending', render_panel(output, datetime(2026, 10, 1, tzinfo=timezone.utc)))
            output.write_text('{}', encoding='utf-8')
            fallback = render_panel(output, NOW)
            self.assertIn('View peer reviews', fallback)
            self.assertNotIn('<strong>0', fallback)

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


if __name__ == '__main__':
    unittest.main()
