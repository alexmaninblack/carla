#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Check sealed restoration evidence without starting a VM or a build."""

import gzip
import hashlib
import json
from pathlib import Path
import stat


HERE = Path(__file__).resolve().parent


def sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(4 * 1024**2), b''):
            result.update(block)
    return result.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    lock = json.loads((HERE / 'portable.lock.json').read_text())
    capture = json.loads((HERE / 'export-campaign.json').read_text())
    warm = json.loads((HERE / 'warm-export-campaign.json').read_text())
    proof = json.loads((HERE / 'recovery-verification.json').read_text())
    source = json.loads((HERE / 'source-tool-probes.json').read_text())
    require(capture['status'] == warm['status'] == proof['status'] == 'PASS', 'Capture/restoration has not passed')
    require(capture['sshListenersClosed'] and proof['originalSshClosed'] and proof['recoverySshClosed']
            and proof['recoveryProcessExited'], 'An owned VM endpoint remains active')
    require(not proof['compilationRun'] and not proof['standAccessed'], 'Out-of-scope activity recorded')
    verified = proof['verification']
    require(verified['status'] == 'PASS' and not verified['originalBuilderUsed']
            and not verified['originalBuilderDiskAttached'], 'Recovery depends on the source Builder')
    require(verified['executableProbes']['commands'] == source['commands'], 'Executable baseline differs')
    require(len(source['commands']) == 41 and all(r['exit'] == 0 for r in source['commands']),
            'Executable query coverage is incomplete')
    require(sha(HERE / 'tool_probes.py') == lock['toolProbeSha256'], 'Source-qualified probe provenance mismatch')
    for name, expected in proof['scriptSha256'].items():
        require(sha(HERE / name) == expected, 'Executed recovery script changed: ' + name)
    snapshots = [('discovery-guest.py.source', json.loads((HERE / 'discovery-campaign.json').read_text())['guestScriptSha256']),
                 ('export-guest.py.source', capture['guestScriptSha256']),
                 ('warm-source/guest_export.py.source', warm['guestScriptSha256'])]
    for name, expected in snapshots:
        require(sha(HERE / name) == expected, 'Executed capture snapshot mismatch')
    observed = {r['name']: r for r in verified['groups']}
    transferred = {r['name']: r for r in proof['restored']}
    objects, members = [lock['base'], lock['firmware'], lock['bootstrap']['external'], lock['publicRuntime']['packageArchive']], []
    for group in lock['groups']:
        name, summary = group['name'], group['summary']
        actual, transfer = observed[name], transferred[name]
        require(actual['byteDigestsVerified'] and actual['permissionsAndOwnershipVerified'], 'Partial node verification')
        require(actual['nodes'] == summary['nodes'] and actual['regularBytes'] == summary['regularBytes'],
                'Archive/member conservation failed')
        require(transfer['sha256'] == group['external']['sha256'] and transfer['bytes'] == group['external']['bytes'],
                'Archive transfer witness differs from sealed object')
        require(sha(group['manifest']['path']) == group['manifest']['sha256'], 'Independent member manifest changed')
        with gzip.open(group['manifest']['path'], 'rt') as stream:
            count = sum(1 for line in stream if json.loads(line))
        require(count == summary['nodes'], 'Sealed member count differs')
        members.append(dict(name=name, nodes=count, bytes=actual['regularBytes']))
        objects += [group['external'], group['manifest']]
    for record in objects:
        path = Path(record['path'])
        meta = path.lstat()
        require(stat.S_ISREG(meta.st_mode) and not meta.st_mode & 0o222 and meta.st_size == record['bytes'],
                'CAS input is not the sealed regular object')
    require(sha(lock['bootstrap']['external']['path']) == lock['bootstrap']['external']['sha256'],
            'Decoder bootstrap object changed')
    require(sha(HERE / 'parent-directories.json') == lock['parentMetadataSha256'], 'Parent metadata changed')
    require(sha(HERE / 'cache-layout.json') == lock['cacheLayoutSha256'], 'Cache layout changed')
    require(len(verified['publicRuntime']) == len(lock['publicRuntime']['files'])
            and all(r['publishedPackageMetadataMatched'] and r['sameBytesVerified'] for r in verified['publicRuntime']),
            'Pinned public runtime provision is unverified')
    require(sha(lock['publicRuntime']['packageArchive']['path']) == lock['publicRuntime']['packageArchive']['sha256'],
            'Public runtime package changed')
    cache = verified['cacheChecks']
    require(cache['packages'] == lock['packages'] and cache['packageCount'] == len(lock['packages'].splitlines()), 'Package identities differ')
    require(cache['projectGitContexts'] >= 1074 and all(r['stockFsckPassed'] for r in cache['git'])
            and cache['resolvedProjectHeadsVerified'] == 1074 and cache['rustDownloadArchivesVerified']
            and cache['goCacheDirectoryExists'] and cache['soongCacheDirectoryExists'], 'Cache proof is incomplete')
    chain = proof['backingChain']
    require(len(chain) == 2 and chain[1]['filename'] == lock['base']['path'], 'Non-pristine backing dependency')
    lifecycle = json.loads((HERE / 'artifact-lifecycle.json').read_text())
    consumer = json.loads(Path(lifecycle['consumer']).read_text())
    require({r['path'] for r in objects}.issubset(consumer['inputs']), 'Missing persistent lifecycle dependency pin')
    result = dict(status='PASS', scenario='aaos-portable-seal-verification', externalObjects=len(objects),
                  restoredNodes=sum(r['nodes'] for r in members),
                  restoredRegularBytes=sum(r['bytes'] for r in members), groups=members,
                  executableQueries=41, packageIdentities=cache['packageCount'], projectGitContexts=cache['projectGitContexts'],
                  repoObjectStores=cache['repoObjectStores'], downloadGitStores=cache['downloadObjectStores'],
                  resolvedProjectHeads=cache['resolvedProjectHeadsVerified'],
                  rustDownloadArchives=len(cache['rustDownloadArchivesVerified']),
                  parentDirectoriesVerified=verified['parentDirectoriesVerified'], cacheHitQualified=False,
                  publicRuntime=verified['publicRuntime'],
                  sourceBuilderDiskRequired=False, compilationRun=False, standAccessed=False,
                  archiveDigestWitness='Every archive SHA-256 checked while streamed into independent VM')
    (HERE / 'sealed-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
