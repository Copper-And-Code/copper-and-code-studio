# native_noise: the encryption of the ESPHome native API, for native_api. Not ESPHome, not
# affiliated with it.
# SPDX-License-Identifier: MIT
#
# Home Assistant encrypts the native API with the Noise protocol Noise_NNpsk0_25519_ChaChaPoly_SHA256,
# with a key of 32 bytes that both sides know (the "encryption key" of the device). This module is
# the side of the board, the responder, written from the specifications: Noise (revision 34),
# X25519 (RFC 7748), ChaCha20-Poly1305 (RFC 8439), HMAC (RFC 2104) and HKDF as Noise defines it.
# It needs only hashlib.sha256 and big integers; ChaCha20 runs as viper code where the port has it.
#
# Security: written for this project with the help of an AI assistant and reviewed by no one else.
# Not constant-time (X25519 on big integers, ChaCha20 on its own code); only the tag is compared in
# constant time. Checked against the test vectors of RFC 7748 and RFC 8439, by hand, and against
# aioesphomeapi by the tests. It keeps the panel's traffic from whoever listens on the home network;
# it is not meant to stand against timing measurements, nor to be used as a library elsewhere.
#
#   responder = Responder(key, b"NoiseAPIInit\x00\x00")
#   responder.read_first(message)          # False: wrong key
#   for _ in responder.answer():           # the slow part, a little at each step
#       pass
#   message = responder.reply              # to send back
#   receive, send = responder.split()      # Cipher objects: send.encrypt(data), receive.decrypt(data)

import hashlib
import os

PROTOCOL = b"Noise_NNpsk0_25519_ChaChaPoly_SHA256"
P = (1 << 255) - 19
A24 = 121665
LADDER_STEP = 8                 # bits of X25519 between two yields of answer()


class AuthenticationError(ValueError):
    """A message whose tag is wrong: another key, or changed on the way."""


# ---- X25519 (RFC 7748) ----

def _clamp(scalar):
    k = bytearray(scalar)
    k[0] &= 248
    k[31] &= 127
    k[31] |= 64
    return int.from_bytes(k, "little")


def x25519_steps(scalar, u_bytes, result):
    """X25519(scalar, u), as a generator that yields every LADDER_STEP bits; result[0] gets the
    32 bytes. The Montgomery ladder of RFC 7748, section 5."""
    k = _clamp(scalar)
    u = bytearray(u_bytes)
    u[31] &= 127
    x1 = int.from_bytes(u, "little")
    x2, z2, x3, z3 = 1, 0, x1, 1
    swap = 0
    for t in range(254, -1, -1):
        bit = (k >> t) & 1
        swap ^= bit
        if swap:
            x2, x3, z2, z3 = x3, x2, z3, z2
        swap = bit
        a = x2 + z2
        aa = a * a % P
        b = x2 - z2
        bb = b * b % P
        e = aa - bb
        c = x3 + z3
        d = x3 - z3
        da = d * a % P
        cb = c * b % P
        x3 = (da + cb) * (da + cb) % P
        z3 = x1 * (da - cb) * (da - cb) % P
        x2 = aa * bb % P
        z2 = e * (aa + A24 * e) % P
        if t % LADDER_STEP == 0:
            yield
    if swap:
        x2, z2 = x3, z3
    # 1/z2 = z2^(p-2), square and multiply, also a little at a time
    inverse, exponent = 1, P - 2
    for t in range(254, -1, -1):
        inverse = inverse * inverse % P
        if (exponent >> t) & 1:
            inverse = inverse * z2 % P
        if t % (LADDER_STEP * 4) == 0:
            yield
    result[0] = (x2 * inverse % P).to_bytes(32, "little")


def x25519(scalar, u_bytes):
    result = [None]
    for _ in x25519_steps(scalar, u_bytes, result):
        pass
    return result[0]


BASE = (9).to_bytes(32, "little")


# ---- ChaCha20 (RFC 8439, section 2.3) ----

def _rounds_python(x):
    """The 20 rounds of ChaCha20 on 16 words, in Python: for ports without viper."""
    w = list(x)
    for _ in range(10):
        for a, b, c, d in ((0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15),
                           (0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13), (3, 4, 9, 14)):
            w[a] = (w[a] + w[b]) & 0xFFFFFFFF
            v = w[d] ^ w[a]
            w[d] = ((v << 16) | (v >> 16)) & 0xFFFFFFFF
            w[c] = (w[c] + w[d]) & 0xFFFFFFFF
            v = w[b] ^ w[c]
            w[b] = ((v << 12) | (v >> 20)) & 0xFFFFFFFF
            w[a] = (w[a] + w[b]) & 0xFFFFFFFF
            v = w[d] ^ w[a]
            w[d] = ((v << 8) | (v >> 24)) & 0xFFFFFFFF
            w[c] = (w[c] + w[d]) & 0xFFFFFFFF
            v = w[b] ^ w[c]
            w[b] = ((v << 7) | (v >> 25)) & 0xFFFFFFFF
    return [(w[i] + x[i]) & 0xFFFFFFFF for i in range(16)]


def _block_python(state):
    words = [int.from_bytes(state[i:i + 4], "little") for i in range(0, 64, 4)]
    return b"".join(word.to_bytes(4, "little") for word in _rounds_python(words))


# The same, as viper code: every value goes through a 32-bit store, so it is right on 32-bit and
# 64-bit ports alike. Compiled from a string, so that the module also loads where viper is missing.
_VIPER = '''
@micropython.viper
def _qr(w: ptr32, a: int, b: int, c: int, d: int):
    w[a] = uint(w[a]) + uint(w[b])
    v = uint(w[d]) ^ uint(w[a])
    w[d] = (v << 16) | (v >> 16)
    w[c] = uint(w[c]) + uint(w[d])
    v = uint(w[b]) ^ uint(w[c])
    w[b] = (v << 12) | (v >> 20)
    w[a] = uint(w[a]) + uint(w[b])
    v = uint(w[d]) ^ uint(w[a])
    w[d] = (v << 8) | (v >> 24)
    w[c] = uint(w[c]) + uint(w[d])
    v = uint(w[b]) ^ uint(w[c])
    w[b] = (v << 7) | (v >> 25)

@micropython.viper
def _block_viper(state: ptr32, out: ptr32):
    for i in range(16):
        out[i] = state[i]
    for _ in range(10):
        _qr(out, 0, 4, 8, 12)
        _qr(out, 1, 5, 9, 13)
        _qr(out, 2, 6, 10, 14)
        _qr(out, 3, 7, 11, 15)
        _qr(out, 0, 5, 10, 15)
        _qr(out, 1, 6, 11, 12)
        _qr(out, 2, 7, 8, 13)
        _qr(out, 3, 4, 9, 14)
    for i in range(16):
        out[i] = uint(out[i]) + uint(state[i])
'''
_block_viper = None
try:
    import micropython  # noqa: F401
    _scope = {"micropython": micropython}
    exec(_VIPER, _scope)
    _block_viper = _scope["_block_viper"]
except Exception:                       # CPython, or a port without viper
    pass

VIPER = _block_viper is not None


def chacha20(key, counter, nonce, data):
    """data XOR the keystream of ChaCha20 for key (32 bytes), counter and nonce (12 bytes)."""
    state = bytearray(b"expand 32-byte k" + key + b"\0\0\0\0" + nonce)
    out = bytearray(len(data))
    block = bytearray(64)
    for start in range(0, len(data), 64):
        state[48:52] = (counter & 0xFFFFFFFF).to_bytes(4, "little")
        if VIPER:
            _block_viper(state, block)
        else:
            block[:] = _block_python(state)
        chunk = data[start:start + 64]
        for i in range(len(chunk)):
            out[start + i] = chunk[i] ^ block[i]
        counter += 1
    return bytes(out)


# ---- Poly1305 (RFC 8439, section 2.5) ----

P1305 = (1 << 130) - 5


def poly1305(key, message):
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:32], "little")
    acc = 0
    for start in range(0, len(message), 16):
        chunk = message[start:start + 16]
        acc = (acc + int.from_bytes(chunk, "little") + (1 << (8 * len(chunk)))) * r % P1305
    return ((acc + s) & ((1 << 128) - 1)).to_bytes(16, "little")


def _pad16(data):
    return b"\0" * (-len(data) % 16)


def _tag(key, nonce, ad, ciphertext):
    one_time = chacha20(key, 0, nonce, b"\0" * 32)
    message = ad + _pad16(ad) + ciphertext + _pad16(ciphertext) + len(ad).to_bytes(8, "little") + len(ciphertext).to_bytes(8, "little")
    return poly1305(one_time, message)


def seal(key, nonce, ad, plaintext):
    """ChaCha20-Poly1305: the ciphertext followed by its tag of 16 bytes (RFC 8439, 2.8)."""
    ciphertext = chacha20(key, 1, nonce, plaintext)
    return ciphertext + _tag(key, nonce, ad, ciphertext)


def _same(a, b):
    if len(a) != len(b):
        return False
    difference = 0
    for x, y in zip(a, b):
        difference |= x ^ y
    return difference == 0


def open_sealed(key, nonce, ad, sealed):
    """The plaintext of seal(); AuthenticationError if the tag is not right."""
    if len(sealed) < 16:
        raise AuthenticationError("too short")
    ciphertext, tag = sealed[:-16], sealed[-16:]
    if not _same(_tag(key, nonce, ad, ciphertext), tag):
        raise AuthenticationError("wrong tag")
    return chacha20(key, 1, nonce, ciphertext)


# ---- HMAC-SHA256 and the HKDF of Noise ----

def sha256(data):
    return hashlib.sha256(data).digest()


def hmac_sha256(key, data):
    if len(key) > 64:
        key = sha256(key)
    key = key + b"\0" * (64 - len(key))
    inner = bytes(byte ^ 0x36 for byte in key)
    outer = bytes(byte ^ 0x5C for byte in key)
    return sha256(outer + sha256(inner + data))


def hkdf(chaining_key, material, outputs):
    temp = hmac_sha256(chaining_key, material)
    first = hmac_sha256(temp, b"\x01")
    second = hmac_sha256(temp, first + b"\x02")
    if outputs == 2:
        return first, second
    return first, second, hmac_sha256(temp, second + b"\x03")


# ---- Noise ----

class Cipher:
    """A CipherState of Noise after the handshake: a key and a counter of messages."""

    def __init__(self, key):
        self.key = key
        self.n = 0

    def _nonce(self):
        nonce = b"\0\0\0\0" + self.n.to_bytes(8, "little")
        self.n += 1
        return nonce

    def encrypt(self, plaintext, ad=b""):
        return seal(self.key, self._nonce(), ad, plaintext)

    def decrypt(self, sealed, ad=b""):
        return open_sealed(self.key, self._nonce(), ad, sealed)


class Responder:
    """The responder of Noise_NNpsk0_25519_ChaChaPoly_SHA256: -> psk, e  <- e, ee."""

    def __init__(self, psk, prologue=b"", ephemeral=None):
        if len(psk) != 32:
            raise ValueError("the key is 32 bytes")
        self.psk = psk
        self.h = PROTOCOL + b"\0" * (32 - len(PROTOCOL)) if len(PROTOCOL) <= 32 else sha256(PROTOCOL)
        self.ck = self.h
        self.k = None
        self.n = 0
        self._mix_hash(prologue)
        self.private = ephemeral or os.urandom(32)        # tests give a fixed one
        self.remote = None
        self.reply = None

    def _mix_hash(self, data):
        self.h = sha256(self.h + data)

    def _mix_key(self, material):
        self.ck, key = hkdf(self.ck, material, 2)
        self.k, self.n = key, 0

    def _mix_key_and_hash(self, material):
        self.ck, temp_h, key = hkdf(self.ck, material, 3)
        self._mix_hash(temp_h)
        self.k, self.n = key, 0

    def _nonce(self):
        nonce = b"\0\0\0\0" + self.n.to_bytes(8, "little")
        self.n += 1
        return nonce

    def _encrypt_and_hash(self, plaintext):
        sealed = seal(self.k, self._nonce(), self.h, plaintext)
        self._mix_hash(sealed)
        return sealed

    def _decrypt_and_hash(self, sealed):
        plaintext = open_sealed(self.k, self._nonce(), self.h, sealed)
        self._mix_hash(sealed)
        return plaintext

    def read_first(self, message):
        """The initiator's first message: psk, e, then its payload. False if the key is not the
        same as the initiator's."""
        if len(message) < 48:
            return False
        self._mix_key_and_hash(self.psk)
        self.remote = message[:32]
        self._mix_hash(self.remote)
        self._mix_key(self.remote)                       # e with a psk also mixes the key
        try:
            self._decrypt_and_hash(message[32:])
        except AuthenticationError:
            return False
        return True

    def answer(self):
        """The reply: e, ee, and an empty payload, into self.reply. A generator: the two X25519
        take most of the time, and yield now and then so that the screen keeps going."""
        public = [None]
        for _ in x25519_steps(self.private, BASE, public):
            yield
        self._mix_hash(public[0])
        self._mix_key(public[0])
        shared = [None]
        for _ in x25519_steps(self.private, self.remote, shared):
            yield
        self._mix_key(shared[0])
        self.reply = public[0] + self._encrypt_and_hash(b"")

    def split(self):
        """(receive, send): the Ciphers of the two directions after the handshake."""
        first, second = hkdf(self.ck, b"", 2)
        return Cipher(first), Cipher(second)
