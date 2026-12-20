"""
Run this script to regenerate SSL certificates for your local network.
Usage: python gen_cert.py
"""
import ipaddress
import datetime
import socket
import sys

try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
except ImportError:
    print("Installing cryptography...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "cryptography"])
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return socket.gethostbyname(socket.gethostname())

local_ip = get_local_ip()
print(f"Detected local IP: {local_ip}")

# You can add more IPs here for your network devices
extra_ips = [
    '192.168.1.27',
    '192.168.1.28',
]

# Build SAN IP list
san_ips = [
    x509.IPAddress(ipaddress.IPv4Address('127.0.0.1')),
    x509.IPAddress(ipaddress.IPv4Address(local_ip)),
]
for ip in extra_ips:
    san_ips.append(x509.IPAddress(ipaddress.IPv4Address(ip)))

key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

subject = issuer = x509.Name([
    x509.NameAttribute(NameOID.COMMON_NAME, u'AI Interview Monitor'),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, u'Local Network'),
])

cert = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(issuer)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(datetime.datetime.utcnow())
    .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=825))
    .add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName(u'localhost'),
            *san_ips,
        ]),
        critical=False,
    )
    .sign(key, hashes.SHA256())
)

with open('cert.pem', 'wb') as f:
    f.write(cert.public_bytes(serialization.Encoding.PEM))

with open('key.pem', 'wb') as f:
    f.write(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()
    ))

print("\n✅ cert.pem and key.pem generated successfully!")
print(f"📋 Valid for: localhost, 127.0.0.1, {local_ip}, {', '.join(extra_ips)}")
print("\n📱 Next steps for other devices:")
print(f"  1. Open browser on the other device")
print(f"  2. Go to: https://{local_ip}:5000")
print(f"  3. Click 'Advanced' → 'Proceed anyway' / 'Accept Risk'")
print(f"  4. Now Socket.IO and WebRTC will work!")
