"""
Change the password of the AuraDB database user, and write it into the two files that hold it.

Why this exists (2026-11-30):
    The Aura password was pasted into a chat on 2026-11-16 and had to be changed. The Aura
    console has no "reset password" button: "Recover Database Credentials" only links to a
    page that suggests creating another user or cloning the instance. Running
    `ALTER CURRENT USER SET PASSWORD ...` in the console's Query tab was refused
    ("42NFF permission/access denied"), most likely because the console connects as the
    person signed in to the website, not as the database user. This script connects as the
    database user in .env.aura, the way the tools and the API do, and changes that user's password.

What it does:
    without --apply: connects with .env.aura and shows which user it is. Changes nothing.
    with --apply:    asks for the new password twice (nothing is shown while typing, and it is
                     not stored in the terminal's history), changes it on Aura, connects again
                     with the new password to prove it works, and only then replaces the
                     password line in .env.aura and cloudrun.env.yaml. No other line is touched.

It never prints a password, only its length. It writes no backup, because a backup would be
one more file holding a password. If Aura refuses the change, nothing is changed anywhere.

After it succeeds the deployed site cannot reach the database until it is deployed again
with the new cloudrun.env.yaml:
    gcloud run deploy versenet --source . --region us-central1 --allow-unauthenticated --env-vars-file cloudrun.env.yaml

Usage, from the project root, in your own terminal (it asks for the password):
    python tools/change_aura_password.py            # check only
    python tools/change_aura_password.py --apply    # change it
"""
from __future__ import annotations

import argparse
import getpass
import re
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / '.env.aura'
YAML_FILE = ROOT / 'cloudrun.env.yaml'
MIN_LENGTH = 12


def read_env(path: Path) -> dict:
    if not path.exists():
        sys.exit(f'Missing {path.name}.')
    env = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for key in ('NEO4J_URI', 'NEO4J_USERNAME', 'NEO4J_PASSWORD'):
        if not env.get(key):
            sys.exit(f'{path.name} has no {key}.')
    return env


def current_user(uri: str, user: str, password: str) -> str:
    """Connect, and return the name of the user the server says we are."""
    with GraphDatabase.driver(uri, auth=(user, password), connection_timeout=30) as driver:
        driver.verify_connectivity()
        records, _, _ = driver.execute_query('SHOW CURRENT USER YIELD user', database_='system')
        return records[0]['user']


def problem_with(password: str) -> str | None:
    """Return why a password cannot be used, or None. It must fit inside both files unchanged."""
    if len(password) < MIN_LENGTH:
        return f'it has {len(password)} characters; use at least {MIN_LENGTH}'
    if not re.fullmatch(r'[A-Za-z0-9_\-.~!@#$%^&*+=?]+', password):
        return 'use only letters, digits and _ - . ~ ! @ # $ % ^ & * + = ? (no spaces or quotes)'
    return None


def replace_line(path: Path, pattern: str, new_line: str) -> None:
    """Replace the one line matching pattern, keeping every other line and the file's line endings."""
    raw = path.read_bytes().decode('utf-8')
    newline = '\r\n' if '\r\n' in raw else '\n'
    lines = raw.split(newline)
    hits = [i for i, line in enumerate(lines) if re.match(pattern, line)]
    if len(hits) != 1:
        raise RuntimeError(f'{path.name}: expected one password line, found {len(hits)}')
    lines[hits[0]] = new_line
    path.write_bytes(newline.join(lines).encode('utf-8'))


def main() -> None:
    parser = argparse.ArgumentParser(description='Change the AuraDB password and update .env.aura and cloudrun.env.yaml.')
    parser.add_argument('--apply', action='store_true', help='change the password (without it, only check)')
    args = parser.parse_args()

    env = read_env(ENV_FILE)
    uri, user, old = env['NEO4J_URI'], env['NEO4J_USERNAME'], env['NEO4J_PASSWORD']
    if not YAML_FILE.exists():
        sys.exit(f'Missing {YAML_FILE.name}.')

    print(f'{ENV_FILE.name}: user {user}, password set ({len(old)} characters)')
    try:
        who = current_user(uri, user, old)
    except Exception as exc:  # noqa: BLE001 - any failure here means: cannot go on
        sys.exit(f'Could not connect with {ENV_FILE.name}: {exc}\n'
                 'Is the instance RUNNING in console.neo4j.io? See docs/guide/deployment.md.')
    print(f'connected; the server says this is user "{who}"')

    if not args.apply:
        print('check only, nothing changed. Run again with --apply to change the password.')
        return

    new = getpass.getpass('New password (not shown): ')
    if new != getpass.getpass('Same password again: '):
        sys.exit('The two did not match. Nothing changed.')
    if new == old:
        sys.exit('That is the current password. Nothing changed.')
    reason = problem_with(new)
    if reason:
        sys.exit(f'Not used: {reason}. Nothing changed.')

    # 1. Change it on Aura. If Aura refuses, stop here: nothing has changed anywhere.
    try:
        with GraphDatabase.driver(uri, auth=(user, old), connection_timeout=30) as driver:
            driver.execute_query('ALTER CURRENT USER SET PASSWORD FROM $old TO $new',
                                 old=old, new=new, database_='system')
    except Exception as exc:  # noqa: BLE001
        sys.exit(f'Aura refused the change: {exc}\nNothing changed. The password is still the old one.')
    print('Aura: password changed')

    # 2. Prove the new password works before writing it anywhere.
    try:
        current_user(uri, user, new)
    except Exception as exc:  # noqa: BLE001
        sys.exit(f'The password was changed on Aura, but connecting with the new one failed: {exc}\n'
                 'The two files still hold the OLD password. Put the new one in by hand:\n'
                 f'  {ENV_FILE.name}:      NEO4J_PASSWORD=<new>\n'
                 f'  {YAML_FILE.name}:  NEO4J_PASSWORD: "<new>"')
    print('Aura: connected again with the new password')

    # 3. Write it into both files, one line each.
    failed = []
    for path, pattern, line in (
        (ENV_FILE, r'\s*NEO4J_PASSWORD\s*=', f'NEO4J_PASSWORD={new}'),
        (YAML_FILE, r'\s*NEO4J_PASSWORD\s*:', f'NEO4J_PASSWORD: "{new}"'),
    ):
        try:
            replace_line(path, pattern, line)
            print(f'{path.name}: password line replaced')
        except Exception as exc:  # noqa: BLE001
            failed.append(f'{path.name}: {exc}')
    if failed:
        sys.exit('Aura has the NEW password, but these files could not be updated; put it in by hand:\n  '
                 + '\n  '.join(failed))

    # 4. Read the files back the way the tools do, to be sure they hold what Aura now accepts.
    if read_env(ENV_FILE)['NEO4J_PASSWORD'] != new:
        sys.exit(f'{ENV_FILE.name} does not read back as the new password. Check it by hand.')
    print(f'{ENV_FILE.name} reads back correctly ({len(new)} characters)')
    print('RESULT: password changed. The deployed site needs a deploy now to use it.')


if __name__ == '__main__':
    main()
