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
    proof = json.loads((HERE / 'recovery-verification.json').read_text())
    source = json.loads((HERE / 'source-qualified-tool-probes.json').read_text())
    require(capture['status'] == proof['status'] == 'PASS', 'Capture/restoration has not passed')
    require(capture['sshListenersClosed'] and proof['originalSshClosed'] and proof['recoverySshClosed']
            and proof['recoveryProcessExited'], 'An owned VM endpoint remains active')
    require(not proof['compilationRun'] and not proof['standAccessed'], 'Out-of-scope activity recorded')
    verified = proof['verification']
    require(verified['status'] == 'PASS' and not verified['originalBuilderUsed']
            and not verified['originalBuilderDiskAttached'], 'Recovery depends on the source Builder')
    require(verified['executableProbes']['commands'] == source['commands'], 'Executable baseline differs')
    require(len(source['commands']) == 23 and all(r['exit'] == 0 for r in source['commands']),
            'Executable query coverage is incomplete')
    require(sha(HERE / 'qualified_tool_probes.py') == source['scriptSha256']
            == lock['sourceQualifiedProbeSha256'], 'Source-qualified probe provenance mismatch')
    for name, expected in proof['scriptSha256'].items():
        require(sha(HERE / name) == expected, 'Executed recovery script changed: ' + name)
    snapshots = [('discovery-guest.py.source', json.loads((HERE / 'discovery-campaign.json').read_text())['guestScriptSha256']),
                 ('export-guest.py.source', capture['guestScriptSha256'])]
    for name, expected in snapshots:
        require(sha(HERE / name) == expected, 'Executed capture snapshot mismatch')
    observed = {r['name']: r for r in verified['groups']}
    transferred = {r['name']: r for r in proof['restored']}
    objects, members = [lock['base'], lock['firmware'], lock['bootstrap']['external']], []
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
    cache = verified['cacheChecks']
    require(cache['packages'] == lock['packages'] and cache['packageCount'] == 744, 'Package identities differ')
    require(cache['gitMirrorCount'] > 0 and all(r['fsckPassed'] for r in cache['git'])
            and cache['sbomMirrorCommitPairsVerified'] > 0 and cache['sstateDecoderChecks'], 'Cache proof is incomplete')
    chain = proof['backingChain']
    require(len(chain) == 2 and chain[1]['filename'] == lock['base']['path'], 'Non-pristine backing dependency')
    lifecycle = json.loads((HERE / 'artifact-lifecycle.json').read_text())
    consumer = json.loads(Path(lifecycle['consumer']).read_text())
    require({r['path'] for r in objects}.issubset(consumer['inputs']), 'Missing persistent lifecycle dependency pin')
    result = dict(status='PASS', scenario='jetson-portable-seal-verification', externalObjects=len(objects),
                  restoredNodes=sum(r['nodes'] for r in members),
                  restoredRegularBytes=sum(r['bytes'] for r in members), groups=members,
                  executableQueries=23, packageIdentities=744, gitMirrors=cache['gitMirrorCount'],
                  gitLayers=cache['gitLayerCount'], sbomCommitPairs=cache['sbomMirrorCommitPairsVerified'],
                  stockFsckStores=sum(r['strictFsckPassed'] for r in cache['git']),
                  gitMetadataExceptions=[r for r in cache['git'] if not r['strictFsckPassed']],
                  sstateDecoderObjects=len(cache['sstateDecoderChecks']),
                  sourceBuilderDiskRequired=False, compilationRun=False, standAccessed=False,
                  archiveDigestWitness='Every archive SHA-256 checked while streamed into independent VM')
    (HERE / 'sealed-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
