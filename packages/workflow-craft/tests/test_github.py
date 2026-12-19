"""GitHub REST API read-only contracts against a local HTTP fixture."""
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from test_gitea import _GiteaHandler, _FailingOpener
from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib.providers import GitHub, ProviderError
from twc_lib import actors, context, policy


class GitHubAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), _GiteaHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        _GiteaHandler.routes = {}
        _GiteaHandler.requests = []
        self.env = patch.dict(os.environ, TWC_GITHUB_FIXTURE_TOKEN='gh-fixture-token')
        self.env.start()
        self.addCleanup(self.env.stop)

    def api(self, **options):
        return GitHub(self.url, 'octo-org/product', 'TWC_GITHUB_FIXTURE_TOKEN',
                      allow_loopback_http=True, retry_delay=0, **options)

    def route(self, path, payload, query=None, status=200, headers=None):
        _GiteaHandler.routes[(path, tuple(sorted((query or {}).items())))] = (status, payload, headers or {})

    def test_actions_public_gets_paginate_without_credentials_or_auth_fallback(self):
        prefix = '/repos/octo-org/product'
        sha = 'a' * 40
        self.route(prefix + '/git/ref/heads/topic/a', dict(ref='refs/heads/topic/a', object=dict(type='commit', sha=sha)))
        self.route(prefix + '/pulls/3', dict(number=3, head=dict(sha=sha)))
        self.route(prefix + '/actions/runs', dict(total_count=1, workflow_runs=[dict(id=8)]),
                   dict(page=('1',), per_page=('50',), event=('push',), head_sha=(sha,)))
        for page in (1, 2):
            self.route(prefix + '/actions/runs/8/jobs', dict(total_count=2, jobs=[dict(id=page)]),
                       dict(page=(str(page),), per_page=('50',), filter=('latest',)))
        api = self.api()
        self.assertEqual(api.get_branch_head('topic/a', anonymous=True), sha)
        self.assertEqual(api.get_change(3, anonymous=True)['number'], 3)
        self.assertEqual(api.get_workflow_runs(sha, 'push', anonymous=True), [dict(id=8)])
        self.assertEqual(api.get_workflow_jobs(8, anonymous=True), [dict(id=1), dict(id=2)])
        self.assertEqual([header for _, header in _GiteaHandler.requests], [None] * 5)
        with patch.dict(os.environ, TWC_GITHUB_FIXTURE_TOKEN=''), self.assertRaises(ProviderError) as error:
            api.get_workflow_jobs(8)
        self.assertEqual(error.exception.code, 'auth_required')
        self.assertEqual(len(_GiteaHandler.requests), 5)
        api.get_workflow_jobs(8)
        self.assertEqual(_GiteaHandler.requests[-1][1], 'Bearer gh-fixture-token')

    def test_actions_reject_contradictory_or_incomplete_pages(self):
        path = '/repos/octo-org/product/actions/runs/8/jobs'
        def page(number, total, ids, headers=None):
            self.route(path, dict(total_count=total, jobs=[dict(id=value) for value in ids]),
                       dict(page=(str(number),), per_page=('50',), filter=('latest',)), headers=headers)
        page(1, 1, [11], {'Link': '<https://example.invalid>; rel="next"'})
        with self.assertRaises(ProviderError) as caught:
            self.api().get_workflow_jobs(8)
        self.assertEqual(caught.exception.code, 'incomplete')
        self.assertEqual(len(_GiteaHandler.requests), 1)
        for total, ids in ((True, [11]), (1000, [11]), (0, [11]), (1, [False]), (2, [])):
            page(1, total, ids)
            with self.subTest(total=total, ids=ids), self.assertRaises(ProviderError):
                self.api().get_workflow_jobs(8)
        page(1, 2, [11])
        for total, ids in ((2, [11]), (2, []), (3, [12, 13])):
            page(2, total, ids)
            with self.subTest(total=total, ids=ids), self.assertRaises(ProviderError):
                self.api().get_workflow_jobs(8)
        with self.assertRaises(ProviderError):
            self.api(max_pages=1).get_workflow_jobs(8)

    def test_native_paths_auth_and_identity_normalization(self):
        self.route('/user', dict(id=42, login='octocat', name='The Octocat',
                                 email='private@invalid', plan={'name': 'pro'}))
        self.route('/repos/octo-org/product', dict(full_name='octo-org/product', default_branch='main'))
        self.route('/repos/octo-org/product/issues/7', dict(number=7, title='Track export'))
        self.route('/repos/octo-org/product/pulls/8', dict(number=8, head={'sha': 'a' * 40}, base={'sha': 'b' * 40}))
        api = self.api()
        identity = api.get_identity()
        self.assertEqual(identity, dict(id=42, login='octocat', full_name='The Octocat'))
        self.assertIsNotNone(actors.account(identity, 'github'))
        self.assertIsNone(actors.account(identity, 'cnb'))
        self.assertEqual(api.get_repository()['full_name'], 'octo-org/product')
        self.assertEqual(api.get_task(7)['title'], 'Track export')
        self.assertEqual(api.get_change(8)['number'], 8)
        self.assertTrue(all(header == 'Bearer gh-fixture-token' for _, header in _GiteaHandler.requests))

    def test_pagination_uses_per_page_and_checks_require_full_sha(self):
        sha = 'c' * 40
        for page, data in [(1, [{'id': 1}]), (2, [{'id': 2}]), (3, [])]:
            self.route('/repos/octo-org/product/pulls/8/reviews', data,
                       {'page': (str(page),), 'per_page': ('50',)})
        self.assertEqual(self.api().get_reviews(8), [{'id': 1}, {'id': 2}])
        with self.assertRaises(ProviderError) as caught:
            self.api(max_pages=2).get_reviews(8)
        self.assertEqual(caught.exception.code, 'incomplete')

        self.route(f'/repos/octo-org/product/commits/{sha}/statuses', [], {'page': ('1',), 'per_page': ('50',)})
        self.assertEqual(self.api().get_checks(sha), [])
        for bad_sha in ['main', 'abc', 'a' * 39, '../main', True]:
            with self.subTest(sha=bad_sha), self.assertRaises(ProviderError):
                self.api().get_checks(bad_sha)

    def test_origin_repository_number_and_change_ref_validation(self):
        for url in ['https://api.github.com', 'https://github.com/other', 'https://evil.invalid',
                    'http://github.com', 'https://token@github.com', 'https://github.com?token=x']:
            with self.subTest(url=url), self.assertRaises(ProviderError):
                GitHub(url, 'octo-org/product')
        for repo in ['product', 'a/b/c', 'octo-org/../product', 'octo-org/product.git', 'octo-org/r%2Fsecret']:
            with self.subTest(repo=repo), self.assertRaises(ProviderError):
                GitHub('https://github.com', repo)
        api = GitHub('https://github.com/', 'octo-org/product')
        self.assertEqual(api._base_url, 'https://api.github.com')

        for number in ['7', 8, 7.0, True, None]:
            self.route('/repos/octo-org/product/issues/7', {'number': number})
            with self.subTest(number=number), self.assertRaises(ProviderError):
                self.api().get_task(7)

        self.route('/repos/octo-org/product/pulls/8', {'number': 8, 'head': 'not-an-object'})
        with self.assertRaises(ProviderError) as caught:
            self.api().get_change(8)
        self.assertEqual(caught.exception.code, 'invalid_response')

    def test_version_unsupported_auth_redirects_and_deep_json_safety(self):
        with self.assertRaises(ProviderError) as caught:
            self.api().get_version()
        self.assertEqual(caught.exception.code, 'unsupported')
        self.assertEqual(_GiteaHandler.requests, [])

        with patch.dict(os.environ, TWC_GITHUB_FIXTURE_TOKEN=''):
            with self.assertRaises(ProviderError) as caught:
                self.api().get_identity()
            self.assertEqual(caught.exception.code, 'auth_required')

        for status, code in [(401, 'auth_required'), (403, 'forbidden'), (404, 'not_found'), (302, 'unavailable')]:
            self.route('/user', {'message': 'gh-fixture-token'}, status=status, headers={'Location': 'https://evil.invalid'})
            with self.subTest(status=status), self.assertRaises(ProviderError) as caught:
                self.api(retries=0).get_identity()
            self.assertEqual(caught.exception.code, code)
            self.assertNotIn('gh-fixture-token', str(caught.exception))

        for payload in (b'{"secret":' + b'[' * 2000 + b'0', b'{"secret":' + b'9' * 5000 + b'}'):
            self.route('/user', payload)
            with self.assertRaises(ProviderError) as caught:
                self.api().get_identity()
            self.assertEqual(caught.exception.code, 'invalid_response')
            self.assertNotIn('secret', str(caught.exception))

        opener = _FailingOpener()
        with self.assertRaises(ProviderError):
            self.api(opener=opener, retries=1).get_identity()
        self.assertEqual(opener.calls, 2)


class GitHubCLIIntegrationTests(TaskFixture):
    def test_init_github_config_strips_token_in_verify_and_tolerates_unsupported_version(self):
        # Verify init --provider github creates a valid schema-2 team config
        repo = self.root.parent / 'gh-init-repo'
        repo.mkdir()
        for args in [('init', '-q'), ('config', 'user.name', 'Octo'),
                     ('config', 'user.email', 'octo@example.invalid'),
                     ('commit', '--allow-empty', '-qm', 'base')]:
            subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)
        run = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(repo),
             'init', '--mode', 'team', '--provider', 'github',
             '--base-url', 'https://github.com', '--repository', 'octo-org/product',
             '--base-ref', 'HEAD', '--apply'],
            capture_output=True, text=True, check=True,
        )
        self.assertTrue(json.loads(run.stdout)['applied'])
        config, _ = policy.load(repo)
        self.assertEqual(config['coordination']['provider'], 'github')
        self.assertEqual(config['coordination']['token_env'], 'TWC_GITHUB_TOKEN')

        # Strip both generations of token names from project check subprocesses.
        self.checks([('envcheck', 'import os,sys; sys.exit(0 if not {"TWC_GITHUB_TOKEN","WC_GITHUB_TOKEN"} & os.environ.keys() else 1)', 10)])
        with patch.dict(os.environ, TWC_GITHUB_TOKEN='super-secret-gh-token', WC_GITHUB_TOKEN='new-test-token'):
            res = self.verify()
        self.assertEqual(res['status'], 'passed')

        # Verify doctor --online treats GitHub unsupported version as ok and prepare rejects PR-as-issue
        import wc
        from twc_lib.models import WorkflowError
        class _StubGitHub:
            def get_identity(self): return dict(id=42, login='octocat', full_name='The Octocat')
            def get_repository(self): return dict(full_name='octo-org/product', default_branch='main')
            def get_version(self): raise ProviderError('unsupported', 'no version endpoint')
            def get_task(self, n): return dict(number=n, pull_request={'url': 'https://api.github.com/pulls/5'})

        cfg, sha = policy.load(repo)
        stub = _StubGitHub()
        with patch.object(context, 'provider', return_value=stub), patch.object(actors, 'from_config', return_value=stub):
            doc = wc.doctor(repo, cfg, sha, online=True)
            self.assertEqual(doc['status'], 'ok')
            self.assertEqual(doc['platform']['version']['status'], 'unsupported')
            self.assertEqual(doc['platform']['identity']['data']['login'], 'octocat')
            with self.assertRaisesRegex(WorkflowError, 'pr:<number>'):
                context.prepare(repo, cfg, sha, 'issue:5')
