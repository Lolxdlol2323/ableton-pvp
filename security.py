"""Everything that decides who gets in and which files may travel. Both sides of a session need the same version."""
import base64
import functools
import hashlib
import json
import os
import re
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# What a Live project is made of. Anything else (documents, keys, programs, scripts) is never sent or accepted.
ALLOWED = {
    '.wav', '.aif', '.aiff', '.aifc', '.flac', '.mp3', '.ogg', '.opus', '.m4a', '.aac', '.wma', '.rex', '.rx2',
    '.mid', '.midi', '.mp4', '.mov', '.avi',
    '.als', '.alc', '.adg', '.adv', '.agr', '.ams', '.amxd', '.ask', '.asd', '.cfg', '.pack',
    '.vstpreset', '.fxp', '.fxb', '.aupreset', '.nksf', '.nksn',
}
MAX_MESSAGE = 32 * 1024 * 1024
MAX_FILE = 4 * 1024 ** 3      # one received file
MAX_SET = 500 * 1024 * 1024   # an unpacked .als
MAX_PEERS = 8


def is_unc(s):
    """A path to another computer: opening it on Windows can hand that computer your login hash."""
    return s.startswith(('\\\\', '//'))


def may_travel(path):
    """May this local file be sent to the session? Checks the real target, so a link can't disguise it."""
    if is_unc(path):
        return False
    real = os.path.realpath(path)
    return all(os.path.splitext(p)[1].lower() in ALLOWED for p in (path, real))


def may_arrive(rel, role):
    """May a file the other side sends be written under this project-relative name?"""
    parts = [p.rstrip(' .').lower() for p in rel.replace('\\', '/').split('/')]
    ext = os.path.splitext(parts[-1])[1]
    if ext not in ALLOWED or 'remote scripts' in parts:
        return False
    # The host's own set is never replaced from outside: a friend's save lands in _saves/ and needs LOAD THEIR SAVE.
    return not (ext == '.als' and role != 'join' and parts[0] != '_saves')


def drop_unc(s):
    return '' if isinstance(s, str) and is_unc(s) else s


def read_limited(fh):
    data = fh.read(MAX_SET + 1)
    if len(data) > MAX_SET:
        raise ValueError('set is too large')
    return data


def new_secret():
    return base64.b32encode(secrets.token_bytes(16)).decode().rstrip('=').lower()


class Box:
    """AES-256-GCM with a key only the people holding the code have. The relay and Cloudflare see noise."""
    def __init__(self, secret, purpose='session'):
        if purpose == 'lobby':  # friend codes are short: a slow key makes guessing them pointless
            key = slow_key('key', secret)
        else:
            key = hashlib.sha256(('amp-%s:%s' % (purpose, secret)).encode()).digest()
        self.aes = AESGCM(key)

    def seal(self, data):
        nonce = os.urandom(12)
        return nonce + self.aes.encrypt(nonce, data, None)

    def open(self, data):
        return self.aes.decrypt(data[:12], data[12:], None)  # raises for anyone without the code


@functools.lru_cache(maxsize=64)
def slow_key(purpose, friend_id):
    return hashlib.pbkdf2_hmac('sha256', friend_id.encode(), ('amp-lobby-' + purpose).encode(), 300_000)


def lobby_topic(friend_id):
    """The public ntfy topic for a friend code. The code itself never leaves the two computers."""
    return 'amp-' + slow_key('topic', friend_id).hex()[:24]


def seal_presence(friend_id, info):
    return base64.b64encode(Box(friend_id, 'lobby').seal(json.dumps(info).encode())).decode()


def open_presence(friend_id, text):
    return json.loads(Box(friend_id, 'lobby').open(base64.b64decode(text, validate=True)))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


# code = "<tunnel words>.<secret>"
CODE_RE = r'^[a-z0-9]+(?:-[a-z0-9]+)+\.[a-z2-7]{26}$'


def split_code(text):
    """What the friend pasted -> (relay address, secret), or None."""
    text = text.strip()
    if text.startswith(('ws://127.0.0.1:', 'ws://localhost:')):  # tests and fake_friend on this computer
        url, _, secret = text.partition('#')
        return (url, secret) if secret else None
    m = re.search(r'([a-z0-9]+(?:-[a-z0-9]+)+)\.([a-z2-7]{26})(?![a-z0-9])', text.lower())
    return ('wss://%s.trycloudflare.com/s' % m.group(1), m.group(2)) if m else None
