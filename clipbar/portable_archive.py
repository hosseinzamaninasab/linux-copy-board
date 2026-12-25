"""Authenticated encrypted backup for explicitly chosen text clips.

No network operation; no automatic export. Ciphertext is authenticated via AES-GCM.
Locked items, binary images/files and identifiable credential patterns are excluded.
"""
from __future__ import annotations
import json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b'LCB1'
AAD = b'Linux Copy Board encrypted text archive v1'
MAX_IMPORT_BYTES = 128 * 1024 * 1024


def _key(password, salt):
    if len(password) < 10: raise ValueError('Use a passphrase of at least 10 characters.')
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode('utf-8'))


def encrypted_archive(items, password):
    salt, nonce = os.urandom(16), os.urandom(12)
    payload = json.dumps({'version':1, 'items':items}, ensure_ascii=False).encode('utf-8')
    if len(payload) + 48 > MAX_IMPORT_BYTES: raise ValueError('Archive exceeds the 128 MiB transfer safety limit. Export smaller sets.')
    return MAGIC + salt + nonce + AESGCM(_key(password, salt)).encrypt(nonce, payload, AAD)


def read_archive(data, password):
    if len(data)>MAX_IMPORT_BYTES or len(data)<48 or not data.startswith(MAGIC): raise ValueError('Invalid or oversized archive.')
    raw=AESGCM(_key(password,data[4:20])).decrypt(data[20:32], data[32:], AAD)
    obj=json.loads(raw); items=obj.get('items') if isinstance(obj,dict) and obj.get('version')==1 else None
    if not isinstance(items,list):raise ValueError('Invalid archive items.')
    for item in items:
        if not isinstance(item,dict) or set(item)!={'title','text'} or not isinstance(item['title'],str) or not isinstance(item['text'],str):
            raise ValueError('Invalid archive item.')
    return items
