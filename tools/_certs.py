"""
Make Python trust the certificate authority that signs Neo4j AuraDB.

Aura's certificate is signed by "SSL.com TLS RSA Root CA 2022". Windows
downloads root certificates only when a Windows program first needs them, and
Python does not trigger that, so on a computer that has never met this root
every Aura connection fails with the unhelpful message
"Unable to retrieve routing information" (found 2026-11-16; diagnose with
tools/check_aura.py).

Importing this module points Python at the certificate list that ships with
the `certifi` package (Mozilla's list), in addition to the Windows one.
Certificates are still verified. It does nothing if SSL_CERT_FILE is already
set or certifi is not installed.

Usage, at the top of any tool that connects to Aura:
    import _certs  # noqa: F401
"""
import os

try:
    import certifi
    os.environ.setdefault('SSL_CERT_FILE', certifi.where())
except ImportError:  # the connection may still work with the system list
    pass
