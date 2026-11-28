#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Read existing Builder inputs without invoking fetch, configure or build tools."""

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlsplit, urlunsplit


SKIP = {'.git', '.repo', '.cache', '.ssh', '__pycache__', 'node_modules',
        'downloads', 'sstate-cache', 'sstate', 'tmp', 'out', 'cache',
        'credentials', 'private', 'secrets', 'certs', 'keys', 'libraries'}
SENSITIVE = re.compile(
    rb'-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----|'
    rb'eyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{15,}|'
    rb'(?i:password|authorization|access_token|client_secret)\s*[:=]\s*[^\s]+')


def run(arguments, cwd=None, timeout=20):
    result = subprocess.run(arguments, cwd=cwd, capture_output=True, text=True,
                            timeout=timeout, env=dict(os.environ,
                            GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1'))
    return result.returncode, result.stdout.strip()


def safe_url(value):
    parsed = urlsplit(value)
    if parsed.scheme and parsed.netloc:
        return urlunsplit((parsed.scheme, parsed.netloc.split('@')[-1],
                           parsed.path, '', ''))
    return re.sub(r'^[^/@]+@', '', value)


def git_info(path, dirty=True):
    prefix = ['git', '-c', 'core.fsmonitor=false', '-C', str(path)]
    code, head = run(prefix + ['rev-parse', '--verify', 'HEAD'])
    if code:
        return dict(path=str(path), error='HEAD unavailable')
    _, branch = run(prefix + ['symbolic-ref', '-q', '--short', 'HEAD'])
    _, remote = run(prefix + ['config', '--get', 'remote.origin.url'])
    result = dict(path=str(path), head=head, branch=branch,
                  origin=safe_url(remote))
    if dirty:
        code, status = run(prefix + ['status', '--porcelain=v1',
                                     '--untracked-files=all'], timeout=60)
        result['statusAvailable'] = code == 0
        result['changes'] = status.splitlines() if code == 0 else []
    return result


def file_info(path, content=False):
    value = dict(path=str(path), exists=path.is_file())
    if not value['exists']:
        return value
    st = path.stat()
    value.update(bytes=st.st_size, mtimeNs=st.st_mtime_ns)
    if not os.access(path, os.R_OK):
        value['verification'] = 'unreadable by the existing Builder user'
        return value
    if st.st_size > 2 * 1024**2:
        value['verification'] = 'stat only; no large-payload rehash'
        return value
    raw = path.read_bytes()
    if SENSITIVE.search(raw):
        value['verification'] = 'sensitive content omitted without hashing'
        return value
    value['sha256'] = hashlib.sha256(raw).hexdigest()
    if content:
        value['text'] = raw.decode(errors='replace')
    return value


def repo_info(path):
    repo = path / '.repo'
    result = dict(path=str(path), projects=[], manifests=[])
    listing = repo / 'project.list'
    if listing.is_file():
        for name in listing.read_text().splitlines():
            project = path / name
            result['projects'].append(git_info(project, dirty=False))
    for directory in ('manifests', 'local_manifests'):
        base = repo / directory
        if base.is_dir():
            for manifest in sorted(base.rglob('*.xml')):
                if '.git' not in manifest.parts:
                    result['manifests'].append(file_info(manifest, content=True))
    result['manifestLink'] = os.readlink(repo / 'manifest.xml') if (repo / 'manifest.xml').is_symlink() else None
    return result


def cache_info(path):
    result = dict(path=str(path), exists=path.is_dir())
    if path.is_dir() and os.access(path, os.R_OK | os.X_OK):
        entries = list(path.iterdir())
        files = [p for p in entries if p.is_file() and not p.is_symlink()]
        result.update(topLevelEntries=len(entries), regularFiles=len(files),
                      regularFileBytes=sum(p.stat().st_size for p in files),
                      doneStamps=sum(p.name.endswith('.done') for p in files),
                      gitMirrorDirectories=sum(p.is_dir() for p in entries),
                      files=[dict(name=p.name, bytes=p.stat().st_size,
                                  mtimeNs=p.stat().st_mtime_ns) for p in files])
    return result


def scan(roots):
    repositories, android, configs, caches, directories = [], [], [], [], []
    artifacts, environments, unreadable = [], [], []
    seen = set()
    pending = [(Path(root), 0) for root in roots]
    while pending:
        path, depth = pending.pop()
        if not os.access(path, os.R_OK | os.X_OK):
            if path.exists():
                unreadable.append(str(path))
            continue
        if not path.is_dir():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        if len(seen) > 60000:
            raise RuntimeError('Directory budget exceeded; report partial inventory')
        if (path / '.git').exists():
            repositories.append(git_info(path))
        if (path / '.repo').is_dir():
            android.append(repo_info(path))
            continue
        if (path / 'pyvenv.cfg').is_file():
            packages = []
            for site in path.glob('lib/python*/site-packages'):
                packages.extend((d.metadata.get('Name', ''), d.version)
                                for d in importlib.metadata.distributions(path=[str(site)]))
            environments.append(dict(path=str(path), config=file_info(path / 'pyvenv.cfg', True),
                                     packages=sorted(set(packages))))
            continue
        if depth < 3:
            directories.append(str(path))
        for entry in sorted(path.iterdir()):
            if (entry.name.startswith('.') and not entry.name.startswith('.venv')) or entry.name in SKIP:
                if entry.name in ('downloads', 'sstate-cache', 'sstate'):
                    caches.append(cache_info(entry))
                continue
            if entry.is_dir() and not entry.is_symlink() and depth < 7:
                pending.append((entry, depth + 1))
            elif entry.is_file() and not entry.is_symlink():
                name = entry.name.lower()
                if name.endswith(('.onnx', '.plan', '.engine', '.pt', '.pth',
                                  '.tflite', '.img', '.ext4', '.wic', '.squashfs',
                                  '.tegraflash.tar.gz', '.img.zst')):
                    st = entry.stat()
                    artifacts.append(dict(path=str(entry), bytes=st.st_size,
                                          mtimeNs=st.st_mtime_ns, verification='stat only'))
                metadata = (name in ('local.conf', 'bblayers.conf', 'auto.conf',
                                     'sha256sums', 'recipe.json', 'build-lock.json')
                            or name.endswith(('.manifest', '.testdata.json'))
                            or (any(word in name for word in ('manifest', 'source-lock', 'revisions'))
                                and entry.suffix in ('.json', '.yaml', '.yml', '.xml')))
                if metadata:
                    configs.append(file_info(entry, content=name in (
                        'local.conf', 'bblayers.conf', 'auto.conf', 'recipe.json',
                        'build-lock.json', 'sha256sums')))
    return dict(gitRepositories=repositories, androidWorkspaces=android,
                metadataFiles=configs, caches=caches,
                retainedArtifacts=artifacts, pythonEnvironments=environments,
                unreadableDirectories=unreadable,
                workspaceDirectories=directories, scannedDirectories=len(seen))


def preserved_source(path):
    """Retain a small textual source input, never a key or generated payload."""
    if path.is_symlink():
        return dict(path=str(path), symlink=os.readlink(path))
    if not path.exists():
        return dict(path=str(path), exists=False)
    if path.suffix.lower() in ('.key', '.pem', '.crt', '.p12', '.pfx'):
        return dict(path=str(path), verification='credential input excluded')
    value = file_info(path)
    if 'sha256' not in value:
        return value
    raw = path.read_bytes()
    if b'\0' in raw:
        value.pop('sha256', None)
        value['verification'] = 'binary input; metadata only'
        return value
    try:
        value['text'] = raw.decode('utf-8')
    except UnicodeDecodeError:
        value['verification'] = 'non-UTF-8 input; metadata only'
    value['mode'] = oct(path.stat().st_mode & 0o777)
    return value


def source_details(request):
    result = dict(selectedGitProjects=[], copiedSourceTrees=[])
    for value in request.get('gitPaths', []):
        path = Path(value)
        item = git_info(path)
        item['sourceFiles'] = []
        for row in item.get('changes', []):
            name = row[3:]
            rel = Path(name)
            if rel.is_absolute() or '..' in rel.parts or name.startswith('"'):
                continue
            if any(part in SKIP or part in ('build', 'build-main', 'generated') for part in rel.parts):
                continue
            source = path / rel
            if source.is_file() or source.is_symlink():
                item['sourceFiles'].append(preserved_source(source))
            else:
                item['sourceFiles'].append(dict(path=str(source), exists=False))
        result['selectedGitProjects'].append(item)
    for value in request.get('sourceTrees', []):
        root = Path(value)
        tree = dict(path=value, exists=root.is_dir(), files=[])
        if root.is_dir():
            for source in sorted(root.rglob('*')):
                if any(part in SKIP for part in source.relative_to(root).parts):
                    continue
                if source.is_file() or source.is_symlink():
                    tree['files'].append(preserved_source(source))
        result['copiedSourceTrees'].append(tree)
    return result


def main():
    request = json.loads(sys.argv[1])
    started = time.monotonic()
    _, processes = run(['ps', '-eo', 'comm='])
    names = {'bitbake', 'bitbake-worker', 'ninja', 'make', 'ckati', 'soong_ui'}
    active = sorted(set(processes.splitlines()) & names)
    if active:
        raise RuntimeError('Existing build processes detected: ' + ', '.join(active))
    result = dict(schema=1, builder=request['id'], machine=os.uname().machine,
                  kernel=os.uname().release, collectedAt=time.time(),
                  osRelease=file_info(Path('/etc/os-release'), content=True),
                  activeBuildProcesses=active, roots=request['roots'])
    result['debianPackages'] = run(['dpkg-query', '-W',
        '-f=${binary:Package}\t${Version}\t${Architecture}\n'])[1].splitlines()
    result['pythonPackages'] = sorted(
        {(d.metadata.get('Name', ''), d.version) for d in importlib.metadata.distributions()})
    result['tools'] = {}
    for name, option in [('git', '--version'), ('python3', '--version'),
                         ('gcc', '--version'), ('g++', '--version'),
                         ('cmake', '--version'), ('ninja', '--version'),
                         ('make', '--version'), ('go', 'version'),
                         ('rustc', '--version'), ('cargo', '--version'),
                         ('java', '-version')]:
        path = shutil.which(name)
        result['tools'][name] = dict(path=path)
        if path:
            code, version = run([path, option])
            result['tools'][name].update(exit=code, version=version.splitlines()[:3])
    result.update(scan(request['roots']))
    result.update(source_details(request))
    result['expectedInputs'] = [file_info(Path(p)) for p in request.get('expectedFiles', [])]
    result['cacheLocations'] = [cache_info(Path(p)) for p in request.get('cachePaths', [])]
    result['additionalMetadata'] = [file_info(Path(p), content=True)
                                    for p in request.get('metadataPaths', [])]
    result['elapsedSeconds'] = round(time.monotonic() - started, 2)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
