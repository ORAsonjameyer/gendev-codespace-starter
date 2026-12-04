"""Fetch the No-Clone setup files and run the project's installer in Codespaces."""

import fcntl
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen


PROJECT = 'ORAsonjameyer/Oracle-Gen-Dev-Ecosystem'
REPOSITORY = f'https://github.com/{PROJECT}'
SKILL = Path('skills/apex-gen-dev-ecosystem')
INSTALLER = SKILL / 'env/env_install_playground.sh'
RUNTIME_FILES = '''
compose.yml
env.playground
playground_env/db/init/000_db_vector_pool.sql
playground_env/db/init/020_db_onnx_model.sql
playground_env/vscode/vscode_ensure_database_connection.sh
playground_env/vscode/vscode_resolve_bundled_sqlcl.sh
playground_env/vscode/vscode_start_with_sql_developer.sh
'''.split()
SETUP_FILES = '''
apex/apex_build_source.py
apex/apex_functional_probe.py
apex/apex_generate_application.py
apex/apex_import_application.sh
apex/apex_prepare_local_ai_service.py
apex/apex_probe_agent_retrieval.sql
apex/apex_probe_pdf_pipeline.sql
apex/apex_source_contract.py
apex/apex_supporting_preflight.py
apex/apex_verify_application.py
apex/apex_verify_installed_metadata.sql
apex/apex_verify_search_source.sql
db/099_db_validation.sql
db/apex_supporting_objects.sql
db/apex_vector_index.sql
db/db_download_onnx_model.sh
db/ords/010_db_ords_rag_api.sql
db/ords/db_provision_ords_rag.py
db/reference/010_db_schema.sql
db/reference/030_db_sample_data.sql
db/seed/db_seed_business.py
db/seed/db_seed_knowledge.py
env/env_install_playground.sh
env/env_log_event.sh
env/env_provision_apex_workspace.sh
env/env_render_playground_guide.py
env/env_resolve_apex_runtime_dir.sh
env/env_run_compose.sh
env/env_runtime.py
env/env_wait_readiness.sh
vscode/vscode_download_sql_developer_vsix.sh
'''.split()
ASSETS = '''
docs/playground-quick-start.md
images/gendevrealms-modern.png
images/apex-app/apex-gendev-ecosystem-logo.png
images/apex-app/icons/app-icon-144-rounded.png
images/apex-app/icons/app-icon-192.png
images/apex-app/icons/app-icon-256-rounded.png
images/apex-app/icons/app-icon-32.png
images/apex-app/icons/app-icon-512.png
'''.split()


def fetch(url):
    with urlopen(url, timeout=60) as response:
        return response.read()


def resolve_main():
    # Read the branch ref without consuming the GitHub REST API quota.
    try:
        result = subprocess.run(
            ['git', '-c', 'credential.helper=', 'ls-remote', '--exit-code', REPOSITORY, 'refs/heads/main'],
            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'},
            stdout=subprocess.PIPE, text=True, timeout=60, check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise SystemExit('Could not read GenDev main via Git HTTPS. Check repository access and retry.') from error
    return result.stdout.strip().partition('\t')[0]


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as output:
        output.write(data)


def readme_for_installation(readme, revision):
    readme = re.sub(r'<a href="videos/gendevrealms\.mp4">\s*(<img[^>]+>)\s*</a>', r'\1', readme)
    readme = readme.replace('src="images/gendevrealms-modern.png"', 'src="workdir/gendevrealms-modern.png"')

    def adapt_link(match):
        target = match[1]
        if target == 'docs/playground-quick-start.md':
            target = 'workdir/projects/howto_work_with_playground.md'
        elif not urlsplit(target).scheme and not target.startswith(('#', '/')) and target not in RUNTIME_FILES:
            kind = 'tree' if urlsplit(target).path.endswith('/') else 'blob'
            target = f'{REPOSITORY}/{kind}/{revision}/{target}'
        return f']({target})'

    return re.sub(r'\]\(([^)]+)\)', adapt_link, readme)


def install(root):
    source_record = root / 'workdir/no-clone-source.txt'
    if root.is_symlink() or source_record.is_symlink() or source_record.parent.is_symlink():
        raise SystemExit('Refusing to use a symlinked playground path.')
    if root.exists():
        if not source_record.is_file():
            raise SystemExit(f'Existing folder has no GenDev source record: {root}')
        remote, revision = source_record.read_text().splitlines()
        if remote != REPOSITORY:
            raise SystemExit(f'Existing folder belongs to a different source: {root}')
    else:
        revision = resolve_main()
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise SystemExit('Could not resolve a valid GenDev source commit.')

    def source_file(path):
        return fetch(f'https://raw.githubusercontent.com/{PROJECT}/{revision}/{path}')

    if not root.exists():
        root.mkdir()
        write_new(source_record, f'{REPOSITORY}\n{revision}\n'.encode())
    print(f'Fetching GenDev setup files at {revision}; installation folder is {root}', flush=True)
    with tempfile.TemporaryDirectory(prefix='gendev-setup-', dir='/tmp') as temporary:
        stage = Path(temporary)
        for path in [*(SKILL / name for name in SETUP_FILES), *map(Path, ASSETS)]:
            write_new(stage / path, source_file(path))
        for path in [*RUNTIME_FILES, 'README.md']:
            destination = root / path
            if destination.is_symlink() or destination.resolve() != destination:
                raise SystemExit(f'Refusing to use a symlinked runtime file: {destination}')
            if destination.exists():
                continue
            data = source_file(path)
            if path == 'README.md':
                data = readme_for_installation(data.decode(), revision).encode()
            write_new(destination, data)
        subprocess.run(['sh', str(stage / INSTALLER)], cwd=root, check=True,
                       env={**os.environ, 'APEX_GENDEV_INSTALL_ROOT': str(root)})


if __name__ == '__main__' and os.environ.get('CODESPACES') == 'true':
    workspace = Path(__file__).resolve().parents[1]
    lock = workspace / '.playground-install.lock'
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_NOFOLLOW | os.O_WRONLY, 0o600), 'w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install(workspace / 'playground')
