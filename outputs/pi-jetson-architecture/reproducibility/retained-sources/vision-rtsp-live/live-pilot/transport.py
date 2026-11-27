# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""One lab run's domain-separated authentication, with bounded JSON."""
import hashlib
import hmac
import json
import struct

LIMIT = 1_500_000


def send_message(stream, key, kind, value):
    raw = json.dumps(value,allow_nan=False,separators=(',', ':')).encode()
    if not 1 <= len(raw) <= LIMIT:
        raise ValueError('Message exceeds the lab transport limit')
    mac = hmac.digest(key,kind+raw,'sha256')
    stream.write(struct.pack('!I',len(raw))+mac+raw)
    stream.flush()


def receive_message(stream, key, kind):
    size = stream.read(4)
    if len(size)!=4:
        raise EOFError('Incomplete lab header')
    length, = struct.unpack('!I',size)
    if not 1 <= length <= LIMIT:
        raise ValueError('Unexpected lab payload size')
    mac,raw = stream.read(32),stream.read(length)
    if len(raw)!=length or not hmac.compare_digest(mac,hmac.digest(key,kind+raw,'sha256')):
        raise ValueError('Lab result authentication failed')
    return json.loads(raw)
