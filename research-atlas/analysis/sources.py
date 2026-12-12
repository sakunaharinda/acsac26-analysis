"""Read the supplied offline proceedings without executing its JavaScript."""
from __future__ import annotations

import base64
import json
import re
import struct
from pathlib import Path


def decode_msgpack(data: bytes):
    """Small dependency-free reader for the publisher's MessagePack metadata."""
    pos = 0

    def take(n):
        nonlocal pos
        value = data[pos:pos+n]
        if len(value) != n:
            raise ValueError("Truncated MessagePack")
        pos += n
        return value

    def number(fmt):
        return struct.unpack('>' + fmt, take(struct.calcsize(fmt)))[0]

    def read():
        c = take(1)[0]
        if c <= 0x7f: return c
        if c >= 0xe0: return c - 256
        if 0xa0 <= c <= 0xbf: return take(c & 31).decode()
        if 0x90 <= c <= 0x9f: return [read() for _ in range(c & 15)]
        if 0x80 <= c <= 0x8f: return {read(): read() for _ in range(c & 15)}
        if c == 0xc0: return None
        if c in (0xc2, 0xc3): return c == 0xc3
        fmts = {0xca:'f',0xcb:'d',0xcc:'B',0xcd:'H',0xce:'I',0xcf:'Q',0xd0:'b',0xd1:'h',0xd2:'i',0xd3:'q'}
        if c in fmts: return number(fmts[c])
        if c in (0xc4,0xc5,0xc6,0xd9,0xda,0xdb):
            n = number({0xc4:'B',0xc5:'H',0xc6:'I',0xd9:'B',0xda:'H',0xdb:'I'}[c])
            value = take(n)
            return value.decode() if c >= 0xd9 else value
        if c in (0xdc,0xdd): return [read() for _ in range(number('H' if c == 0xdc else 'I'))]
        if c in (0xde,0xdf): return {read(): read() for _ in range(number('H' if c == 0xde else 'I'))}
        if 0xd4 <= c <= 0xd8:
            kind, payload = number('b'), take(2 ** (c - 0xd4))
            return None if kind == 0 else {'extension':kind,'hex':payload.hex()}
        if c in (0xc7,0xc8,0xc9):
            n = number({0xc7:'B',0xc8:'H',0xc9:'I'}[c]); kind = number('b')
            return {'extension':kind,'hex':take(n).hex()}
        raise ValueError(f"Unsupported MessagePack code {c:#x}")

    result = read()
    if pos != len(data): raise ValueError("Trailing MessagePack bytes")
    return result


def load_proceedings(root: Path):
    source = (root / 'assets/data/data.js').read_text()
    encoded = re.search(r"WEBPUB_CORE_DATA_B64\s*=\s*['\"]([^'\"]+)", source).group(1)
    return decode_msgpack(base64.b64decode(encoded))


if __name__ == '__main__':
    import sys
    data = load_proceedings(Path(__file__).resolve().parents[2])
    target = Path(__file__).resolve().parents[1] / 'cache/proceedings.json'
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print('Root keys:', list(data))
    for key, value in data.items():
        print(key, type(value).__name__, len(value) if isinstance(value,(dict,list)) else '')
        if isinstance(value,dict): print('  keys:', list(value)[:15])
