"""
Find out why the AuraDB connection fails.

"Unable to retrieve routing information" hides the real reason. This script:
  1. connects the way the project does and prints the underlying error;
  2. shows which authority issued the server's security certificate
     (no login is sent for this step);
  3. connects again using the certificate list that ships with Python's
     `certifi` package instead of the Windows one.

The certificate is always verified when the password is sent, and the
password is never printed. Read-only: it counts nodes, nothing is changed.

Usage, from the project root with .venv active:
    python tools/check_aura.py
"""
import os
import socket
import ssl
import sys
import tempfile
from pathlib import Path

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]


def read_env(path: Path) -> dict:
    if not path.exists():
        sys.exit(f'Missing {path.name}.')
    env = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def chain(exc: BaseException) -> str:
    """The error and everything that caused it, innermost last."""
    parts, seen = [], set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        parts.append(f'{type(exc).__name__}: {str(exc)[:300]}')
        exc = exc.__cause__ or exc.__context__
    return '\n      caused by '.join(parts)


def attempt(label: str, uri: str, auth, database) -> bool:
    print(f'\n{label}')
    try:
        with GraphDatabase.driver(uri, auth=auth, connection_timeout=20) as driver:
            driver.verify_connectivity()
            n = driver.execute_query('MATCH (n) RETURN count(n) AS n', database_=database).records[0]['n']
        print(f'  OK - connected, {n:,} nodes')
        return True
    except Exception as exc:  # we want to see every kind of failure
        print(f'  FAILED\n      {chain(exc)}')
        return False


def name_of(field) -> str:
    """('organizationName', 'X'), ('commonName', 'Y') pairs -> 'Y (X)'."""
    flat = {k: v for group in (field or ()) for k, v in group}
    common, org = flat.get('commonName'), flat.get('organizationName')
    return f'{common} ({org})' if common and org else (common or org or '?')


def show_certificates(host: str, port: int = 7687) -> list[str]:
    """Print who issued each certificate the server presents. Sends no login."""
    print(f'\n2. Certificates presented by {host}:{port}')
    issuers = []
    try:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE          # only looking, nothing secret is sent
        with socket.create_connection((host, port), timeout=20) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as tls:
                try:
                    ders = list(tls.get_unverified_chain())      # Python 3.13+
                except AttributeError:
                    ders = [tls.getpeercert(binary_form=True)]
        for i, der in enumerate(ders):
            der = der if isinstance(der, bytes) else der.public_bytes()
            with tempfile.NamedTemporaryFile('w', suffix='.pem', delete=False) as f:
                f.write(ssl.DER_cert_to_PEM_cert(der))
            try:
                info = ssl._ssl._test_decode_cert(f.name)
            finally:
                os.unlink(f.name)
            subject, issuer = name_of(info.get('subject')), name_of(info.get('issuer'))
            issuers.append(issuer)
            print(f'  [{i}] issued to: {subject}\n      issued by: {issuer}\n      valid until: {info.get("notAfter")}')
    except Exception as exc:
        print(f'  could not read the certificates: {chain(exc)}')
    return issuers


def main():
    env = read_env(ROOT / '.env.aura')
    uri = env.get('NEO4J_URI', '')
    user = env.get('NEO4J_USERNAME', '')
    password = env.get('NEO4J_PASSWORD', '')
    database = env.get('NEO4J_DATABASE') or None
    host = uri.split('://', 1)[-1]
    print(f'.env.aura: uri={uri}  username={user}  '
          f'password={"set, " + str(len(password)) + " characters" if password else "MISSING"}'
          f'  database={database or "(default)"}')
    print(f'Python {sys.version.split()[0]}, {ssl.OPENSSL_VERSION}')
    if not (uri and user and password):
        sys.exit('NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD must all be set in .env.aura.')
    auth = (user, password)

    ok = attempt('1. As the project connects (Windows certificate list)', uri, auth, database)
    issuers = show_certificates(host)

    with_certifi = False
    bundle = None
    if not ok:
        try:
            import certifi
            bundle = certifi.where()
            os.environ['SSL_CERT_FILE'] = bundle
            with_certifi = attempt('3. Same connection, with the certifi certificate list', uri, auth, database)
        except ImportError:
            print('\n3. certifi is not installed (pip install certifi), skipped')

    print('\nWhat this means:')
    if ok:
        print('  The connection works. Run the migration.')
    elif with_certifi:
        print('  Windows on this computer does not have the root certificate of the authority that\n'
              '  signs Neo4j Aura, so Python cannot verify it. Nothing is intercepting the connection.\n'
              '  Fix, in this PowerShell window, before running the migration:\n\n'
              f'      $env:SSL_CERT_FILE = "{bundle}"\n'
              '      python tools/migrate_to_aura.py --reset\n')
    else:
        print('  Verification fails even with the standard certificate list. Look at "issued by" above:\n'
              '  a security product or network name there (antivirus, VPN, firewall) means that program\n'
              '  is replacing the certificate. A public authority name means something else is wrong;\n'
              '  send the full output.')
        if issuers:
            print(f'  Issuers seen: {"; ".join(dict.fromkeys(issuers))}')


if __name__ == '__main__':
    main()
