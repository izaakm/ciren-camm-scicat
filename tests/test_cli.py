import json
import sys

from argparse import Namespace

import pytest

from cammcat import cli


# ========================================================================
# Fixtures
# ========================================================================


@pytest.fixture
def run_cli(monkeypatch):
    '''Run cli() with a controlled argv.'''
    def _run(*argv):
        monkeypatch.setattr(
            sys,
            'argv',
            ['cammcat', *(str(arg) for arg in argv)]
        )
        return cli.cli()
    return _run


class CommandRecorder:
    '''Stand-in for a CLI command function that records its arguments.'''

    def __init__(self):
        self.args = None

    def __call__(self, args):
        self.args = args
        return 0


# ========================================================================
# Dispatch
# ========================================================================


def test_cli_dispatches_add(monkeypatch, run_cli, tmp_path):
    '''`cammcat add` dispatches to cli_add_dataset_to_datalake.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_add_dataset_to_datalake', recorder)

    result = run_cli('add', '--sourceFolder', tmp_path)

    assert result == 0
    assert recorder.args is not None
    assert recorder.args.sourceFolder == tmp_path


def test_cli_dispatches_add_source_file(monkeypatch, run_cli, tmp_path):
    '''`cammcat add --sourceFile` parses the file path.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_add_dataset_to_datalake', recorder)
    source = tmp_path / 'data.csv'

    result = run_cli('add', '--sourceFile', source)

    assert result == 0
    assert recorder.args.sourceFile == source


def test_cli_dispatches_create(monkeypatch, run_cli, tmp_path):
    '''`cammcat create` dispatches to cli_create with required arguments.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_create', recorder)

    result = run_cli(
        'create',
        '--sourceFolder', tmp_path,
        '--datasetName', 'example',
    )

    assert result == 0
    assert recorder.args.datasetName == 'example'


def test_cli_dispatches_list(monkeypatch, run_cli):
    '''`cammcat list` dispatches with the default fields and separator.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_list', recorder)

    result = run_cli('list')

    assert result == 0
    assert recorder.args.fields == 'pid,datasetName'
    assert recorder.args.sep == '\t'


def test_cli_dispatches_list_files(monkeypatch, run_cli):
    '''`cammcat list-files` passes all dataset PIDs through.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_list_files', recorder)

    result = run_cli('list-files', 'pid-1', 'pid-2')

    assert result == 0
    assert recorder.args.dataset_id == ['pid-1', 'pid-2']


def test_cli_dispatches_model(monkeypatch, run_cli):
    '''`cammcat model --dump-schema` sets dump_schema.'''
    recorder = CommandRecorder()
    monkeypatch.setattr(cli, 'cli_model', recorder)

    result = run_cli('model', '--dump-schema')

    assert result == 0
    assert recorder.args.dump_schema is True


# ========================================================================
# Argument validation
# ========================================================================


def test_cli_add_requires_a_source(run_cli):
    '''`add` without --sourceFolder or --sourceFile exits with an error.'''
    with pytest.raises(SystemExit):
        run_cli('add')


def test_cli_add_rejects_source_and_source_file_together(run_cli, tmp_path):
    '''--sourceFolder and --sourceFile are mutually exclusive.'''
    with pytest.raises(SystemExit):
        run_cli(
            'add',
            '--sourceFolder', tmp_path,
            '--sourceFile', tmp_path / 'data.csv',
        )


def test_cli_add_rejects_invalid_checksum_algorithm(run_cli, tmp_path):
    '''`add --chkAlg` only accepts implemented algorithms.'''
    with pytest.raises(SystemExit):
        run_cli('add', '--sourceFolder', tmp_path, '--chkAlg', 'md5')


def test_cli_create_requires_dataset_name(run_cli, tmp_path):
    '''`create` requires --datasetName.'''
    with pytest.raises(SystemExit):
        run_cli('create', '--sourceFolder', tmp_path)


def test_cli_create_requires_source_folder(run_cli):
    '''`create` requires --sourceFolder.'''
    with pytest.raises(SystemExit):
        run_cli('create', '--datasetName', 'example')


def test_cli_list_files_requires_a_pid(run_cli):
    '''`list-files` without a PID raises instead of printing an empty table.'''
    with pytest.raises(ValueError, match='PID'):
        run_cli('list-files')


# ========================================================================
# Unimplemented commands
# ========================================================================


@pytest.mark.parametrize('command', ['attach', 'config'])
def test_cli_unimplemented_commands_raise(run_cli, command):
    '''Commands that are not implemented yet raise NotImplementedError.'''
    with pytest.raises(NotImplementedError):
        run_cli(command)


def test_cli_update_raises_not_implemented(run_cli, tmp_path):
    '''`update` is not implemented yet.'''
    with pytest.raises(NotImplementedError):
        run_cli(
            'update',
            '--sourceFolder', tmp_path,
            '--datasetName', 'example',
        )


# ========================================================================
# add command validation
# ========================================================================


def _add_namespace(**overrides):
    values = dict(
        config_file='',
        sourceFolder=None,
        sourceFile=None,
        camm_datalake=None,
        checksums=False,
        verify_checksums=False,
        chkAlg='sha256',
        datasetName=None,
        dry_run=False,
    )
    values.update(overrides)
    return Namespace(**values)


def test_cli_add_rejects_missing_source_folder(monkeypatch, tmp_path):
    '''A nonexistent --sourceFolder raises a ValueError.'''
    from cammcat.settings import Settings

    monkeypatch.setattr(
        'cammcat.settings.load_settings',
        lambda **kwargs: Settings(camm_datalake=tmp_path)
    )
    args = _add_namespace(
        sourceFolder=tmp_path / 'missing',
        camm_datalake=tmp_path,
    )

    with pytest.raises(ValueError, match='not a directory'):
        cli.cli_add_dataset_to_datalake(args)


def test_cli_add_requires_camm_datalake(monkeypatch, tmp_path):
    '''A missing CAMM datalake setting raises a ValueError.'''
    from cammcat.settings import Settings

    source = tmp_path / 'source'
    source.mkdir()
    monkeypatch.setattr(
        'cammcat.settings.load_settings',
        lambda **kwargs: Settings(datalake=None)
    )
    args = _add_namespace(sourceFolder=source)

    with pytest.raises(ValueError, match='datalake'):
        cli.cli_add_dataset_to_datalake(args)


def test_cli_add_rejects_nonexistent_camm_datalake(monkeypatch, tmp_path):
    '''A CAMM datalake path that does not exist raises FileNotFoundError.'''
    from cammcat.settings import Settings

    source = tmp_path / 'source'
    source.mkdir()
    datalake = tmp_path / 'missing-datalake'
    monkeypatch.setattr(
        'cammcat.settings.load_settings',
        lambda **kwargs: Settings(datalake=datalake)
    )
    args = _add_namespace(sourceFolder=source, datalake=datalake)

    with pytest.raises(FileNotFoundError, match='CAMM data lake directory does not exist'):
        cli.cli_add_dataset_to_datalake(args)


# ========================================================================
# model command
# ========================================================================


def test_cli_model_dumps_valid_schema(run_cli, capsys):
    '''`model --dump-schema` prints a JSON schema for CAMMDataset.'''
    result = run_cli('model', '--dump-schema')

    assert result is None
    schema = json.loads(capsys.readouterr().out)
    assert schema['title'] == 'CAMMDataset'
    assert 'properties' in schema


# ========================================================================
# list-files output
# ========================================================================


def test_cli_list_files_prints_header_and_rows(monkeypatch, capsys):
    '''`list-files PID` prints one row per data file.'''
    from cammcat.settings import Settings

    class FakeClient:
        def get_dataset_origdatablocks(self, pid):
            return [{
                'dataFileList': [{
                    'uid': '1000',
                    'gid': '1000',
                    'size': 3,
                    'time': '2024-01-01T00:00:00',
                    'path': 'a.txt',
                }],
            }]

    monkeypatch.setattr(
        'cammcat.settings.load_settings',
        lambda **kwargs: Settings()
    )
    monkeypatch.setattr(
        'cammcat.client.get_client',
        lambda **kwargs: FakeClient()
    )

    cli.cli_list_files(Namespace(config_file='', dataset_id=['pid-1']))

    out = capsys.readouterr().out
    assert 'PID' in out
    assert 'Filepath' in out
    assert 'a.txt' in out


# ========================================================================
# login
# ========================================================================


def test_cli_login_uses_token(monkeypatch):
    '''`cammcat login` passes a configured token to the client.'''
    from cammcat.settings import Settings

    recorded = {}

    class FakeClient:
        def login(self):
            recorded['login_called'] = True

    def fake_get_client(**kwargs):
        recorded.update(kwargs)
        return FakeClient()

    monkeypatch.setattr(
        'cammcat.settings.load_settings',
        lambda **kwargs: Settings(token='tok')
    )
    monkeypatch.setattr('cammcat.client.get_client', fake_get_client)

    cli.cli_login(Namespace(config_file=''))

    assert recorded['token'] == 'tok'
    assert recorded['username'] is None
    assert recorded['password'] is None
    assert recorded['login_called'] is True
