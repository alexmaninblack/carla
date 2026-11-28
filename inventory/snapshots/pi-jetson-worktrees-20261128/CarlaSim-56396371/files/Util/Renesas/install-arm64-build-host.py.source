#!/usr/bin/env python3
"""Run the ARM guest setup with a local, read-only live output page."""
import argparse
import codecs
import datetime
import html
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import threading
import time
import io
import tarfile
import tempfile

PAGE = '''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Renesas ARM64 setup</title><style>
body{margin:0;background:#0d1320;color:#e8edf7;font:16px system-ui}
header{padding:24px 32px;background:#172238;position:sticky;top:0}
h1{font-size:23px;margin:0 0 8px}p{margin:8px 0;color:#b6c8e5}
#state{color:#78d8c7;font-weight:600}#clock{float:right}
progress{width:100%;height:20px;accent-color:#78d8c7}#tasks{font:13px/1.6 ui-monospace,monospace;white-space:pre-wrap}
pre{padding:20px 32px;white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.55 ui-monospace,monospace}
</style><header><span id="clock"></span><h1>Renesas ARM64 build host</h1>
<div id="state">Waiting for setup output...</div>
<p>Live script output · Ubuntu ARM64 · SDK v4.39.0</p>
<p>Linux BSP archive is missing. This run prepares the SDK base and native build tools.</p>
<section id="metrics" hidden><progress id="bar" max="100"></progress>
<p id="counts"></p><div id="tasks"></div>
<p>Task completion is measured by BitBake. It is not an estimate of remaining time.</p></section>
</header><pre id="output"></pre><script>
let started=Date.now();const output=document.getElementById('output');
async function poll(){try{let r=await fetch('/output',{cache:'no-store'});
if(!r.ok)throw new Error(r.status);let d=await r.json();
let follow=window.innerHeight+window.scrollY>=document.body.scrollHeight-80;
output.textContent=d.text;
document.getElementById('state').textContent=d.state;
document.getElementById('clock').textContent='Elapsed: '+Math.floor((Date.now()-started)/1000)+' s';
if(d.progress){let p=d.progress;document.getElementById('metrics').hidden=false;
let bar=document.getElementById('bar');
if(p.total>0){bar.value=100*p.completed/p.total;
document.getElementById('counts').textContent=p.completed+' / '+p.total+' tasks completed ('+bar.value.toFixed(1)+'%) · '+p.skipped+' reused · '+p.failed+' failed · '+p.free_gib+' GiB free';}
else {bar.removeAttribute('value');document.getElementById('counts').textContent=p.phase;}
document.getElementById('tasks').textContent=(p.tasks||[]).map(t=>{
let elapsed=Math.max(0,Math.floor(Date.now()/1000-t.started_at));
let measured=t.progress!=null&&t.progress>=0?' · '+Number(t.progress).toFixed(1)+'%':'';
return t.name+' · '+elapsed+' s'+measured+(t.rate?' · '+t.rate:'');}).join(String.fromCharCode(10));
document.getElementById('clock').textContent='Build elapsed: '+Math.max(0,Math.floor(Date.now()/1000-p.started_at))+' s';}
if(follow)window.scrollTo(0,document.body.scrollHeight);
if(!d.done)setTimeout(poll,700);
}catch(e){document.getElementById('state').textContent='Connection interrupted. The saved log is retained.'}}
poll();</script></html>'''


def render_terminal(text):
    """Render actual carriage-return/backspace progress without inventing values."""
    text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', text)
    lines, row, cursor = [], [], 0
    for char in text:
        if char == '\n':
            lines.append(''.join(row))
            row, cursor = [], 0
        elif char == '\r':
            cursor = 0
        elif char == '\b':
            cursor = max(0, cursor - 1)
        else:
            if cursor < len(row):
                row[cursor] = char
            else:
                row.append(char)
            cursor += 1
    return '\n'.join(lines + [''.join(row)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vm-dir', type=Path, default=Path('/Volumes/SDV-Lab/renesas-x5h-arm64-vm'))
    parser.add_argument('--log-dir', type=Path, required=True)
    parser.add_argument('--wait-for-viewer', action='store_true')
    parser.add_argument('--structured-progress', action='store_true',
                        help='Show measured BitBake events from the persistent build watcher.')
    parser.add_argument('--script', type=Path, default=Path(__file__).with_suffix('.sh'))
    parser.add_argument('--script-arg', action='append', default=[])
    assets_group = parser.add_mutually_exclusive_group()
    assets_group.add_argument('--assets-dir', type=Path)
    assets_group.add_argument('--release-docs', type=Path,
                              help='Extract only the four required v4.39.0 Yocto attachments.')
    parser.add_argument('--title', default='Renesas ARM64 build host')
    parser.add_argument('--description', default='Prepare the SDK base and native build tools.')
    parser.add_argument('--success-message', default='Native build host preparation passed.')
    args = parser.parse_args()
    directory = args.vm_dir.resolve()
    user, port, instance = (directory / '.auto-install').read_text().split()
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*', user) or not port.isdigit():
        raise SystemExit('Invalid managed guest metadata.')
    if shutil.disk_usage(directory).free < 60 * 1024**3:
        raise SystemExit('At least 60 GiB free host storage is required.')
    args.log_dir.mkdir(parents=True, exist_ok=False)
    source = args.script.resolve(strict=True)
    if not re.fullmatch(r'[a-zA-Z0-9_-]+\.sh', source.name):
        raise SystemExit('Invalid guest script filename.')
    page = PAGE.replace('Renesas ARM64 build host', html.escape(args.title)).replace(
        'Linux BSP archive is missing. This run prepares the SDK base and native build tools.',
        html.escape(args.description))
    ssh = ['ssh', '-i', str(directory / 'ssh/id_ed25519'),
           '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
           '-o', 'StrictHostKeyChecking=yes', '-o', f'UserKnownHostsFile={directory / "known_hosts"}',
           '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15',
           '-o', 'ServerAliveCountMax=4', '-p', port, f'{user}@127.0.0.1']
    state = {'text': '', 'state': 'Checking the ARM64 guest', 'done': False, 'progress': None}
    lock = threading.Lock()
    viewer = threading.Event()
    log = (args.log_dir / 'setup.log').open('w', buffering=1)

    def emit(text):
        if args.structured_progress and text.startswith('@@RENESAS_PROGRESS '):
            progress = json.loads(text.partition(' ')[2])
            with lock:
                state['progress'] = progress
            (args.log_dir / 'progress.json').write_text(json.dumps(progress) + '\n')
            return
        log.write(text)
        print(text, end='', flush=True)
        with lock:
            state['text'] += text
            for line in render_terminal(state['text'][-2000:]).splitlines():
                if line.startswith('=== '):
                    state['state'] = line.strip('= ')

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                viewer.set()
                data, mime = page.encode(), 'text/html; charset=utf-8'
            elif self.path == '/output':
                with lock:
                    data = json.dumps({'text': render_terminal(state['text'][-200000:]),
                                       'state': state['state'], 'done': state['done'],
                                       'progress': state['progress']}).encode()
                mime = 'application/json'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f'http://127.0.0.1:{server.server_port}/'
    (args.log_dir / 'viewer-url.txt').write_text(url + '\n')
    print('LIVE_OUTPUT_URL=' + url, flush=True)
    result = 1
    temporary_assets = None
    try:
        check = subprocess.run(ssh + ['uname -m; cat /etc/renesas-x5h-instance'],
                               capture_output=True, text=True, check=True)
        values = check.stdout.split()
        if values != ['aarch64', instance]:
            raise RuntimeError('Guest architecture or managed instance identity does not match.')
        emit('Verified the existing ARM64 guest identity. The x86 VM is not used.\n')
        if args.wait_for_viewer:
            emit('Waiting for the live output page to open...\n')
            if not viewer.wait(180):
                raise RuntimeError('Live output page was not opened. No installation was started.')
        remote = f'/home/{user}/Renesas/{source.name}'
        upload = 'mkdir -p ~/Renesas && cat > ' + shlex.quote(remote) + ' && chmod 700 ' + shlex.quote(remote)
        subprocess.run(ssh + [upload], input=source.read_bytes(), check=True)
        if args.release_docs:
            emit('\n=== Extract the four Yocto attachments from the supplied release documentation ===\n')
            temporary_assets = tempfile.TemporaryDirectory(prefix='renesas-yocto-assets-')
            args.assets_dir = Path(temporary_assets.name)
            prefix = 'rcar-xos_sdk-document_v4.39.0_release/user_manual/current/linux_bsp/_attachments/'
            required = {'build_yocto.sh', 'rcar_gen5_mp_phy.bin',
                        'rcar_gen5_pcie6_iccm.bin', 'rcar_gen5_pcie6_dccm.bin'}
            found = set()
            manifest = []
            with tarfile.open(args.release_docs, 'r|gz') as archive:
                for member in archive:
                    name = member.name.removeprefix('./')
                    basename = name.removeprefix(prefix)
                    if name != prefix + basename or basename not in required:
                        continue
                    if not member.isfile() or member.size > 100000 or basename in found:
                        raise RuntimeError('Unexpected release attachment type, size, or duplicate.')
                    data = archive.extractfile(member).read()
                    (args.assets_dir / basename).write_bytes(data)
                    manifest.append(f'{hashlib.sha256(data).hexdigest()}  {basename}')
                    found.add(basename)
                    emit(f'Extracted {len(found)}/4: {basename} ({len(data)} bytes)\n')
            if found != required:
                raise RuntimeError('Required Yocto release attachments are missing.')
            (args.assets_dir / 'SHA256SUMS').write_text('\n'.join(manifest) + '\n')
        if args.assets_dir:
            payload = io.BytesIO()
            with tarfile.open(fileobj=payload, mode='w') as archive:
                for asset in sorted(args.assets_dir.iterdir()):
                    if not asset.is_file() or asset.is_symlink():
                        raise RuntimeError('Assets must be regular files.')
                    archive.add(asset, arcname=asset.name)
            target = remote[:-3] + '-assets'
            emit(f'Transferring verified setup assets: {len(payload.getvalue())} bytes\n')
            subprocess.run(ssh + ['mkdir -p ' + shlex.quote(target) +
                           ' && tar -xf - -C ' + shlex.quote(target)],
                           input=payload.getvalue(), check=True)
        # A guest-side log and lock preserve evidence and prevent concurrent runs.
        command = shlex.join(['bash', remote] + args.script_arg)
        with subprocess.Popen(ssh + [command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process:
            decoder = codecs.getincrementaldecoder('utf-8')('replace')
            chunks = (iter(process.stdout.readline, b'') if args.structured_progress else
                      iter(lambda: os.read(process.stdout.fileno(), 65536), b''))
            for chunk in chunks:
                emit(decoder.decode(chunk))
            emit(decoder.decode(b'', final=True))
            result = process.wait()
        emit(f'\nHost runner exit code: {result}\n')
        with lock:
            state['state'] = (args.success_message if result == 0
                              else f'Setup failed (exit {result}); see the log.')
    except Exception as exc:
        emit(f'ERROR: {exc}\n')
        with lock:
            state['state'] = 'Setup stopped; see the log.'
    finally:
        with lock:
            state['done'] = True
            final = dict(state)
        (args.log_dir / 'result.json').write_text(json.dumps(
            {'exit_code': result, 'status': final['state'],
             'finished_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}, indent=2) + '\n')
        (args.log_dir / 'report.html').write_text(
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Renesas ARM64 setup result</title>'
            '<h1>' + html.escape(final['state']) + '</h1><pre>' + html.escape(render_terminal(final['text'])) + '</pre></html>')
        # Allow connected viewers to receive the final result, then release the listener.
        time.sleep(5)
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        if temporary_assets is not None:
            temporary_assets.cleanup()
        log.close()
    raise SystemExit(result)


if __name__ == '__main__':
    main()
