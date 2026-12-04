"""Read-only GitHub REST API; commit statuses do not prove all Actions or merge gates."""
import re
from urllib.parse import urlsplit

from .http import ReadOnlyAPI, ProviderError


class GitHub(ReadOnlyAPI):
    accept = "application/vnd.github+json"
    page_size_parameter = "per_page"
    extra_headers = {"X-GitHub-Api-Version": "2022-11-28"}

    def __init__(self, base_url, repository, token_env="TWC_GITHUB_TOKEN", timeout=10, **options):
        super().__init__(base_url, token_env, timeout, **options)
        local = options.get('allow_loopback_http') and self._is_loopback(urlsplit(self._base_url).hostname)
        if self._base_url != 'https://github.com' and not local:
            raise ProviderError('invalid_response', 'GitHub base URL must be https://github.com')
        self._owner, self._repo = self._validate_repository(repository)
        if not local:
            self._base_url = 'https://api.github.com'

    @staticmethod
    def _validate_repository(repository):
        if not isinstance(repository, str) or repository.count('/') != 1 or repository.endswith('.git'):
            raise ProviderError('invalid_response', 'GitHub repository must have the form owner/name')
        owner, repo = repository.split('/', 1)
        for segment in (owner, repo):
            if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', segment) or segment in ('.', '..'):
                raise ProviderError('invalid_response', 'GitHub repository requires safe owner and name segments')
        return owner, repo

    def _repo_path(self):
        return f'/repos/{self._segment(self._owner)}/{self._segment(self._repo)}'

    def get_identity(self):
        user = self._object('/user')
        # Keep only stable account id, login and display name; never propagate email or private profile fields.
        return dict(id=user.get('id'), login=user.get('login'), full_name=user.get('name'))

    def get_repository(self):
        return self._object(self._repo_path())

    def get_version(self):
        raise ProviderError('unsupported', 'GitHub.com does not expose a server version endpoint')

    @staticmethod
    def _require_matching_number(data, expected):
        actual = data.get('number')
        if isinstance(actual, bool) or not isinstance(actual, int) or actual != expected:
            raise ProviderError('invalid_response', 'GitHub returned a resource with a mismatched number')

    def get_task(self, number):
        data = self._object(f'{self._repo_path()}/issues/{self._number(number)}')
        self._require_matching_number(data, number)
        return data

    def get_change(self, number):
        data = self._object(f'{self._repo_path()}/pulls/{self._number(number)}')
        self._require_matching_number(data, number)
        self._require_change_refs(data)
        return data

    def get_reviews(self, number):
        return self._list(f'{self._repo_path()}/pulls/{self._number(number)}/reviews')

    def get_checks(self, sha):
        """Return raw commit-status rows for an exact commit SHA.

        Commit statuses do not cover GitHub Actions check-runs, merge queues, or
        branch protection rules. An empty list is never synthesized as passing.
        """
        if not isinstance(sha, str) or not re.fullmatch(r'[0-9a-fA-F]{40}|[0-9a-fA-F]{64}', sha):
            raise ProviderError('invalid_response', 'GitHub checks require a full commit SHA')
        return self._list(f'{self._repo_path()}/commits/{sha}/statuses')
