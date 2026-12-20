"""Avoid irrelevant Git subprocesses without changing tree identity."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_workflow import Fixture
from twc_lib import workspace


class TreeEfficiencyTests(unittest.TestCase):
    def test_clean_tree_needs_no_file_mode_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(workspace, 'git', return_value=b'') as git:
                result = workspace._tree(Path(directory), [], 'sha1')
        self.assertTrue(result[1])
        self.assertEqual([call.args[1] for call in git.call_args_list], ['ls-files'])

    def test_dirty_files_probe_mode_once_and_preserve_indexed_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'a').write_text('a')
            (root / 'b').write_text('b')
            def fake_git(_root, command, *args, **kwargs):
                if command == 'ls-files':
                    return b'100755 old 0\ta\0'
                if command == 'config':
                    return b'false\n'
                if command == 'hash-object':
                    return b'newa\nnewb\n'
                self.fail(command)
            with patch.object(workspace, 'git', side_effect=fake_git) as git:
                tree, complete = workspace._tree(root, [{'path': 'a'}, {'path': 'b'}], 'sha1')
        self.assertTrue(complete)
        self.assertEqual(tree, workspace.digest(workspace.canonical([['a', '100755', 'newa'],
                                                                    ['b', '100644', 'newb']])))
        self.assertEqual([call.args[1] for call in git.call_args_list], ['ls-files', 'config', 'hash-object'])


class WorkspaceInspectionTests(Fixture):
    def split_status(self):
        # Compare against Git's original pathspec queries, including the legacy task root.
        flags = ('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none')
        return (workspace.paths_from_status(workspace.git(self.root, *flags, *workspace.CODE_PATHS)),
                workspace.paths_from_status(workspace.git(self.root, *flags, '--no-renames', '--',
                                                          *workspace.layout.TASK_PATHS)))

    def test_one_status_scan_preserves_both_task_roots_and_similar_code_paths(self):
        for name in ('.workflow/tasks/a/note', '.team-workflow/tasks/b/old', '.workflow/tasks-extra/c'):
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('untracked')
        (self.root / 'a.txt').write_text('changed')
        expected, metadata = self.split_status()
        with patch.object(workspace, 'git', wraps=workspace.git) as calls:
            snapshot = workspace.inspect(self.root, self.base)
        self.assertEqual(snapshot['head'], self.git('rev-parse', 'HEAD'))
        self.assertEqual(snapshot['changes'], expected)
        self.assertEqual(snapshot['task_metadata_changes'], [row['path'] for row in metadata])
        self.assertEqual(sum(call.args[1] == 'status' for call in calls.call_args_list), 1)
        self.assertIn('.workflow/tasks-extra/c', [row['path'] for row in expected])
        self.assertEqual(len(metadata), 2)

    def test_cross_boundary_rename_and_detached_head_keep_both_sides(self):
        self.git('checkout', '-q', '--detach')
        folder = self.root / '.workflow/tasks/local-a'
        folder.mkdir(parents=True)
        self.git('mv', 'a.txt', '.workflow/tasks/local-a/a.txt')
        self.assertEqual(workspace._status(self.root), self.split_status())
        snapshot = workspace.inspect(self.root, self.base, ['other'])
        self.assertEqual(snapshot['head'], self.git('rev-parse', 'HEAD'))
        self.assertIsNone(snapshot['branch'])
        self.assertEqual(snapshot['staged_outside_scope'], ['a.txt'])
        self.assertEqual(snapshot['task_metadata_changes'], ['.workflow/tasks/local-a/a.txt'])

    def test_nondefault_pathspecs_match_git_index_and_both_status_queries(self):
        path = self.root / '.workflow/tasks/local-a/record'
        path.parent.mkdir(parents=True)
        path.write_text('first')
        self.git('add', '--', '.workflow/tasks')
        self.git('commit', '-qm', 'fixture')
        for flag in ('GIT_LITERAL_PATHSPECS', 'GIT_ICASE_PATHSPECS'):
            with self.subTest(flag=flag), patch.dict(os.environ, {flag: '1'}):
                path.write_text('first')
                before = workspace.inspect(self.root, self.base)
                path.write_text('second')
                expected, metadata = self.split_status()
                after = workspace.inspect(self.root, self.base)
                self.assertEqual(after['changes'], expected)
                self.assertEqual(after['task_metadata_changes'], [row['path'] for row in metadata])
                self.assertEqual(before['tree_sha256'] != after['tree_sha256'], bool(expected))
