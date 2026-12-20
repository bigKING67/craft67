"""Execute explicitly approved checks and bind results to observable code state."""
from contextlib import contextmanager
import hashlib
from dataclasses import dataclass
import os
import re
import signal
import subprocess
import threading
import time

from . import actors, example_checks, failure_signals, incremental, negative_controls, records, task_history, tasks, unittest_report
from .context import binding
from . import gates, preservation, regression, round_history, sessions
from .models import WorkflowError, canonical, digest, envelope, local_target, now, relative_path, save_local, task_ref, task_label
from .policy import CHECK_LAYERS, CHECK_TIERS, _SECRET_ENV_RE, load, require_lock, runtime_identity
from .workspace import code_identity, inspect, require_settled


_TERMINATE_GRACE_SECONDS = 20
_TAIL_RING_CAP = 16384
_TAIL_MAX_BYTES = 8192
_TAIL_MAX_LINES = 80
_CIRCUIT_BREAKER_THRESHOLD = 3
# Consume whole quoted values including spaces, delimiters and escaped quotes.
# For an unterminated quote, suppress the rest of the line.
_SECRET_VALUE = r'''("(?:\\.|[^"\\\r\n])*"?|'(?:\\.|[^'\\\r\n])*'?|[^\s'",;{}()\[\]]+)'''
_PEM_PATTERNS = (
    (re.compile(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----'), '[REDACTED PRIVATE KEY]'),
    (re.compile(r'\A[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----'), '[REDACTED PRIVATE KEY]'),
    (re.compile(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*\Z'), '[REDACTED PRIVATE KEY]'),
)
# A capturing group identifies just the sensitive value. Without one, mask the whole match.
_REDACT_PATTERNS = (
    (re.compile(r'(?i)["\']?Authorization["\']?\s*[:=]\s*["\']?(?:Bearer|Basic|Token)\s+([^\s\'",;]+)'), '[REDACTED]'),
    (re.compile(r'(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{8,})'), '[REDACTED]'),
    (re.compile(r'[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:([^@\s/]+)@'), '[REDACTED]'),
    (re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr|glpat|xox[baprs])[A-Za-z0-9_-]{8,}\b'), '[REDACTED]'),
    (re.compile(r'\b(?:github_pat_[A-Za-z0-9_]{12,}|sk(?:_live|_test)?-[A-Za-z0-9_-]{12,}|sk_(?:live|test)_[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{20,}|A(?:KIA|SIA)[0-9A-Z]{12,})\b'), '[REDACTED]'),
    (re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b'), '[REDACTED JWT]'),
    (
        re.compile(
            r'(?i)(?<![A-Za-z0-9_.-])["\']?(?:[A-Za-z0-9_.-]*(?:token|secret|password|passwd|api[_-]?key|private[_-]?key|'
            r'signing[_-]?key|encryption[_-]?key|access[_-]?key|ssh[_-]?key|credential|auth(?:_token)?|cookie|jwt))'
            r'["\']?\s*[:=]\s*' + _SECRET_VALUE
        ),
        '[REDACTED]',
    ),
    (
        re.compile(r'(?<![A-Z0-9_])["\']?[A-Z][A-Z0-9_]*_KEY["\']?\s*[:=]\s*' + _SECRET_VALUE),
        '[REDACTED]',
    ),
)


def _env_secret_values(environ):
    values = []
    for key, val in environ.items():
        if not isinstance(val, str):
            continue
        if val and (_SECRET_ENV_RE.search(key) or key.upper().endswith('_KEY')):
            values.append(val)
    return sorted(set(values), key=len, reverse=True)


def redact_failure_text(text, extra_secrets=()):
    for pattern, replacement in _PEM_PATTERNS:
        text = pattern.sub(replacement, text)
    # Find spans on the same input. Replacing a short secret such as "ss" first
    # would corrupt "password=" and hide it from the key/value recognizer.
    spans = []
    for pattern, replacement in _REDACT_PATTERNS:
        for match in pattern.finditer(text):
            spans.append((*match.span(pattern.groups), replacement))
    for secret in filter(None, extra_secrets):
        start = text.find(secret)
        while start != -1:
            spans.append((start, start + len(secret), '[REDACTED]'))
            start = text.find(secret, start + 1)
    parts, cursor = [], 0
    for start, end, replacement in sorted(spans):
        if start >= cursor:
            parts.extend((text[cursor:start], replacement))
        cursor = max(cursor, end)
    return ''.join([*parts, text[cursor:]])


class _EphemeralTailBuffer:
    """Bounded in-memory tail buffer; never written to local or committed evidence files."""

    def __init__(self, extra_secrets=()):
        self._buf = bytearray()
        self._total = 0
        self._secrets = tuple(extra_secrets)

    def feed(self, block):
        self._total += len(block)
        self._buf.extend(block)
        if len(self._buf) > _TAIL_RING_CAP:
            del self._buf[:-_TAIL_RING_CAP]

    def attach(self, result):
        if result.get('status') == 'passed' or not self._buf:
            return
        raw_text = bytes(self._buf).decode('utf-8', errors='replace')
        redacted = redact_failure_text(raw_text, self._secrets)
        lines = redacted.splitlines()
        line_truncated = len(lines) > _TAIL_MAX_LINES
        clipped = '\n'.join(lines[-_TAIL_MAX_LINES:])
        encoded = clipped.encode('utf-8')
        byte_truncated = len(encoded) > _TAIL_MAX_BYTES or self._total > len(self._buf)
        if len(encoded) > _TAIL_MAX_BYTES:
            clipped = encoded[-_TAIL_MAX_BYTES:].decode('utf-8', errors='ignore')
        result['_ephemeral_tail'] = dict(
            redacted_tail=clipped,
            truncated=bool(line_truncated or byte_truncated),
            total_output_bytes=self._total,
            persisted=False,
        )


def _stop(process, job=None):
    posix = job is None and os.name == 'posix'
    # Once cleanup starts, a second Ctrl-C must not interrupt the bounded wait.
    restore = posix and threading.current_thread() is threading.main_thread()
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN) if restore else None
    try:
        if job is not None:
            job.stop()
        elif posix:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            deadline = time.monotonic() + _TERMINATE_GRACE_SECONDS
            while True:
                process.poll()  # Reap the leader, but still wait for its group.
                if not _group_alive(process):
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    break
                time.sleep(min(.05, remaining))
        else:
            process.kill()
        process.wait(timeout=5)
    finally:
        if restore:
            signal.signal(signal.SIGINT, previous)


def _group_alive(process, job=None):
    if job is not None:
        return job.settled_alive()
    if os.name != 'posix':
        return None
    try:
        os.killpg(process.pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        # A denied existence probe does not establish that the group is gone.
        return True


def _build_check_env(check, token_env, identity_token_env):
    # Windows environment names are case-insensitive, even after copying to a dict.
    def key(name):
        return name.upper() if os.name == 'nt' else name

    stripped = {token_env, identity_token_env, 'TWC_CNB_TOKEN', 'TWC_GITEA_TOKEN',
                'TWC_CNB_IDENTITY_TOKEN', 'TWC_GITHUB_TOKEN', 'WC_CNB_TOKEN', 'WC_GITEA_TOKEN',
                'WC_CNB_IDENTITY_TOKEN', 'WC_GITHUB_TOKEN'}
    stripped = {key(name) for name in stripped if name}
    env = {key(k): v for k, v in os.environ.items() if key(k) not in stripped}
    env.update((key(k), v) for k, v in (check.get('env') or {}).items() if key(k) not in stripped)
    return env


@contextmanager
def _defer_startup_interrupt():
    """Keep ownership of a launching group until both cleanup handles are available."""
    if (os.name != 'posix' or threading.current_thread() is not threading.main_thread()
            or signal.getsignal(signal.SIGINT) is not signal.default_int_handler):
        yield
        return
    pending = False

    def defer(signum, frame):
        nonlocal pending
        pending = True

    # A caught signal (unlike SIG_IGN or a blocked mask) resets on exec.
    previous = signal.signal(signal.SIGINT, defer)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)
        if pending:
            raise KeyboardInterrupt


def _spawn_check_process(argv, cwd, env):
    if os.name == 'nt':
        from .windows_job import WindowsJob
        job = WindowsJob()
        return job.start(argv, cwd=cwd, env=env), job
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               start_new_session=os.name == 'posix')
    return process, None


def _await_process_tree(process, job, reader, timeout_seconds, result, *, control=False):
    try:
        result['exit_code'] = process.wait(timeout=timeout_seconds)
        result['status'] = 'passed' if result['exit_code'] == 0 else 'failed'
        if job is not None:
            result.update(job.outcome())
    except subprocess.TimeoutExpired:
        result.update(status='incomplete', reason='timeout')
        _stop(process, job)
        result['exit_code'] = process.returncode
    except KeyboardInterrupt:
        result.update(status='incomplete', reason='cancelled')
        _stop(process, job)
        result['exit_code'] = process.returncode
    alive = _group_alive(process, job)
    must_settle = result['status'] == 'passed' or (control and result['status'] == 'failed')
    if alive is True:
        if must_settle:
            result.update(status='incomplete', reason='child_process_still_running')
        _stop(process, job)
    elif alive is None and must_settle:
        result.update(status='incomplete', reason='process_tree_completion_unverified')
    reader.join(timeout=2)
    if reader.is_alive():
        # A descendant retained stdout after the parent exited. Do not certify completion.
        result.update(status='incomplete', reason='child_process_output_still_open')
        _stop(process, job)
        reader.join(timeout=2)


def _abort_execution(process, job, reader, result, error):
    if process is None and isinstance(error, FileNotFoundError):
        result.update(status='not_run', reason='executable_or_cwd_missing')
        return
    cancelled = isinstance(error, KeyboardInterrupt)
    result.update(status='incomplete', reason='cancelled' if cancelled else 'execution_error')
    if process is None:
        return
    try:
        _stop(process, job)
        if cancelled:
            result['exit_code'] = process.returncode
        if reader is not None and reader.is_alive():
            reader.join(timeout=2)
    except (OSError, subprocess.SubprocessError):
        result.update(reason='process_cleanup_failed')


def _observer(env, check, examples, probe):
    if 'preserve' in check:
        if probe is None:
            raise WorkflowError('preserve requires two bound executions')
        probe.configure(env)
        return probe
    if 'example_adapter' in check and not examples:
        raise WorkflowError('Example adapter requires bound public examples')
    return example_checks.Observation(examples, env) if examples else None


def execute(root, name, check, token_env, identity_token_env=None, *, control=None, examples=None, probe=None):
    started = now()
    start = time.monotonic()
    output_hash = hashlib.sha256()
    tail = _EphemeralTailBuffer(_env_secret_values(os.environ))
    env = _build_check_env(check, token_env, identity_token_env)
    summary = unittest_report.Summary() if 'unittest_min_passed' in check and control is None else None
    observation = _observer(env, check, examples, probe)
    output_size = 0
    reader_failed = False

    def drain(stream):
        nonlocal output_size, reader_failed
        try:
            for block in iter(lambda: stream.read(65536), b''):
                output_size += len(block)
                output_hash.update(block)
                if observation:
                    observation.feed(block)
                else:
                    tail.feed(block)
                if summary is not None:
                    summary.feed(block)
        except OSError:
            reader_failed = True

    result = dict(check=name, argv=check['argv'], cwd=check.get('cwd', '.'),
                  started_at=started, ended_at=None, exit_code=None, status='not_run',
                  reason=None, log_ref=None, output_retention='digest_only')
    for meta_key in ('layer', 'tier', 'hermetic'):
        if meta_key in check:
            result[meta_key] = check[meta_key]
    if negative_controls.cases(check):
        env.pop(negative_controls.ENV, None)
        if control is not None and 'regression' not in check:
            env[negative_controls.ENV] = control
    process, reader, job = None, None, None
    try:
        cwd = relative_path(root, result['cwd'], must_exist=True)
        with _defer_startup_interrupt():
            process, job = _spawn_check_process(check['argv'], cwd, env)
            reader = threading.Thread(target=drain, args=(process.stdout,), daemon=True)
            try:
                reader.start()
            except RuntimeError as exc:
                # A thread resource failure still leaves a live process to reap.
                raise OSError('check output reader could not start') from exc
        _await_process_tree(process, job, reader, check.get('timeout_seconds', 300), result,
                            control=control is not None)
        if reader_failed:
            result.update(status='incomplete', reason='output_read_failed')
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        _abort_execution(process, job, reader, result, exc)
    finally:
        if job is not None:
            try:
                job.close()
            except OSError:
                result.update(status='incomplete', reason='process_cleanup_failed')
        if process is not None and process.stdout is not None and (reader is None or not reader.is_alive()):
            process.stdout.close()
    result.update(ended_at=now(), duration_seconds=round(time.monotonic() - start, 3),
                  output_sha256=output_hash.hexdigest(), output_bytes=output_size)
    if summary is not None:
        summary.apply(result, check['unittest_min_passed'])
    if observation:
        observation.apply(result)
    else:
        tail.attach(result)
    if result['status'] == 'failed' and result['reason'] is None and '_ephemeral_tail' in result:
        result['reason'] = failure_signals.output_signal(result['_ephemeral_tail']['redacted_tail'])
    return result


def select_checks(checks, selected=(), tier=None, layers=()):
    if selected and (tier or layers):
        raise WorkflowError('Use either --check or --tier/--layer selection, not both')
    if selected:
        names = list(selected)
        if len(set(names)) != len(names) or set(names) - set(checks):
            raise WorkflowError('Unknown or duplicate check selection')
        return names
    if tier is not None and tier not in CHECK_TIERS:
        raise WorkflowError('Check tier must be fast or full')
    wanted_layers = set(layers)
    if wanted_layers - set(CHECK_LAYERS):
        raise WorkflowError('Unknown check layer selection')
    names = [
        name for name, cfg in checks.items()
        if (tier != 'fast' or cfg.get('tier') == 'fast')
        and (not wanted_layers or cfg.get('layer') in wanted_layers)
    ]
    if (tier or wanted_layers) and not names:
        raise WorkflowError('No configured checks match the requested --tier/--layer filter')
    return names


def _preview(config, policy_hash, selected=(), tier=None, layers=()):
    checks = config.get('checks', {})
    names = select_checks(checks, selected=selected, tier=tier, layers=layers)
    plan = dict(status='not_run', policy_sha256=policy_hash, checks={name: checks[name] for name in names},
                side_effects='executes project code; may write files, use network/services or databases',
                approval='--execute --approved-policy <exact policy_sha256>')
    if any(c.get('example_adapter') for c in plan['checks'].values()):
        plan['example_protocol'] = 'Task-bound public inputs in WC_EXAMPLE_INPUTS (JSON array). Emit one exact UTF-8 line per input.'
    if tier is not None:
        plan['selected_tier'] = tier
    if layers:
        plan['selected_layers'] = list(dict.fromkeys(layers))
    return plan


def verify(root, config, policy_hash, selected=(), execute_commands=False, approved_policy=None, online=False,
           task=None, session=None, tier=None, layers=(), *, pending=False, approved_plan=None, next_pending=False,
           affected=False):
    if affected and (pending or selected or tier or layers):
        raise WorkflowError('--affected selects from all checks and cannot be combined with other selectors')
    if next_pending and (not execute_commands or (tier != 'fast' and not affected) or pending):
        raise WorkflowError('--next-pending requires --execute with --tier fast or --affected, without --pending')
    plan = _preview(config, policy_hash, selected, tier, layers)
    if affected:
        plan['selection_mode'] = 'affected'
    if approved_plan is not None and not ((pending or affected) and execute_commands):
        raise WorkflowError('--approved-plan requires --execute with --pending or --affected')
    if not execute_commands and not (pending or affected):
        return negative_controls.preview(plan)
    if not plan['checks']:
        raise WorkflowError('No approved checks configured; an empty check set cannot pass')
    if not execute_commands:
        return _prepare_run(root, config, plan, task, session, online, planned=True).plan
    if approved_policy != policy_hash:
        raise WorkflowError('Execution requires explicit approval of the current policy_sha256')
    if (pending or affected) and not approved_plan:
        flag = '--affected' if affected else '--pending'
        raise WorkflowError(f'Preview {flag} and supply --approved-plan <plan_sha256> before execution')
    with sessions.workspace_lock(root):
        return _verify(root, config, plan, online, task, session, approved_plan, next_pending)


def _resolve_verify_context(root, config, before, task, session):
    bound = binding(root, session)
    if bound:
        ref = bound.get('task_ref')
        if ref != task_ref(config, task_label(ref)):
            raise WorkflowError('Task binding belongs to another platform/repository; prepare with explicit --rebind')
    ref = tasks.current(root, config, task, bound, before, session)[0]
    if task and bound and bound.get('task_ref') != ref:
        raise WorkflowError('Requested task does not match the current workspace task binding')
    task_record = tasks.load(root, ref) if ref else None
    if ref:
        task_history.require_current(root, [(ref, task_record)])
    tasks.require_current_binding(bound, task_record)
    if task_record and task_record.get('execution'):
        sessions.require(session)
        if not bound or bound.get('task_ref') != ref or task_record['execution']['state'] != 'in_progress':
            raise WorkflowError('Start the lifecycle task in this session before recording verification')
    if task_record:
        tasks.preflight(root, ref)  # Fail before executing if the summary cannot be committed.
    return bound, ref, task_record


def _invoke(root, name, check, token_env, identity_token_env, snapshots, case=None, *, probe=None):
    if snapshots is None:
        if case is None:
            return execute(root, name, check, token_env, identity_token_env)
        return execute(root, name, check, token_env, identity_token_env, control=case)
    result = None
    try:
        with snapshots.directory(historical=case is not None) as directory:
            result = execute(directory, name, check, token_env, identity_token_env, control=case,
                             **({'probe': probe} if probe is not None else {}))
    except (OSError, WorkflowError):
        if result is None:
            raise
        # Preserve the observed failure even if validating or cleaning up the copy failed.
        result.update(status='incomplete', reason='regression_input_or_cleanup_failed')
    return result


def _run_controls(root, check, token_env, identity_token_env, result, record, observe_drift, snapshots):
    for case in negative_controls.cases(check):
        attempt = _invoke(root, result['check'], check, token_env, identity_token_env, snapshots, case)
        row = negative_controls.receipt(case, attempt)
        if snapshots is not None:
            row['regression'] = snapshots.receipt
        result.setdefault('negative_controls', []).append(row)
        result['ended_at'] = attempt['ended_at']
        result['duration_seconds'] = round(result['duration_seconds'] + attempt['duration_seconds'], 3)
        observe_drift()
        reason = negative_controls.reason(row)
        if reason or record['drift']:
            result.update(status='incomplete', reason=reason or 'negative_control_incomplete')
            break


def _require_current_examples(root, task):
    if tasks.stale_sources(root, task) or gates.stale_locked_paths(root, task):
        raise WorkflowError('Public example sources or locks changed, or preservation inputs are stale. Review the contract and prepare --update-contract')


def _run_verify_checks(root, config, inputs, record, observe_drift):
    checks, prior = inputs.plan['checks'], inputs.heads
    names = list(checks)
    examples = example_checks.bindings(inputs.task)
    source = config.get('coordination', {})
    token_env = source.get('token_env', f'TWC_{source.get("provider", "local").upper()}_TOKEN')
    identity_token_env = source.get('identity_token_env')
    for name in names:
        check = checks[name]
        snapshots = regression.capture(root, check, inputs.task) if 'regression' in check or 'preserve' in check else None
        if snapshots and snapshots.receipt != inputs.plan['regression_inputs'][name]:
            raise WorkflowError('regression inputs changed before execution')
        if 'preserve' in check:
            result = preservation.compare(
                check, snapshots.receipt,
                lambda probe, case: _invoke(root, name, check, token_env, identity_token_env, snapshots, case, probe=probe),
                observe_drift, record['drift'], parents=inputs.plan.get('comparison_heads', {}).get(name, ()))
        elif check.get('example_adapter'):
            _require_current_examples(root, inputs.task)
            result = execute(root, name, check, token_env, identity_token_env, examples=examples[name])
        else:
            result = _invoke(root, name, check, token_env, identity_token_env, snapshots)
        if 'regression' in check and result['status'] != 'passed':
            # No old code was run. Bind only the failed candidate, never create a control result.
            result['candidate_regression'] = snapshots.receipt
        result['supersedes'] = sorted(prior.get(name, {}))
        record['checks'].append(result)
        # Bind each attempt to the original snapshot before another command can
        # restore the tree and conceal that checks ran against different inputs.
        observe_drift()
        if result['status'] == 'passed' and not record['drift'] and negative_controls.cases(check):
            _run_controls(root, check, token_env, identity_token_env, result, record, observe_drift, snapshots)
        if result['status'] != 'passed' or record['drift']:
            break
    completed = {check['check'] for check in record['checks']}
    for name in names:
        if name not in completed:
            skipped = dict(check=name, argv=checks[name]['argv'], cwd=checks[name].get('cwd', '.'),
                           started_at=None, ended_at=None, exit_code=None, status='not_run',
                           reason='earlier_check_did_not_complete', log_ref=None, supersedes=[])
            for meta_key in ('layer', 'tier', 'hermetic'):
                if meta_key in checks[name]:
                    skipped[meta_key] = checks[name][meta_key]
            record['checks'].append(skipped)


def _record_verify_drift(root, config, policy_hash, before, bound, ref, task_record, session, record):
    record['after'] = None
    try:
        record['after'] = inspect(root, config['integration']['base_ref'])
        if code_identity(before) != code_identity(record['after']):
            record['drift'].append('code_changed_during_execution')
        if not before['fingerprint_complete'] or not record['after']['fingerprint_complete']:
            record['drift'].append('workspace_fingerprint_incomplete')
        _, current_policy = load(root)
        if current_policy != policy_hash:
            record['drift'].append('policy_changed_during_execution')
        if runtime_identity() != record['toolchain']:
            record['drift'].append('runtime_changed_during_execution')
        if binding(root, session) != bound:
            record['drift'].append('workspace_task_binding_changed')
        current = (tasks.load(root, ref) or {}) if ref else {}
        if ref and (current.get('contract_sha256') != record['contract_sha256']
                    or current.get('revision') != record.get('task_revision')):
            record['drift'].append('task_contract_changed_during_execution')
        if task_record and current.get('execution') != task_record.get('execution'):
            record['drift'].append('task_execution_changed_during_execution')
        # An ours merge can change the history without changing a single file.
        if ref and before['head'] != record['after']['head']:
            try:
                task_history.require_current(root, [(ref, current or None)])
            except (task_history.RevisionCollision, task_history.RevisionRollback, task_history.ShallowHistory):
                record['drift'].append('task_history_changed_during_execution')
        record['git_identity_after'] = actors.git_identity(root)
        if record['git_identity_after'] != record['actor']['git']:
            record['drift'].append('git_identity_changed_during_execution')
        record['member_after'] = actors.member_name(root)
        if record['member_after'] != record['actor']['member']:
            record['drift'].append('member_name_changed_during_execution')
    except WorkflowError:
        record['drift'].append('state_unreadable_after_execution')


def _overall_verify_status(record):
    states = {row['status'] for row in record['checks']}
    if record['drift'] or 'incomplete' in states:
        return 'incomplete'
    if 'failed' in states:
        return 'failed'
    if 'not_run' in states:
        return 'not_run'
    return 'passed'


def _pop_ephemeral_tails(record):
    tails = {}
    for row in record.get('checks', ()):
        info = row.pop('_ephemeral_tail', None)
        if info is not None:
            tails[row['check']] = info
    return tails


def _attempted_checks(record):
    return {
        row['check']: row.get('status')
        for row in record.get('checks', ())
        if not (row.get('status') == 'not_run' and row.get('reason') == 'earlier_check_did_not_complete')
    }


def _prior_check_failure_streak(history, check, record):
    """Only an observed predecessor establishes order, even if clocks disagree."""
    command = records.check_command(check)
    if command is None:
        return 0
    failed_input = regression.observed_input(check)
    streak = 0
    seen = set()
    while len(parents := check.get('supersedes', ())) == 1:
        parent = parents[0]
        if parent not in history or parent in seen:
            break
        seen.add(parent)
        _, row, check = history[parent]
        if (records.check_command(check) != command
                or regression.observed_input(check) != failed_input
                or row.get('contract_sha256') != record.get('contract_sha256')
                or row.get('policy_sha256') != record.get('policy_sha256')
                or row.get('toolchain') != record.get('toolchain')
                or row.get('task_revision', 1) != record.get('task_revision', 1)):
            break
        if check['status'] == 'passed' and not row.get('drift'):
            break
        streak += 1
    return streak


def _consecutive_failure_streak(graph, record):
    if record.get('status') == 'passed':
        return 0, []
    attempted = _attempted_checks(record)
    failing = sorted(
        name for name, status in attempted.items()
        if status != 'passed' or record.get('drift')
    )
    current = {c['check']: c for c in record['checks']}
    streaks = {name: 1 + _prior_check_failure_streak(graph.get(name, {}), current[name], record)
               for name in failing}
    tripped = [name for name, count in streaks.items() if count >= _CIRCUIT_BREAKER_THRESHOLD]
    return max(streaks.values(), default=0), tripped


@dataclass(frozen=True)
class _RunInputs:
    plan: dict
    code: dict
    bound: dict | None
    ref: dict | None
    task: dict | None
    runtime: dict
    graph: dict
    heads: dict


def _prepare_run(root, config, plan, task, session, online, planned, *, snapshot=None):
    require_lock(root)
    if load(root)[1] != plan['policy_sha256']:
        raise WorkflowError('Project policy changed before verification; review the current policy')
    before = snapshot if snapshot is not None else inspect(root, config['integration']['base_ref'])
    require_settled(root, before)
    bound, ref, task_record = _resolve_verify_context(root, config, before, task, session)
    runtime = runtime_identity()
    rows = tasks.evidence(root, ref) if task_record else ()
    graph, prior = tasks.observations(config, ref, task_record, rows, before,
                                      plan['policy_sha256'], runtime) if task_record else ({}, {})
    if plan.get('selection_mode') == 'affected':
        plan = incremental.affected(root, config, plan, before, ref, task_record, runtime, prior, session, online)
    else:
        plan = incremental.bind_regressions(root, plan, task_record)
        if planned:
            plan = incremental.select(root, plan, before, ref, task_record, runtime, prior, session, online)
    example_checks.require_selected(config, plan['checks'], task_record)
    if any(c.get('example_adapter') or 'preserve' in c for c in plan['checks'].values()):
        _require_current_examples(root, task_record)
    history = tasks.comparison_history(plan['checks'], ref, task_record, rows, before, plan['policy_sha256'], runtime)
    plan = round_history.bind_plan(plan, history)
    return _RunInputs(negative_controls.preview(plan), before, bound, ref, task_record, runtime, graph, prior)


def _require_plan(plan, approved):
    if plan['plan_sha256'] is None:
        raise WorkflowError('Incomplete workspace fingerprint; cannot execute an incremental plan')
    if approved != plan['plan_sha256']:
        mode = plan.get('selection_mode', 'pending')
        raise WorkflowError(f'Checks or inputs changed; preview --{mode} again before execution')
    if not plan['checks']:
        raise WorkflowError('No pending checks; no verification executed. Use check --gate to assess readiness')


def _retained_changed(root, config, inputs, record):
    retained = inputs.plan.get('retained')
    if not retained or record['drift']:
        return False
    try:
        heads = tasks.check_observations(config, inputs.ref, inputs.task, tasks.evidence(root, inputs.ref),
                                         record['after'], record['policy_sha256'], inputs.runtime)
    except WorkflowError:
        return True
    return any(set(heads.get(name, {})) != {sha} for name, sha in retained.items())


def _report_changes(root, inputs, record, response):
    if record['drift'] or not inputs.plan.get('comparison_heads'):
        return
    _require_current_examples(root, inputs.task)
    rows = tasks.evidence(root, inputs.ref)
    checks = inputs.plan['checks']
    active = tasks.check_observations(dict(checks=checks), inputs.ref, inputs.task, rows, record['after'],
                                      record['policy_sha256'], inputs.runtime)
    history = tasks.comparison_history(checks, inputs.ref, inputs.task, rows, record['after'],
                                       record['policy_sha256'], inputs.runtime)
    keys = {digest(canonical(row)) for _, row in rows if row.get('run_id') == record['run_id']}
    current = {name: keys for name in checks if set(active.get(name, ())) == keys}
    if changes := round_history.project(history, current):
        response['behavior_changes'] = changes


def _verify(root, config, selection, online, task, session, approved_plan, next_pending):
    planned = approved_plan is not None
    # Network access requires a validated plan before the identity lookup.
    if not planned or online:
        inputs = _prepare_run(root, config, selection, task, session, online, planned=planned)
        if planned:
            _require_plan(inputs.plan, approved_plan)
    record = envelope('VerificationEvidence')
    target = local_target(root, 'evidence', record['run_id'] + '.json')
    if target.exists():
        raise WorkflowError('Evidence destination already exists')
    actor = actors.snapshot(root, config, online)
    if planned:
        # Both the destination probes and the identity lookup can block. Sample
        # all execution inputs after them, even for a purely local operator.
        latest = _prepare_run(root, config, selection, task, session, online, planned=True)
        _require_plan(latest.plan, approved_plan)
        inputs = latest
    plan = inputs.plan
    checks = plan['checks']
    ref, task_record = inputs.ref, inputs.task
    policy_hash = plan['policy_sha256']
    record.update(task_ref=ref, contract_sha256=task_record['contract_sha256'] if task_record else None,
                  actor=actor, before=inputs.code, after=None, policy_sha256=policy_hash,
                  toolchain=inputs.runtime, checks=[], status='incomplete',
                  provenance='local_execution_unattested', ci_refs=[], drift=[])
    if task_record:
        record['task_revision'] = task_record['revision']

    def observe_drift():
        _record_verify_drift(root, config, policy_hash, inputs.code, inputs.bound, ref, task_record, session, record)
        expected = plan.get('regression_inputs', {})
        if expected and regression.identities(root, {k: config['checks'][k] for k in expected}, task_record) != expected:
            record['drift'].append('regression_inputs_changed_during_execution')
        if any(c.get('example_adapter') or 'preserve' in c for c in checks.values()):
            try:
                _require_current_examples(root, task_record)
            except (OSError, WorkflowError):
                record['drift'].append('example_sources_changed_during_execution')
        if _retained_changed(root, config, inputs, record):
            record['drift'].append('retained_evidence_changed_during_execution')

    _run_verify_checks(root, config, inputs, record, observe_drift)
    record['status'] = _overall_verify_status(record)
    ephemeral_tails = _pop_ephemeral_tails(record)
    path = save_local(root, 'evidence', record)
    # An approved command can itself start a merge. Do not overwrite its task files.
    require_settled(root, record.get('after'))
    shared = tasks.save_evidence(root, ref, task_record, record) if task_record else None
    response = dict(evidence=path, task_evidence=shared,
                    next_step=tasks.commit_hint(root, ref) if shared else 'prepare a task to record shareable evidence',
                    **record)
    try:
        _report_changes(root, inputs, record, response)
    except (WorkflowError, OSError):
        # A concurrent metadata change cannot undo a saved execution. Drop its optional comparison.
        pass
    if ephemeral_tails:
        response['ephemeral_failure_tails'] = ephemeral_tails
    if plan.get('selection_mode') == 'affected':
        response.update(plan_sha256=approved_plan, selection_mode='affected', deferred=plan['impact']['deferred'])
    elif approved_plan is not None:
        response.update(plan_sha256=approved_plan, retained=plan['retained'])
    if next_pending and record['status'] == 'passed':
        try:
            # Only the tree inspection can be shared. Re-read the binding, full
            # task, history and observations, including the just-saved result.
            preview = _prepare_run(root, config, _preview(config, policy_hash), task, session,
                                   online, planned=True, snapshot=record['after'])
            if preview.ref != ref or preview.bound != inputs.bound or preview.runtime != inputs.runtime:
                raise WorkflowError('Verification context changed')
            response['next_pending'] = preview.plan
        except (OSError, WorkflowError):
            # Never turn a completed run into an apparent failure or approve a partial plan.
            response['next_pending_error'] = 'Preview unavailable. Review current inputs with verify --pending.'
    guidance = {row['check']: hint for row in record['checks']
                if (hint := failure_signals.guidance(row, checks[row['check']], record['drift']))}
    if guidance:
        response['failure_guidance'] = guidance
    streak, tripped_checks = _consecutive_failure_streak(inputs.graph, record)
    if streak >= _CIRCUIT_BREAKER_THRESHOLD:
        response['circuit_breaker'] = dict(
            triggered=True,
            threshold=_CIRCUIT_BREAKER_THRESHOLD,
            consecutive_failures=streak,
            failing_checks=tripped_checks,
            guidance=(
                'Verification failed 3+ consecutive times; stop repeating the same fix loop, '
                'do not modify locked tests or gates, and record blockers or request human review.'
            ),
        )
    return response


def execution_summary(result):
    """A projection of the same approved execution, never a second check or a shorter approval."""
    keys = ('kind', 'status', 'run_id', 'task_ref', 'task_revision', 'policy_sha256', 'provenance',
            'drift', 'evidence', 'task_evidence', 'next_step', 'failure_guidance', 'circuit_breaker',
            'plan_sha256', 'retained', 'selection_mode', 'deferred', 'behavior_changes')
    summary = {name: result[name] for name in keys if name in result}
    summary['checks'] = []
    for row in result['checks']:
        item = {key: row[key] for key in ('check', 'status', 'exit_code', 'reason', 'unittest', 'example_result')
                if row.get(key) is not None}
        if 'preservation' in row:
            item['preservation'] = preservation.summary(row)
        if 'negative_controls' in row:
            attempts = row['negative_controls']
            item['negative_controls'] = dict(executed=len(attempts),
                                             matched=sum(negative_controls.reason(x) is None for x in attempts))
            if negative_controls.reason(attempts[-1]):
                item['negative_controls']['unexpected_case'] = attempts[-1]['case']
        summary['checks'].append(item)
    if 'ephemeral_failure_tails' in result:
        summary['failure_tails_omitted'] = True
    return summary
