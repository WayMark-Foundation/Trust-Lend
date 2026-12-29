import base64
import os
import time

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _new_key():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


PRIVATE_PEM, PUBLIC_PEM = _new_key()
OTHER_PRIVATE_PEM, _ = _new_key()  # a different key, for bad-signature tests

# The service reads the public key from this variable.
os.environ["JWT_PUBLIC_KEY_B64"] = base64.b64encode(PUBLIC_PEM).decode()


def make_token(sub="lending", role="service", expires_in=3600,
               issuer="trustlend-identity", audience="trustlend", key=None):
    now = int(time.time())
    claims = {"sub": sub, "role": role, "iss": issuer, "aud": audience,
              "iat": now, "exp": now + expires_in}
    return jwt.encode(claims, key or PRIVATE_PEM, algorithm="RS256")


def auth_headers(**kwargs):
    return {"Authorization": f"Bearer {make_token(**kwargs)}"}