from hashlib import sha256
from ecdsa.curve import SECP256K1 as C
from ecdsa.signature import sign
from ecdsa.verification import verify

n = C.n
inv = lambda x: pow(x, -1, n)
H = lambda m: int.from_bytes(sha256(m).digest(), "big") % n

d, k = 0x1234567890ABCDEF * 3**80 % n, 0xFEDCBA987654321 * 5**60 % n
Q = C.scalar_mult(d, C.G)
m1, m2 = b"Alice paie Bob 10", b"Alice paie Eve 50"
e1, e2 = H(m1), H(m2)

print("== Attaque 1 : nonce reutilise ==")
r, s1 = sign(d, m1, k=k, low_s=False)
r_, s2 = sign(d, m2, k=k, low_s=False)
kt = (e1 - e2) * inv(s1 - s2) % n
print("r1 == r2 :", r == r_)
print("cle retrouvee :", (s1 * kt - e1) * inv(r) % n == d)
print("avec RFC 6979, r1 == r2 :", sign(d, m1)[0] == sign(d, m2)[0])

print("== Attaque 2 : nonces lies (k2 = k1 + 7) ==")
r1, s1 = sign(d, m1, k=k, low_s=False)
r2, s2 = sign(d, m2, k=k + 7, low_s=False)
a = s2 * inv(s1) % n
print("r1 != r2 :", r1 != r2)
print("cle retrouvee :", (e2 - a * e1 - s2 * 7) * inv(a * r1 - r2) % n == d)

print("== Attaque 3 : malleabilite ==")
r, s = sign(d, m1)
v = (r, n - s)
tx = lambda g: sha256(m1 + g[0].to_bytes(32, "big") + g[1].to_bytes(32, "big")).hexdigest()[:16]
print("variante acceptee sans low-s :", verify(Q, m1, v))
print("variante acceptee avec low-s strict :", verify(Q, m1, v, strict_low_s=True))
print("tx_id :", tx((r, s)), "->", tx(v))
