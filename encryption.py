from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

bob_private = x25519.X25519PrivateKey.generate()
bob_public = bob_private.public_key()

def generate_keys():
    '''
    returns private,public key objects
    '''
    prvkey = x25519.X25519PrivateKey.generate()
    pubkey = prvkey.public_key()
    return (prvkey,pubkey)

def pub_raw(key):
    return key.public_bytes_raw()

def get_pub_key_from_bytes(bytes):
    return x25519.X25519PublicKey.from_public_bytes(bytes)
    
def derive_key(secret):
    return HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=b"Transferr_encryption").derive(secret)

