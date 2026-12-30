from time import perf_counter
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

N, msg = 40, b"a" * 37
algo = ec.ECDSA(hashes.SHA256())

def mesurer(f):
    debut = perf_counter()
    for _ in range(N):
        f()
    return (perf_counter() - debut) * 1000 / N

cle = ec.generate_private_key(ec.SECP256K1())
pub = cle.public_key()
sig = cle.sign(msg, algo)
keygen = mesurer(lambda: ec.generate_private_key(ec.SECP256K1()).public_key())
sign = mesurer(lambda: cle.sign(msg, algo))
verify = mesurer(lambda: pub.verify(sig, msg, algo))
print(f"keygen={keygen:.2f} ms  sign={sign:.2f} ms  verify={verify:.2f} ms  verif/s={1000/verify:.1f}")
