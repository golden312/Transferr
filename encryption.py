from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def generate_keys():
    '''
    Returns (private,public) 
    '''
    prvkey = x25519.X25519PrivateKey.generate()
    pubkey = prvkey.public_key()
    return (prvkey,pubkey)

def pub_raw(key):
    '''
    Converts a public key into raw bytes to send (Use when sending key bytes)
    '''
    return key.public_bytes_raw()

def get_pub_key_from_bytes(data):
    '''
    Converts raw bytes to a public key (Use when receiving key bytes)
    '''
    return x25519.X25519PublicKey.from_public_bytes(data)
    
def derive_key(secret):
    '''
    IDK
    '''
    return HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=b"Transferr_encryption").derive(secret)
def decode_message(priv_key,pub_key,data):
    '''
    Using the local private key and the other person's public key, derive data encoded by X22519
    '''


