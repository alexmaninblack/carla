# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Bounded RGB24 frame-identity probe for the isolated wired CARLA stand."""

import hashlib
import math
import re
import secrets
import socket
import struct
import time
from urllib.parse import urlsplit
from uuid import UUID, uuid4

WIDTH = 1280
HEIGHT = 720
FRAME_SIZE = WIDTH * HEIGHT * 3
RTP = struct.Struct('!BBHII')
LINE = struct.Struct('!HHH')
INTERLEAVED = struct.Struct('!BBH')
EXTENSION = struct.Struct('!HH')
CAPTURE = struct.Struct('!16sQQQ32s12d')
CAPTURE_TYPE = 1
EXTENSION_URI = 'urn:sdvlab:qualification:carla-capture:3'
# Keep each packet within the relay buffer even when it carries the pose.
PIXELS_PER_PACKET = 380
DEFAULT_SESSION_TIMEOUT = 60
MAX_KEEPALIVE_INTERVAL = 20
IO_TIMEOUT = 5


class RTSP:
    """A single authenticated-by-lab-address RTSP/TCP qualification session."""

    def __init__(self, url, *, observe_keepalive=None):
        """Report each keepalive as (phase, CSeq) to an optional observer."""
        self.url = url
        address = urlsplit(url)
        if address.scheme != 'rtsp' or not address.hostname or address.username:
            raise ValueError('Expected the wired lab RTSP URL')
        self.socket = socket.create_connection((address.hostname, address.port or 554), timeout=IO_TIMEOUT)
        self.socket.settimeout(IO_TIMEOUT)
        self.stream = self.socket.makefile('rb', buffering=128 * 1024)
        self.cseq = 0
        self._observe_keepalive = observe_keepalive
        self._play_session = None
        self._pending_keepalive = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stream.close()
        self.socket.close()

    def request(self, method, url=None, headers=(), payload=b''):
        sequence = self._send_request(method, url, headers, payload)
        return self._read_response(method, sequence)

    def _send_request(self, method, url, headers, payload=b''):
        self.cseq += 1
        fields = [('CSeq', self.cseq), *headers]
        if payload:
            fields.append(('Content-Length', len(payload)))
        request = f'{method} {url or self.url} RTSP/1.0\r\n'
        request += ''.join(f'{name}: {value}\r\n' for name, value in fields) + '\r\n'
        self.socket.sendall(request.encode('ascii') + payload)
        return self.cseq

    def _read_response(self, method, sequence, prefix=b''):
        status = (prefix + self.stream.readline(1024)).decode('ascii').rstrip()
        if not status.startswith('RTSP/1.0 200 '):
            raise RuntimeError(f'{method}: {status!r}')
        result = {}
        for _ in range(32):
            line = self.stream.readline(2048)
            if line == b'\r\n':
                break
            if not line or not line.endswith(b'\r\n'):
                raise ValueError('Malformed RTSP response')
            name, value = line.decode('ascii').strip().split(':', 1)
            result[name.lower()] = value.strip()
        else:
            raise ValueError('Too many RTSP headers')
        if result.get('cseq') != str(sequence):
            raise ValueError('Unexpected RTSP sequence')
        size = int(result.get('content-length', '0'))
        if not 0 <= size <= 16384:
            raise ValueError('Unexpected RTSP response body size')
        body = self.stream.read(size)
        if len(body) != size:
            raise EOFError('Truncated RTSP response')
        return result, body

    def record(self):
        sdp = '\r\n'.join((
            'v=0', 'o=- 0 0 IN IP4 127.0.0.1', 's=CARLA RGB24 lab capture',
            'c=IN IP4 0.0.0.0', 't=0 0', 'm=video 0 RTP/AVP 96',
            'a=rtpmap:96 raw/90000',
            f'a=fmtp:96 sampling=RGB; width={WIDTH}; height={HEIGHT}; depth=8; colorimetry=SMPTE240M',
            'a=extmap:1 ' + EXTENSION_URI,
            'a=control:trackID=0', '',
        ))
        self.request('ANNOUNCE', headers=(('Content-Type', 'application/sdp'),), payload=sdp.encode('ascii'))
        headers, _ = self.request('SETUP', self.url + '/trackID=0',
            headers=(('Transport', 'RTP/AVP/TCP;unicast;interleaved=0-1;mode=record'),))
        self.request('RECORD', headers=(('Session', headers['session'].split(';')[0]),))

    def play(self):
        _, body = self.request('DESCRIBE', headers=(('Accept', 'application/sdp'),))
        sdp = body.decode('ascii')
        compact = sdp.lower().replace(' ', '')
        format_fields = dict(re.findall(r'(?:[;\s]|^)(sampling|width|height|depth)\s*=\s*([^;\s]+)', sdp.lower()))
        if ('raw/90000' not in compact or format_fields !=
                {'sampling':'rgb','width':str(WIDTH),'height':str(HEIGHT),'depth':'8'}):
            raise ValueError('Unexpected RTSP video format: ' + repr(sdp[:1200]))
        track, = [line.split(':', 1)[1] for line in sdp.splitlines()
                  if line.startswith('a=control:trackID=')]
        headers, _ = self.request('SETUP', self.url + '/' + track,
            headers=(('Transport', 'RTP/AVP/TCP;unicast;interleaved=0-1'),))
        session_id, *parameters = headers.get('session', '').split(';')
        session_id = session_id.strip()
        if not session_id:
            raise ValueError('Missing RTSP session identifier')
        timeout = DEFAULT_SESSION_TIMEOUT
        for parameter in parameters:
            key, separator, value = parameter.partition('=')
            if key.strip().lower() == 'timeout':
                if not separator or not value.strip().isdigit() or int(value) < 1:
                    raise ValueError('Invalid RTSP session timeout')
                timeout = int(value)
        self.request('PLAY', self.url + '/', headers=(('Session', session_id),))
        self._play_session = session_id
        self._keepalive_interval = min(timeout, 3 * MAX_KEEPALIVE_INTERVAL) / 3
        self._next_keepalive_at = time.monotonic() + self._keepalive_interval

    def _maintain_play_session(self):
        now = time.monotonic()
        if self._pending_keepalive is not None:
            _, deadline = self._pending_keepalive
            if now >= deadline:
                raise TimeoutError('RTSP keepalive response timed out')
        elif now >= self._next_keepalive_at:
            sequence = self._send_request('GET_PARAMETER', self.url + '/', (('Session', self._play_session),))
            self._pending_keepalive = sequence, now + min(IO_TIMEOUT, self._keepalive_interval)
            self._next_keepalive_at = now + self._keepalive_interval
            if self._observe_keepalive is not None:
                self._observe_keepalive('sent', sequence)

    def receive(self):
        while True:
            if self._play_session is not None:
                self._maintain_play_session()
            prefix = self.stream.read(4)
            if len(prefix) != 4:
                raise EOFError('RTSP connection closed')
            if prefix != b'RTSP':
                tag, channel, length = INTERLEAVED.unpack(prefix)
                if tag != ord('$') or channel not in (0, 1) or not 0 < length <= 4096:
                    raise ValueError('Invalid interleaved packet')
                packet = self.stream.read(length)
                if len(packet) != length:
                    raise EOFError('Truncated packet')
                return channel, packet
            if self._pending_keepalive is None:
                raise ValueError('Unsolicited RTSP response during playback')
            sequence, _ = self._pending_keepalive
            self._read_response('GET_PARAMETER', sequence, prefix)
            self._pending_keepalive = None
            if self._observe_keepalive is not None:
                self._observe_keepalive('acknowledged', sequence)


class Publisher:
    """Give a source epoch to each publisher and label the first packet of each frame."""

    def __init__(self, session):
        self.session = session
        self.epoch = uuid4()
        self.ssrc = secrets.randbits(32)
        self.sequence = secrets.randbits(16)
        self.clock = secrets.randbits(32)
        self.first_sim = None
        self.last_frame = -1
        self.last_sim = -1

    def send(self, pixels, frame, simulation_ns, capture_ns, rig_sha256, pose):
        if len(pixels) != FRAME_SIZE or frame <= self.last_frame or simulation_ns <= self.last_sim:
            raise ValueError('Unexpected RGB frame or source clock regression')
        self.last_frame, self.last_sim = frame, simulation_ns
        if self.first_sim is None:
            self.first_sim = simulation_ns
        timestamp = (self.clock + (simulation_ns - self.first_sim) * 90000 // 1_000_000_000) & 0xffffffff
        media = memoryview(pixels)
        pose_values = [value for row in pose[:3] for value in row]
        if len(pose_values) != 12 or not all(map(math.isfinite, pose_values)):
            raise ValueError('Unexpected camera pose')
        data = CAPTURE.pack(self.epoch.bytes, frame, simulation_ns, capture_ns,
                            bytes.fromhex(rig_sha256), *pose_values)
        element = bytes((CAPTURE_TYPE, len(data))) + data
        element += bytes(-len(element) % 4)
        extension = EXTENSION.pack(0x1000, len(element) // 4) + element
        packets = bytearray()
        for row in range(HEIGHT):
            for col in range(0, WIDTH, PIXELS_PER_PACKET):
                count = min(PIXELS_PER_PACKET, WIDTH - col) * 3
                begin = (row * WIDTH + col) * 3
                marker = row == HEIGHT-1 and col*3+count == 3*WIDTH
                packets.extend(INTERLEAVED.pack(ord('$'), 0, RTP.size + len(extension) + 2 + LINE.size + count))
                packets.extend(RTP.pack(0x90 if extension else 0x80, 96 | (128 if marker else 0),
                                        self.sequence & 0xffff, timestamp, self.ssrc))
                packets.extend(extension)
                packets.extend(struct.pack('!H', self.sequence >> 16))
                packets.extend(LINE.pack(count, row, col))
                packets.extend(media[begin:begin+count])
                self.sequence = (self.sequence + 1) & 0xffffffff
                extension = b''
        self.session.socket.sendall(packets)
        return {'epoch':str(self.epoch), 'frame':frame, 'simulation_ns':simulation_ns,
                'capture_ns':capture_ns, 'rig_sha256':rig_sha256, 'pose':pose_values,
                'timestamp':timestamp,'ssrc':self.ssrc,
                'sha256':hashlib.sha256(media).hexdigest()}


def decode_capture(packet, start):
    profile, words = EXTENSION.unpack_from(packet, start)
    start += EXTENSION.size
    end = start + words*4
    if profile != 0x1000 or end > len(packet):
        raise ValueError('Unexpected RTP extension')
    capture = None
    while start < end:
        ident = packet[start]
        start += 1
        if ident == 0:
            continue
        size = packet[start]
        start += 1
        if start + size > end or ident != CAPTURE_TYPE or size != CAPTURE.size or capture is not None:
            raise ValueError('Unexpected capture metadata')
        epoch, frame, simulation_ns, capture_ns, rig_digest, *pose = CAPTURE.unpack_from(packet,start)
        if not all(map(math.isfinite, pose)):
            raise ValueError('Invalid camera pose')
        capture = {'epoch':str(UUID(bytes=epoch)), 'frame':frame,
                   'simulation_ns':simulation_ns, 'capture_ns':capture_ns,
                   'rig_sha256':rig_digest.hex(), 'pose':pose}
        start += size
    return end,capture


def read_frames(session, count, *, time_limit=15, include_sequence=False, stop=None):
    """Yield only complete frames with a single source association and byte tally."""
    last = None
    complete = 0
    limit = time.monotonic()+time_limit
    capture = None
    position = 0
    current = None
    image = bytearray(FRAME_SIZE)
    while complete < count and time.monotonic() < limit:
        if stop is not None and stop.is_set():
            return
        channel, packet = session.receive()
        if channel == 1:
            continue
        flags, marker, seq, timestamp, ssrc = RTP.unpack_from(packet)
        if flags not in (0x80,0x90) or marker&127 != 96:
            raise ValueError('Unexpected RTP profile')
        cursor = RTP.size
        association = None
        if flags&0x10:
            cursor, association = decode_capture(packet,cursor)
        seq |= struct.unpack_from('!H',packet,cursor)[0] << 16
        cursor += 2
        size,row,col = LINE.unpack_from(packet,cursor)
        cursor += LINE.size
        offset = 3*(row*WIDTH+col)
        if not (0 <= row < HEIGHT and col < WIDTH and size > 0 and size%3==0
                and col*3+size <= WIDTH*3 and cursor+size==len(packet)):
            raise ValueError('Invalid scan-line fragment')
        if association is not None:
            if offset != 0:
                raise ValueError('Capture does not start at the first pixel')
            key = (association['epoch'],association['frame'])
            if last is not None and (key[0] != last[0] or key[1] <= last[1]):
                raise ValueError('Source changed in one RTSP session')
            current = timestamp,ssrc,seq
            capture = association
            if include_sequence:
                capture['first_sequence'] = seq
            position = 0
        if capture is None:
            continue
        if (timestamp,ssrc,seq) != current or offset != position:
            capture = None
            continue
        image[offset:offset+size] = packet[cursor:]
        position += size
        current = timestamp,ssrc,(seq+1)&0xffffffff
        if marker&128:
            if position == FRAME_SIZE:
                digest = hashlib.sha256(image).hexdigest()
                complete += 1
                last = (capture['epoch'],capture['frame'])
                yield {**capture,'timestamp':timestamp,'ssrc':ssrc,'sha256':digest},bytes(image)
            capture = None
    if complete != count:
        raise TimeoutError(f'Only {complete} complete associated frames')
