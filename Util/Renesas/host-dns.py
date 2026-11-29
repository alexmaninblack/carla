#!/usr/bin/env python3
"""Loopback-only A/AAAA DNS adapter using the native macOS resolver."""
import argparse
import fcntl
import os
from pathlib import Path
import signal
import socket
import socketserver
import struct
import subprocess
import sys
import threading
import time


def answer(packet):
    if len(packet) < 12:
        return b''
    ident, flags, count, _, _, _ = struct.unpack('!6H', packet[:12])
    if count != 1 or flags & 0x8000:
        return b''
    offset, labels = 12, []
    try:
        while packet[offset]:
            size = packet[offset]
            if size > 63 or offset + size + 1 >= len(packet):
                return b''
            labels.append(packet[offset + 1:offset + size + 1].decode('ascii'))
            offset += size + 1
        offset += 1
        qtype, qclass = struct.unpack('!HH', packet[offset:offset + 4])
        end = offset + 4
        name = '.'.join(labels)
        if not name or len(name) > 253:
            return b''
    except (IndexError, UnicodeError, struct.error):
        return b''
    records, rcode = [], 0
    if flags & 0x7800 or qclass != 1:
        rcode = 4
    elif qtype in (1, 28):
        family = socket.AF_INET if qtype == 1 else socket.AF_INET6
        try:
            addresses = sorted({x[4][0] for x in socket.getaddrinfo(name, None, family, socket.SOCK_STREAM)})
            for address in addresses[:16]:
                data = socket.inet_pton(family, address)
                records.append(b'\xc0\x0c' + struct.pack('!HHIH', qtype, 1, 60, len(data)) + data)
        except socket.gaierror as exc:
            if exc.errno == socket.EAI_NONAME:
                try:
                    socket.getaddrinfo(name, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
                except socket.gaierror as fallback:
                    rcode = 3 if fallback.errno == socket.EAI_NONAME else 2
            else:
                rcode = 2
    header = struct.pack('!6H', ident, 0x8080 | (flags & 0x0100) | rcode, 1, len(records), 0, 0)
    return header + packet[12:end] + b''.join(records)


class BoundedThreads(socketserver.ThreadingMixIn):
    daemon_threads = True
    slots = threading.BoundedSemaphore(32)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


class UDPServer(BoundedThreads, socketserver.UDPServer):
    pass


class TCPServer(BoundedThreads, socketserver.TCPServer):
    allow_reuse_address = True


class UDPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        packet, sock = self.request
        response = answer(packet)
        if response:
            # Stay inside the classic UDP limit; clients can retry using TCP.
            if len(response) > 512:
                ident, flags, *_ = struct.unpack('!6H', response[:12])
                response = struct.pack('!6H', ident, flags | 0x0200, 0, 0, 0, 0)
            sock.sendto(response, self.client_address)


class TCPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        try:
            size = self.rfile.read(2)
            if len(size) != 2:
                return
            packet = self.rfile.read(struct.unpack('!H', size)[0])
            response = answer(packet)
            if response:
                self.wfile.write(struct.pack('!H', len(response)) + response)
        except (OSError, TimeoutError):
            return


def probe(port, host='archive.ubuntu.com', tcp=False):
    query = struct.pack('!6H', 42713, 0x0100, 1, 0, 0, 0)
    query += b''.join(bytes([len(part)]) + part.encode('ascii') for part in host.split('.'))
    query += b'\0' + struct.pack('!HH', 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM if tcp else socket.SOCK_DGRAM) as sock:
        sock.settimeout(8)
        if tcp:
            sock.connect(('127.0.0.1', port))
            sock.sendall(struct.pack('!H', len(query)) + query)
            with sock.makefile('rb') as stream:
                size = struct.unpack('!H', stream.read(2))[0]
                data = stream.read(size)
        else:
            sock.sendto(query, ('127.0.0.1', port))
            data = sock.recv(4096)
    ident, flags, _, answers, _, _ = struct.unpack('!6H', data[:12])
    if ident != 42713 or flags & 15 or not answers:
        raise RuntimeError('Host DNS lookup failed')


def serve(args):
    root = args.vm_dir.resolve()
    lock = (root / '.dns-lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    stopped = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stopped.set())
    with UDPServer(('127.0.0.1', args.port), UDPHandler) as udp, TCPServer(('127.0.0.1', args.port), TCPHandler) as tcp:
        for server in (udp, tcp):
            threading.Thread(target=server.serve_forever, daemon=True).start()
        pid_path = root / 'dns.pid'
        pid_path.write_text(str(os.getpid()) + '\n')
        started, last_vm, seen_vm = time.monotonic(), time.monotonic(), False
        try:
            while not stopped.wait(1):
                running = False
                try:
                    pid = (root / 'qemu.pid').read_text().strip()
                    if pid.isdecimal():
                        command = subprocess.run(['ps', '-p', pid, '-o', 'command='], capture_output=True, text=True, timeout=3).stdout
                        running = any(name in command for name in ('qemu-system-x86_64', 'qemu-system-aarch64')) and str(root / 'ubuntu.qcow2') in command
                except (OSError, subprocess.SubprocessError):
                    pass
                if running:
                    seen_vm = True
                    last_vm = time.monotonic()
                elif (seen_vm and time.monotonic() - last_vm > 10) or (not seen_vm and time.monotonic() - started > 180):
                    break
        finally:
            udp.shutdown()
            tcp.shutdown()
            if pid_path.exists() and pid_path.read_text().strip() == str(os.getpid()):
                pid_path.unlink()


def owned_pid(root):
    path = root / 'dns.pid'
    if not path.exists():
        return None
    if path.is_symlink():
        raise RuntimeError('DNS PID file must not be a symbolic link')
    value = path.read_text().strip()
    if not value.isdecimal():
        raise RuntimeError('Invalid DNS PID file')
    result = subprocess.run(['ps', '-p', value, '-o', 'command='], capture_output=True, text=True)
    if result.returncode:
        return None
    if str(Path(__file__).resolve()) not in result.stdout or ' serve ' not in result.stdout or str(root) not in result.stdout:
        raise RuntimeError('DNS PID belongs to a different process; it was not stopped')
    return int(value)


def stop(root):
    pid = owned_pid(root)
    if pid is None:
        return
    os.kill(pid, signal.SIGTERM)
    for _ in range(100):
        if owned_pid(root) is None:
            return
        time.sleep(0.1)
    raise RuntimeError('DNS helper did not exit; no forced termination was attempted')


def start(args):
    root = args.vm_dir.resolve()
    for name in ['dns.pid', 'dns.log', '.dns-lock', '.dns-port']:
        if (root / name).is_symlink():
            raise RuntimeError('DNS state files must not be symbolic links')
    port_path = root / '.dns-port'
    if port_path.exists() and port_path.read_text().strip() != str(args.port):
        raise RuntimeError('This VM uses a different DNS port; use its recorded --dns-port')
    existing = owned_pid(root)
    if existing is not None:
        probe(args.port, args.probe_host)
        print('Host DNS ready (native macOS resolver).')
        return
    with (root / 'dns.log').open('a') as log:
        process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), 'serve',
                                    '--vm-dir', str(root), '--port', str(args.port)],
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    try:
        for _ in range(50):
            if process.poll() is not None:
                raise RuntimeError('DNS helper could not bind; inspect dns.log')
            if owned_pid(root) == process.pid:
                probe(args.port, args.probe_host)
                probe(args.port, args.probe_host, tcp=True)
                port_path.write_text(str(args.port) + '\n')
                print('Host DNS ready (native macOS resolver, UDP and TCP verified).')
                return
            time.sleep(0.1)
        raise RuntimeError('DNS helper startup timed out')
    except BaseException:
        process.terminate()
        process.wait(timeout=10)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['serve', 'probe', 'start', 'stop'])
    parser.add_argument('--vm-dir', type=Path)
    parser.add_argument('--port', type=int, default=53535)
    parser.add_argument('--tcp', action='store_true')
    parser.add_argument('--probe-host', default='archive.ubuntu.com')
    args = parser.parse_args()
    try:
        if not 1024 <= args.port <= 65535:
            parser.error('Port must be between 1024 and 65535')
        if args.action != 'probe' and args.vm_dir is None:
            parser.error('--vm-dir is required')
        if args.action == 'serve':
            if args.vm_dir is None:
                parser.error('--vm-dir is required')
            serve(args)
        elif args.action == 'start':
            start(args)
        elif args.action == 'stop':
            stop(args.vm_dir.resolve())
        else:
            probe(args.port, args.probe_host, tcp=args.tcp)
            print('Host DNS lookup succeeded.')
    except (OSError, RuntimeError, struct.error) as exc:
        print(f'Host DNS error: {type(exc).__name__}: {exc}', file=sys.stderr)
        sys.exit(1)
