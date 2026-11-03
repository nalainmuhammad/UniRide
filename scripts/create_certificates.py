"""Generate a private development CA and server/client certificates for mTLS.
Protect .local/certs. Replace or renew certificates before their expiry in production.
Requires cryptography (installed with the backend's TLS dependencies).
"""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import ipaddress, argparse
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent.parent / ".local/certs")
root = parser.parse_args().output.resolve()
root.mkdir(parents=True, exist_ok=True)
if any(root.glob("*.key")):
    raise SystemExit("Existing keys preserved. Use a separate directory or renew deliberately.")
now = datetime.now(timezone.utc)
def key(): return rsa.generate_private_key(public_exponent=65537, key_size=3072)
def name(value): return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, value)])
def save(prefix, private, certificate):
    (root / f"{prefix}.key").write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (root / f"{prefix}.key").chmod(0o600)
    (root / f"{prefix}.crt").write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
ca_key = key()
ca = (x509.CertificateBuilder().subject_name(name("UniRide private CA")).issuer_name(name("UniRide private CA"))
    .public_key(ca_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
    .not_valid_after(now+timedelta(days=365)).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
    .add_extension(x509.KeyUsage(digital_signature=True,key_encipherment=False,key_cert_sign=True,crl_sign=True,
        content_commitment=False,data_encipherment=False,key_agreement=False,encipher_only=False,decipher_only=False),critical=True)
    .sign(ca_key,hashes.SHA256()))
save("ca",ca_key,ca)
for prefix, purpose in [("server",ExtendedKeyUsageOID.SERVER_AUTH),("client",ExtendedKeyUsageOID.CLIENT_AUTH)]:
    private=key()
    builder=(x509.CertificateBuilder().subject_name(name("UniRide "+prefix)).issuer_name(ca.subject)
        .public_key(private.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=90))
        .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
        .add_extension(x509.ExtendedKeyUsage([purpose]),critical=True))
    if prefix=="server":
        builder=builder.add_extension(x509.SubjectAlternativeName([x509.DNSName("dsa"),x509.DNSName("localhost"),x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),critical=False)
    save(prefix,private,builder.sign(ca_key,hashes.SHA256()))
print(f"Created private mTLS certificates in {root} (90-day leaf validity).")

