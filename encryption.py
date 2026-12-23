from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class Encryption():
    def __init__(self):
        self.generate_keys()
        self._send_key = None
        self._recv_key = None
        self._send_counter = 0
        self._recv_counter = 0
    def generate_keys(self):
        '''
        Generates (private,public) to the class 
        '''
        self._prvkey = x25519.X25519PrivateKey.generate()
        self._pubkey = self._prvkey.public_key()
    # def get_pub_key(self):
    #     return self._pubkey
    def pub_raw(self):
        '''
        Converts a public key into raw bytes to send (Use when sending key bytes)
        '''
        return self._pubkey.public_bytes_raw()

    def get_pub_key_from_bytes(self, data):
        '''
        Converts raw bytes to a public key (Use when receiving key bytes)
        '''
        return x25519.X25519PublicKey.from_public_bytes(bytes(data))
        
    def derive_key(self, secret,info):
        '''
        IDK
        '''
        return HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=info).derive(secret)
    def encode_message(self, data):
        nonce = self._send_counter.to_bytes(12, "big")
        self._send_counter += 1
        return AESGCM(self._send_key).encrypt(nonce,data,None)
    def decode_message(self,data):
        nonce = self._recv_counter.to_bytes(12, "big")
        decrypted = AESGCM(self._recv_key).decrypt(nonce,data,None)
        self._recv_counter += 1
        return decrypted
        
    def get_shared_secret(self, pub_key):
        return self._prvkey.exchange(pub_key)
    def establish_keys(self, secret, is_host):
        host_to_client = self.derive_key(secret, b"Transferr_host_to_client")
        client_to_host = self.derive_key(secret, b"Transferr_client_to_host")

        if is_host:
            self._send_key = host_to_client
            self._recv_key = client_to_host
        else:
            self._send_key = client_to_host
            self._recv_key = host_to_client