#!/usr/bin/env python3
"""Workflow Craft. All commands emit JSON; no model or agent calls."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
if sys.version_info < (3, 11):
    print(json.dumps(dict(status='error', required_python='>=3.11',
                          python='.'.join(map(str, sys.version_info[:3])),
                          message='Python 3.11+ is required; select a supported interpreter.')))
    raise SystemExit(2)

from twc_lib import actions, card, ci_checks, layout, migration, entry, actors, context, evidence, gates, handoff
from twc_lib import lifecycle, modes, policy, sessions, tasks, workspace
from twc_lib.models import WorkflowError
from twc_lib.providers import ProviderError


def parser():
    cli = argparse.ArgumentParser(prog='wc', description=__doc__)
    cli.add_argument('--project', default='.', help='Path inside the target Git worktree')
    cli.add_argument('--session', help='Stable host-session ID; otherwise WC_SESSION_ID. Lifecycle writes require it')
    cli.add_argument('--version', action='version', version=policy.runtime_identity()['version'])
    commands = cli.add_subparsers(dest='command', required=True)
    bootstrap = commands.add_parser('entry', help='Select the project runtime; explicitly pin a verified copy for a new project')
    bootstrap.add_argument('--host', required=True, choices=('codex', 'claude', 'pi'))
    bootstrap.add_argument('--apply', action='store_true', help='Pin only a new project runtime; never upgrade or initialize its mode')
    doctor = commands.add_parser('doctor', help='Inspect Git, config, lock and optional platform capability')
    diagnosis = doctor.add_mutually_exclusive_group()
    diagnosis.add_argument('--online', action='store_true', help='Read the configured collaboration platform')
    diagnosis.add_argument('--local', action='store_true', help='Read-only member setup check; works before init, no network')
    init = commands.add_parser('init', help='Preview a minimal project configuration; no host rule edits')
    init.add_argument('--mode', choices=('personal', 'team'), help='Required explicit project choice; no implicit default')
    init.add_argument('--base-url')
    init.add_argument('--provider', choices=('gitea', 'cnb', 'github'), default='gitea')
    init.add_argument('--repository')
    init.add_argument('--base-ref', help='Local verification base; defaults to the current commit for local work')
    init.add_argument('--workflow-owner', choices=('workflow-craft', 'trellis'), default='workflow-craft')
    mutation = init.add_mutually_exclusive_group()
    mutation.add_argument('--dry-run', action='store_true')
    mutation.add_argument('--apply', action='store_true')
    relocate = commands.add_parser('migrate', help='Preview or explicitly relocate .team-workflow to .workflow')
    relocate.add_argument('--apply', action='store_true')
    relocate.add_argument('--approved-inventory', help='Exact inventory hash from the migration preview')
    mode = commands.add_parser('mode', help='Read the project mode or preview an explicit mode change')
    mode.add_argument('--set', choices=('personal', 'team'), dest='selected_mode')
    mode.add_argument('--provider', choices=('gitea', 'cnb', 'github'))
    mode.add_argument('--base-url')
    mode.add_argument('--repository')
    mutation = mode.add_mutually_exclusive_group()
    mutation.add_argument('--dry-run', action='store_true')
    mutation.add_argument('--apply', action='store_true')
    mode.add_argument('--approved-policy', help='Current policy hash reviewed before a mode change')
    contract_cmd = commands.add_parser('contract', help='Preview or scaffold a validated task contract JSON')
    contract_sub = contract_cmd.add_subparsers(dest='contract_command', required=True)
    contract_init = contract_sub.add_parser('init', help='Validate and preview/write a contract JSON outside .workflow/tasks/')
    contract_init.add_argument('--output', required=True, help='Repository-relative .json path outside .workflow/tasks/')
    contract_init.add_argument('--goal', required=True)
    contract_init.add_argument('--scope', action='append', required=True, help='Repository-relative file or directory; repeatable')
    contract_init.add_argument('--non-goal', dest='non_goals', action='append', default=[])
    contract_init.add_argument('--checked-acceptance', action='append', default=[],
                               help='Automated AC as "<check1,check2>:<text>"; repeatable')
    contract_init.add_argument('--acceptance', action='append', default=[],
                               help='Plain-text manual AC (needs_review); repeatable')
    contract_init.add_argument('--example', action='append', nargs=3, default=[], metavar=('AC_ID', 'INPUT', 'EXPECTED'),
                               help='Repeatable public example. Only configured example adapters execute it during verification. Checked items are numbered before manual items.')
    contract_init.add_argument('--contract-ref', dest='contract_refs', action='append', default=[],
                               help='Repository-relative spec file to hash-bind; repeatable')
    contract_init.add_argument('--locked-path', dest='locked_paths', action='append', default=[],
                               help='Immutable acceptance test file or directory pinned at prepare; repeatable')
    contract_init.add_argument('--dependency', dest='dependencies', action='append', default=[])
    contract_init.add_argument('--integrator')
    contract_init.add_argument('--complexity', choices=('L0', 'L1', 'L2'), default='L1')
    contract_init.add_argument('--risk', choices=('normal', 'elevated', 'critical'), default='normal')
    mutation = contract_init.add_mutually_exclusive_group()
    mutation.add_argument('--dry-run', action='store_true')
    mutation.add_argument('--apply', action='store_true')
    prepare = commands.add_parser('prepare', help='Write task records and binding; local tasks need no platform',
                                  description='Write task records, a local packet and binding. Issue/PR tasks read platform task and identity by default; --offline skips platform reads, not local writes. Local tasks never read the platform during prepare.')
    prepare.add_argument('--task', required=True)
    prepare.add_argument('--contract', help='Repository-relative JSON contract; no duplicate owner/status')
    prepare.add_argument('--offline', action='store_true', help='Skip platform reads; still write local task records, packet and binding')
    prepare.add_argument('--rebind', action='store_true', help='Explicitly replace the task binding; use --offline to skip platform reads')
    prepare.add_argument('--update-contract', action='store_true',
                         help='Record a reviewed contract change; older evidence becomes stale')
    resume = commands.add_parser('resume', help='Read-only start-of-session view: contract, acceptance, evidence, last handoff')
    resume.add_argument('--task', help='local:slug, issue:N or pr:N; default is the binding or the task this branch changed')
    resume_view = resume.add_mutually_exclusive_group()
    resume_view.add_argument('--compact', action='store_true', help='One-line JSON with the same fields and values')
    resume_view.add_argument('--brief', action='store_true', help='Short recovery view retaining blockers and next actions')
    resume_view.add_argument('--focus', action='store_true', help='Omit empty sections and hide superseded instructions')
    resume_view.add_argument('--card', action='store_true', help='Group acceptance and condense repeated task metadata')
    reuse = resume.add_mutually_exclusive_group()
    reuse.add_argument('--delta', nargs='?', const='', metavar='CONTEXT_SHA256',
                       help='With --card, issue a context digest or omit known, verified acceptance text')
    reuse.add_argument('--if-changed', nargs='?', const='', metavar='CARD_SHA256',
                       help='With --card, issue a snapshot digest or report an unchanged card')
    reuse.add_argument('--adaptive', nargs='?', const='', metavar='RESUME_CURSOR',
                       help='With --card, choose full, verified-text delta or unchanged using one previous cursor')
    ci = commands.add_parser('ci-plan', help='Preview Linux Actions steps and a review fingerprint for committed inputs')
    ci.add_argument('selector', metavar='WORKFLOW.yml:JOB')
    lint = commands.add_parser('check', help='Lint committed task records; offline unless explicitly requested')
    lint.add_argument('--task')
    lint.add_argument('--gate', action='store_true',
                      help='Enforce PR/CI delivery gate: fresh evidence, scope, readiness, and protected/locked paths')
    lint.add_argument('--require-task', action='store_true',
                      help='With --gate, fail if no workflow task directory was changed on this branch')
    lint.add_argument('--require-independent', action='store_true',
                      help='With --gate, require a touched task and distinct pinned primary and eval scripts per automated criterion')
    lint.add_argument('--allow-protected', action='store_true',
                      help='With --gate, explicitly permit changes to [integration].protected_paths')
    lint.add_argument('--disallow-scope-overlap', action='store_true',
                      help='With --gate, fail if concurrent in_progress non-ancestor tasks share overlapping scope')
    lint.add_argument('--base-ref',
                      help='With --gate, trusted integration base ref from CI (overrides config.toml integration.base_ref)')
    lint.add_argument('--online', action='store_true', help='With --gate, observe completed GitHub Actions via GET')
    target = lint.add_mutually_exclusive_group()
    target.add_argument('--github-push', metavar='OWNER/REPO@BRANCH', help='Require the current pushed HEAD')
    target.add_argument('--github-pr', metavar='OWNER/REPO#N', help='Require an open same-repo PR and --base-ref SHA')
    lint.add_argument('--require-workflow', action='append', metavar='FILE.yml',
                      help='Required workflow filename under .github/workflows (repeatable)')
    lint.add_argument('--public', action='store_true', help='Explicit anonymous GitHub Actions GETs without a token')
    lint.add_argument('--require-ci-checks', metavar='WORKFLOW.yml:JOB',
                      help='Require a successful GitHub step for each configured check')
    lint.add_argument('--approved-ci', metavar='SHA256', help='Externally reviewed ci-plan fingerprint')
    task = commands.add_parser('task', help='Explicit local execution lifecycle; never platform approval or assignment')
    task_commands = task.add_subparsers(dest='task_command', required=True)
    task_commands.add_parser('list', help='Read task relationships and recorded/current completion separately')
    task_create = task_commands.add_parser('create', help='Create a planning task from an existing contract')
    task_create.add_argument('--task', required=True)
    task_create.add_argument('--contract', required=True)
    task_create.add_argument('--parent', help='Existing lifecycle task, e.g. local:parent')
    task_create.add_argument('--offline', action='store_true')
    for name in ('start', 'pause', 'finish', 'complete', 'reopen', 'archive'):
        command = task_commands.add_parser(name, help='Clear only this session binding' if name == 'finish' else name + ' local execution')
        if name == 'start':
            command.add_argument('--session', dest='start_session', help='Adopt this task in the named session')
        if name != 'finish':
            command.add_argument('--task')
        if name == 'complete':
            command.add_argument('--reviewed', action='append', default=[], help='Explicitly attested text-only acceptance ID; does not override failed checks')
            command.add_argument('--review-evidence', action='append', default=[], help='Repository-relative actual review evidence; a local observation, not authenticated approval')
    ws = commands.add_parser('workspace', help='Inspect, audit or explicitly create an isolated worktree')
    ws_commands = ws.add_subparsers(dest='workspace_command', required=True)
    inspect = ws_commands.add_parser('inspect')
    inspect.add_argument('--scope', action='append', default=[])
    audit = ws_commands.add_parser('audit', help='Read-only classification of all Git worktrees and workflow bindings')
    audit.add_argument('--base-ref', help='Base ref for merged checks; defaults to integration.base_ref')
    create = ws_commands.add_parser('create')
    create.add_argument('--path', required=True)
    create.add_argument('--branch', required=True)
    mutation = create.add_mutually_exclusive_group()
    mutation.add_argument('--apply', action='store_true')
    mutation.add_argument('--dry-run', action='store_true')
    verify = commands.add_parser('verify', help='Preview checks or explicitly execute an approved policy')
    verify.add_argument('--check', action='append', default=[],
                        help='Select a registered check; repeat for several. Omit to select all registered checks')
    verify.add_argument('--tier', choices=policy.CHECK_TIERS,
                        help='Select checks by feedback-loop tier (fast = tier="fast" only; full = all registered checks)')
    verify.add_argument('--layer', dest='layers', action='append', choices=policy.CHECK_LAYERS, default=[],
                        help='Select checks by declared verification layer; repeatable')
    verify.add_argument('--execute', action='store_true')
    verify.add_argument('--pending', action='store_true', help='Omit current, unambiguous hermetic passes only')
    verify.add_argument('--affected', action='store_true',
                        help='Select early feedback from declared file inputs and affected_by relationships')
    verify.add_argument('--next-pending', action='store_true',
                        help='After fast or affected checks pass, preview all pending checks without running them')
    verify.add_argument('--approved-plan', help='Exact plan_sha256 from the --pending or --affected preview')
    verify.add_argument('--summary', action='store_true', help='With --execute, emit a one-line result without snapshots, argv or log tails')
    verify.add_argument('--approved-policy')
    verify.add_argument('--online', action='store_true', help='Read the current platform operator before executing checks')
    verify.add_argument('--task', help='Record shareable evidence for this task; default is the current task')
    transfer = commands.add_parser('handoff', help='Generate local handoff drafts; publishing is unsupported')
    transfer.add_argument('--draft', action='store_true')
    transfer.add_argument('--publish', action='store_true', help='Unsupported; fails without sending a request')
    transfer.add_argument('--task', help='local:slug, issue:N or pr:N; default is the current task')
    transfer.add_argument('--done', action='append', default=[])
    transfer.add_argument('--remaining', action='append', default=[])
    transfer.add_argument('--next', dest='next_steps', action='append', default=[])
    transfer.add_argument('--guardrail', dest='guardrails', action='append', default=[],
                          help='Permanent deterministic check/test/lint added to prevent defect recurrence; repeatable')
    transfer.add_argument('--proof', dest='proof_files', action='append', default=[],
                          help='Repository-relative committable desensitized proof artifact file to hash-bind; repeatable')
    transfer.add_argument('--review-by',
                          help='Independent reviewer session ID or handle (must differ from authoring --session)')
    transfer.add_argument('--review-notes', dest='review_notes', action='append', default=[],
                          help='Repository-relative committable independent review notes file to hash-bind; repeatable')
    transfer.add_argument('--online', action='store_true')
    return cli


def project_entries(root, identity):
    """Only inspect project-specific discovery paths, not unrelated user profiles/accounts."""
    entries = []
    paths = [(root / directory / 'skills' / name, hosts)
             for directory, hosts in (('.agents', ['codex', 'pi']), ('.claude', ['claude']))
             for name in ('workflow-craft', 'team-workflow-craft')]
    for path, hosts in paths:
        directory = path.relative_to(root).parts[0]
        # Parent links must not turn a project-only check into a global profile scan.
        linked = any(part.is_symlink() for part in (root / directory, path.parent, path))
        entry = dict(path=str(path), hosts=hosts, exists=path.exists(), symlink=linked,
                     is_current=not linked and path.resolve() == policy.SKILL_ROOT.resolve())
        if linked:
            entry['matches_runtime'] = False
        elif path.exists():
            try:
                entry['matches_runtime'] = (path.name == 'workflow-craft' and policy.runtime_identity(path) == identity)
            except (WorkflowError, OSError):
                entry['matches_runtime'] = False
        entries.append(entry)
    return entries


def _launcher():
    """File hashes do not say whether a checkout preserved the POSIX execute bit."""
    if os.name != 'posix':
        return dict(status='use_python', entry='scripts/wc.py')
    if not os.access(policy.SKILL_ROOT / 'wc', os.X_OK):
        return dict(status='not_executable', entry='scripts/wc.py')
    return dict(status='executable', entry='wc')


def local_doctor(root):
    """Member setup check before or after init; never contacts the platform or runs project checks."""
    try:
        state = layout.directory(root)
    except WorkflowError:
        return dict(status='attention_required', project_config='unsafe_path',
                    next_steps=['resolve_workflow_directory_conflict_or_unsafe_path'], host_loading='unverified')
    member = actors.member_name(root)
    config_path, lock_path = state / 'config.toml', state / 'toolchain.lock.json'
    identity = policy.runtime_identity()
    integrity = policy.installation_integrity()
    entries = project_entries(root, identity)
    config_status, lock_status = 'missing', 'missing'
    loaded_config = None
    mode = modes.describe()
    if (state.is_symlink() or (state.exists() and not state.is_dir())
            or config_path.is_symlink() or lock_path.is_symlink()):
        config_status, lock_status = 'unsafe_path', 'not_checked'
    else:
        if config_path.exists():
            try:
                loaded_config = policy.load(root)[0]
                mode = modes.describe(loaded_config)
                config_status = 'valid'
            except (WorkflowError, OSError, ValueError, KeyError, TypeError):
                config_status = 'invalid'
        if lock_path.exists():
            try:
                lock_status = policy.lock_status(root)['status']
            except (WorkflowError, OSError, ValueError, KeyError, TypeError):
                lock_status = 'invalid'
    verification = {'posix': 'posix_process_group', 'nt': 'windows_job_object'}.get(os.name, 'unsupported')
    base_ref = dict(status='not_checked')
    advisories = []
    if loaded_config is not None:
        configured = loaded_config['integration']['base_ref']
        advisories = gates.guardrail_advisories(root, loaded_config)
        try:
            base_ref = dict(status='resolved', configured=configured,
                            resolved=workspace.resolve_base(root, configured)[1])
        except WorkflowError:
            base_ref = dict(status='unresolved', configured=configured)
    entry_drift = integrity in ('mismatch', 'invalid_marker') or any(
        row.get('matches_runtime') is False for row in entries)
    next_steps = []
    if config_status == 'missing':
        next_steps.append('choose_development_mode')
    elif config_status != 'valid':
        mode = dict(status='unavailable', current=None)
    if member['status'] != 'available':
        next_steps.append('configure_member_name')
        member['message'] = actors.MEMBER_NAME_PROMPT
    if config_status != 'valid':
        next_steps.append('initialize_project' if config_status == 'missing' else 'review_project_config')
    if lock_status != 'matched':
        next_steps.append('review_toolchain_lock')
    if entry_drift:
        next_steps.append('review_project_installation')
    if base_ref['status'] == 'unresolved':
        next_steps.append('fetch_or_fix_integration_base_ref')
    if verification == 'unsupported':
        next_steps.append('qualify_native_process_tree_verification')
    next_steps.append('confirm_skill_loading_in_new_session')
    attention = (member['status'] != 'available' or config_status != 'valid'
                 or lock_status != 'matched' or verification == 'unsupported' or entry_drift
                 or base_ref['status'] == 'unresolved')
    return dict(status='attention_required' if attention else 'ok', scope='member_local_preflight',
                project=str(root), python=sys.version.split()[0], git=shutil.which('git'), os=sys.platform,
                project_config=config_status, base_ref=base_ref, toolchain=dict(status=lock_status), runtime=identity,
                installation_integrity=integrity, project_entries=entries, launcher=_launcher(),
                member=member, development_mode=mode,
                verification=dict(implementation=verification),
                guardrail_advisories=advisories,
                host_loading='unverified', platform=dict(status='not_requested'), next_steps=next_steps)


def doctor(root, config, policy_hash, online, session=None):
    lock = policy.lock_status(root)
    code = workspace.inspect(root, config['integration']['base_ref'])
    code['repository_identity'] = workspace.repository_identity(config, code)
    integrity = policy.installation_integrity()
    actor = actors.snapshot(root, config, online)
    report = dict(status='ok' if lock['status'] == 'matched' else 'attention_required',
                  python=sys.version.split()[0], git=shutil.which('git'), runtime_path=str(policy.SKILL_ROOT),
                  toolchain=lock, policy_sha256=policy_hash, workspace=code, binding=context.binding(root, session),
                  host_loading='unverified', server_gates='unverified', platform=dict(status='not_requested'),
                  installation_integrity=integrity, actor=actor, launcher=_launcher())
    report['development_mode'] = modes.describe(config)
    report['guardrail_advisories'] = gates.guardrail_advisories(root, config)
    if actor['git']['status'] != 'available':
        report['status'] = 'attention_required'
    report['project_entries'] = project_entries(root, lock['actual'])
    for entry in report['project_entries']:
        if entry.get('matches_runtime') is False or entry['symlink']:
            report['status'] = 'attention_required'
    if integrity in ('mismatch', 'invalid_marker') or code['repository_identity'] == 'mismatch':
        report['status'] = 'attention_required'
    report['discovery_scope'] = 'project paths only; global same-name conflicts and live loading unverified'
    if online and not config.get('coordination'):
        report['platform'] = dict(status='not_configured')
    elif online:
        api = context.provider(config)
        platform = {key: context.observe(call) for key, call in (
            ('repository', api.get_repository), ('version', api.get_version))}
        platform['identity'] = actor['platform']
        # User/repository payloads may contain private metadata unrelated to diagnosis.
        repo_fields = ('path', 'visibility_level') if config['coordination']['provider'] == 'cnb' else ('full_name', 'default_branch')
        for key, fields in [('repository', repo_fields),
                            ('version', ('version',))]:
            if platform[key].get('data'):
                platform[key]['data'] = {field: platform[key]['data'].get(field) for field in fields}
        report['platform'] = platform
        if any(row['status'] != 'observed' for key, row in platform.items()
               if not (key == 'version' and config['coordination']['provider'] in ('cnb', 'github')
                       and row['status'] == 'unsupported')):
            report['status'] = 'attention_required'
    return report


def _dispatch_task_command(root, config, policy_hash, args, session):
    if args.task_command == 'list':
        return lifecycle.listing(root, config, policy_hash)
    if args.task_command == 'create':
        return lifecycle.create(root, config, policy_hash, args.task, args.contract, args.parent, session, args.offline)
    return lifecycle.transition(root, config, policy_hash, args.task_command, getattr(args, 'task', None),
                                session, getattr(args, 'reviewed', ()), getattr(args, 'review_evidence', ()))


def _dispatch_workspace_command(root, config, args, session):
    if args.workspace_command == 'inspect':
        return dict(**workspace.inspect(root, config['integration']['base_ref'], args.scope),
                    binding=context.binding(root, session))
    if args.workspace_command == 'audit':
        return workspace.audit(root, args.base_ref or config['integration']['base_ref'])
    return workspace.create(root, args.path, args.branch, config['integration']['base_ref'], args.apply)


def _run_configured(root, config, policy_hash, args, session):
    if args.command == 'doctor':
        return doctor(root, config, policy_hash, args.online, session)
    if args.command == 'task':
        return _dispatch_task_command(root, config, policy_hash, args, session)
    if args.command == 'workspace':
        return _dispatch_workspace_command(root, config, args, session)
    if args.command == 'contract':
        return context.init_contract(
            root, config, args.output, args.goal, args.scope, args.non_goals,
            args.checked_acceptance, args.acceptance, args.contract_refs, args.dependencies,
            args.integrator, args.complexity, args.risk, locked_paths=args.locked_paths, apply=args.apply, examples=args.example,
        )
    if args.command == 'prepare':
        return context.prepare(root, config, policy_hash, args.task, args.contract, args.offline, args.rebind,
                               args.update_contract, session)
    if args.command == 'resume':
        adaptive = args.adaptive is not None
        view = tasks.resume(root, config, policy_hash, policy.runtime_identity(), context.binding(root, session),
                            args.task, session, brief=args.brief, focus=args.focus or args.card,
                            track_context=adaptive or args.delta is not None,
                            track_card=adaptive or args.if_changed is not None)
        view['development_mode'] = modes.describe(config)
        if adaptive:
            return card.adaptive(view, args.adaptive, root)
        return card.render(view, args.delta, if_changed=args.if_changed) if args.card else view
    if args.command == 'ci-plan':
        if config.get('coordination', {}).get('provider') != 'github':
            raise WorkflowError('ci-plan requires GitHub coordination')
        return ci_checks.plan(root, config, policy_hash, *ci_checks.selector(args.selector),
                              workspace.resolve(root, 'HEAD'))
    if args.command == 'check':
        target = actions.requested(config, args)
        result = tasks.check(root, config, args.task, gate=args.gate, require_task=args.require_task,
                           require_independent=args.require_independent,
                           allow_protected=args.allow_protected,
                           disallow_scope_overlap=args.disallow_scope_overlap,
                           base_ref=args.base_ref, policy_hash=policy_hash)
        return actions.enforce(root, config, target, result, policy_hash) if target else result
    if args.command == 'verify':
        if args.summary and args.next_pending:
            raise WorkflowError('--next-pending shows full commands and cannot be combined with --summary')
        if args.summary and not args.execute:
            raise WorkflowError('--summary requires --execute; preview the complete checks before approval')
        result = evidence.verify(root, config, policy_hash, args.check, args.execute, args.approved_policy, args.online,
                                 args.task, session, tier=args.tier, layers=args.layers,
                                 pending=args.pending, approved_plan=args.approved_plan, next_pending=args.next_pending,
                                 affected=args.affected)
        return evidence.execution_summary(result) if args.summary else result
    return handoff.draft(root, config, policy_hash, args.task, args.done, args.remaining, args.next_steps, args.online,
                         session, guardrails=args.guardrails, proof_files=args.proof_files,
                         review_by=args.review_by, review_notes=args.review_notes)


def run(args):
    if args.command == 'resume':
        card.validate_reuse(enabled=args.card, delta=args.delta, if_changed=args.if_changed, adaptive=args.adaptive)
    if args.command == 'handoff' and args.publish:
        raise WorkflowError('Publishing is unsupported; share reviewed drafts through the configured platform manually')
    root = workspace.root_for(Path(args.project))
    if args.command == 'entry':
        return entry.select(root, args.host, apply=args.apply)
    if entry.is_global():
        selection = entry.select(root)
        if not (args.command == 'doctor' and args.local and selection['action'] == 'pin_project_runtime'):
            return dict(selection, status='attention_required', next_steps=['use_project_runtime_or_entry'])
    adoption = getattr(args, 'start_session', None)
    if adoption is not None and args.session is not None and args.session != adoption:
        raise WorkflowError('Conflicting --session values for task start')
    session = sessions.selected(args.session if adoption is None else adoption)
    if args.command == 'doctor' and args.local:
        return local_doctor(root)
    if args.command == 'migrate':
        return migration.migrate(root, args.apply, args.approved_inventory)
    if args.command == 'init':
        if args.mode is None:
            return dict(status='attention_required', development_mode=modes.describe(), applied=False,
                        next_steps=['choose_development_mode'])
        if args.base_ref == 'HEAD':
            base_ref = workspace.resolve(root, 'HEAD')
        else:
            base_ref = args.base_ref or ('origin/main' if args.base_url else workspace.resolve(root, 'HEAD'))
        policy.validate_base_ref(base_ref)
        workspace.resolve_base(root, base_ref)
        return policy.init(root, args.base_url, args.repository, base_ref, args.workflow_owner,
                           args.apply, args.provider, args.mode)
    if args.command in ('resume', 'mode') and not (layout.directory(root) / 'config.toml').exists():
        return local_doctor(root)
    if args.command == 'mode':
        return modes.change(root, args.selected_mode, apply=args.apply, approved_policy=args.approved_policy,
                            provider=args.provider, base_url=args.base_url, repository=args.repository)
    config, policy_hash = policy.load(root)
    return _run_configured(root, config, policy_hash, args, session)


def _json_line(result):
    # UTF-8 pipes can carry the original text. Keep JSONL delimiters and
    # surrogate-escaped Git filenames representable even on strict streams.
    encoding = (getattr(sys.stdout, 'encoding', None) or '').lower().replace('-', '').replace('_', '')
    line = json.dumps(result, ensure_ascii=encoding != 'utf8', separators=(',', ':'))
    line = line.translate({0x85: '\\u0085', 0x2028: '\\u2028', 0x2029: '\\u2029'})
    return line.encode('utf-8', 'backslashreplace').decode('utf-8')


def main():
    try:
        args = parser().parse_args()
        result = run(args)
        if ((args.command == 'resume' and (args.compact or args.brief or args.focus or args.card))
                or (args.command == 'verify' and args.summary)):
            print(_json_line(result))
        else:
            print(json.dumps(result, ensure_ascii=True, indent=2))
        if result.get('kind') == 'VerificationEvidence' and result['status'] != 'passed':
            return 1
        if result.get('status') == 'attention_required':
            return 1
        return 0
    except (WorkflowError, ProviderError) as exc:
        print(json.dumps(dict(error=getattr(exc, 'code', 'workflow_error'), message=str(exc))))
        return 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # Do not echo arbitrary config, remote response or command output on malformed input.
        print(json.dumps(dict(error='invalid_input_or_state', message=type(exc).__name__)))
        return 2
    except KeyboardInterrupt:
        print(json.dumps(dict(error='cancelled', message='Operation cancelled')))
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
