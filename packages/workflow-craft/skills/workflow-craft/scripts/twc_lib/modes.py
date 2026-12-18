"""Project-scoped onboarding and explicit mode transitions; never rewrite task history."""
import json
import os
import uuid

from . import layout, context, policy, sessions, tasks
from .models import WorkflowError, digest, relative_path, task_label

MODE_PROMPT = '这个项目准备怎样开发？请选择个人开发（推荐，可使用多个 Agent）或团队协作（多人分工、交接与评审）。'


def describe(config=None):
    if config is None:
        return dict(status='selection_required', current=None, recommended='personal',
                    choices=['personal', 'team'], message=MODE_PROMPT)
    return dict(status='configured', current=policy.development_mode(config),
                source='legacy_team_config' if config['schema_version'] == 1 else 'project_config')


def _toml_literal(value):
    return json.dumps(value, ensure_ascii=False).replace('\x7f', '\\u007f')


def config_text(config):
    """Serialize the validated TOML subset without dropping checks or other settings."""
    lines = []

    def table(value, path=()):
        if path:
            lines.extend(['', '[' + '.'.join(_toml_literal(key) for key in path) + ']'])
        for key, item in value.items():
            if not isinstance(item, dict):
                lines.append(f'{_toml_literal(key)} = {_toml_literal(item)}')
        for key, item in value.items():
            if isinstance(item, dict):
                table(item, (*path, key))

    table(config)
    return '\n'.join(lines) + '\n'


def change(root, selected=None, **kwargs):
    if kwargs.get('apply'):
        with sessions.workspace_lock(root):
            return _change(root, selected, **kwargs)
    return _change(root, selected, **kwargs)


def _merge_platform_coordination(config, provider, base_url, repository):
    if not all((provider, base_url, repository)):
        raise WorkflowError('Adding a platform requires --provider, --base-url and --repository together')
    old = config.get('coordination')
    source = dict(provider=provider, base_url=base_url.rstrip('/'), repository=repository,
                  instance_alias='company', assignment='human-confirmed', token_env=f'TWC_{provider.upper()}_TOKEN')
    if provider == 'cnb':
        source['identity_token_env'] = 'TWC_CNB_IDENTITY_TOKEN'
    policy.validate_coordination(source)
    if old and any(old[key] != source[key] for key in ('provider', 'base_url', 'repository')):
        raise WorkflowError('Mode changes cannot replace an existing platform or reassign historical tasks')
    return old or source


def _current_task_summary(root, config):
    # Invalid/stale bindings must be reviewed, never silently erased during a mode change.
    ref = tasks.current(root, config, bound=context.binding(root))[0]
    if ref is None:
        return None
    record = tasks.load(root, ref)
    previous = tasks.latest_handoff(root, ref)
    return dict(
        task=task_label(ref), integrator=(record.get('contract') or {}).get('integrator') if record else None,
        last_handoff=None if previous is None else {
            key: previous.get(key) for key in ('readiness', 'remaining', 'next_steps', 'blockers', 'unknowns')})


def _atomic_write_config(path, content, sha, approved_policy, unchanged):
    if approved_policy != sha:
        raise WorkflowError('Mode change requires approval of the current policy_sha256')
    if digest(path.read_bytes()) != sha:
        raise WorkflowError('Project configuration changed after mode preview; inspect it again')
    if not unchanged:
        temporary = path.with_name(f'.{path.name}.{uuid.uuid4().hex}.tmp')
        try:
            with temporary.open('x', encoding='utf-8') as stream:
                stream.write(content)
            os.chmod(temporary, path.stat().st_mode & 0o777)
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()


def _change(root, selected=None, *, apply=False, approved_policy=None,
           provider=None, base_url=None, repository=None):
    config, sha = policy.load(root)
    report = dict(action='mode', development_mode=describe(config), policy_sha256=sha, applied=False)
    if selected is None:
        if apply or any((provider, base_url, repository)):
            raise WorkflowError('Choose --set personal or --set team before changing project configuration')
        return report
    if selected not in ('personal', 'team'):
        raise WorkflowError('Choose development mode explicitly: personal or team')
    updated = dict(config, schema_version=2, development_mode=selected,
                   project_id=config.get('project_id') or uuid.uuid4().hex)
    if any((provider, base_url, repository)):
        updated['coordination'] = _merge_platform_coordination(config, provider, base_url, repository)
    policy.validate_config(updated)
    current_task = _current_task_summary(root, config)
    unchanged = updated == config
    path = relative_path(root, layout.relative(root, 'config.toml'), must_exist=True)
    if path.is_symlink() or layout.unsafe(layout.directory(root)):
        raise WorkflowError('Project configuration cannot be a symlink')
    content = path.read_text(encoding='utf-8') if unchanged else config_text(updated)
    report.update(target_mode=selected, current_task=current_task, changed=not unchanged,
                  files={path.relative_to(root).as_posix(): content},
                  effects=[] if unchanged else ['previous_verification_becomes_stale'],
                  preserved=['task_records', 'actors', 'evidence', 'bindings', 'checks', 'platform_connection',
                             'existing_task_integrator_and_platform_requirements'],
                  approval='--apply --approved-policy <policy_sha256>; requires the user to choose this project mode')
    if apply:
        _atomic_write_config(path, content, sha, approved_policy, unchanged)
        report['applied'] = True
    return report
