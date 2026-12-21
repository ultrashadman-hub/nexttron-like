import json
import time
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

UID_FILE = Path("Uid_bd.json")
TOKEN_FILE = Path("token_bd.json")

API_URL = "https://all-in-one-jwt.vercel.app/api/token"
MAX_WORKERS = 20
TIMEOUT = 15

print("\n========== JWT TOKEN GENERATOR (OB56) ==========\n")

if not TOKEN_FILE.exists():
    TOKEN_FILE.write_text("[]\n", encoding="utf-8")
    print("[+] token_bd.json created!")

if not UID_FILE.exists():
    print("[ERROR] Uid_bd.json not found!")
    raise SystemExit(1)

try:
    raw_lines = [
        line for line in UID_FILE.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    ]
    accounts = json.loads("\n".join(raw_lines))
except Exception as e:
    print(f"[ERROR] Invalid JSON in Uid_bd.json: {e}")
    raise SystemExit(1)

if not isinstance(accounts, list) or not accounts:
    print("[ERROR] Invalid or empty Uid_bd.json")
    raise SystemExit(1)

total = len(accounts)
results = [None] * total

print(f"[*] Total Accounts: {total}")
print(f"[*] Workers: {MAX_WORKERS}")
print(f"[*] API: {API_URL}")
print("[*] Starting generation...\n")

print_lock = threading.Lock()


def extract_token(data):
    if isinstance(data, str) and data.strip():
        return data.strip()

    if isinstance(data, dict):
        for key in ("token", "Token", "jwt_token", "jwt", "Access_Token"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        for key in ("data", "result", "response"):
            if key in data:
                token = extract_token(data[key])
                if token:
                    return token

    if isinstance(data, list):
        for item in data:
            token = extract_token(item)
            if token:
                return token

    return None


def generate(index, account):
    if not isinstance(account, dict):
        with print_lock:
            print(f"[{index+1}/{total}] INVALID ACCOUNT")
        return

    uid = str(account.get("uid", "")).strip()
    password = str(account.get("password", "")).strip()

    if not uid or not password:
        with print_lock:
            print(f"[{index+1}/{total}] MISSING UID/PASSWORD")
        return

    try:
        with requests.Session() as session:
            response = session.get(
                API_URL,
                params={"uid": uid, "password": password},
                headers={
                    "Accept": "application/json",
                    "User-Agent": "JWT-Token-Generator/4.0"
                },
                timeout=TIMEOUT
            )
            response.raise_for_status()

            try:
                data = response.json()
            except ValueError:
                data = response.text

            token = extract_token(data)
            if not token:
                raise ValueError("Token not found in response")

            results[index] = {"token": token}
            with print_lock:
                print(f"[{index+1}/{total}] SUCCESS ({uid})")

    except Exception as e:
        with print_lock:
            print(f"[{index+1}/{total}] FAILED ({uid}): {e}")


start_time = time.time()

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    list(executor.map(lambda item: generate(item[0], item[1]), enumerate(accounts)))

valid = [item for item in results if item is not None]
failed = total - len(valid)
elapsed = round(time.time() - start_time, 2)

print("\n========== GENERATION RESULT ==========")
print(f"TOTAL: {total}")
print(f"SUCCESS: {len(valid)}")
print(f"FAILED: {failed}")
print(f"TIME: {elapsed}s")

if valid:
    tmp = TOKEN_FILE.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(valid, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )
    tmp.replace(TOKEN_FILE)
    print("\n[+] OLD TOKENS REMOVED")
    print("[+] NEW TOKENS SAVED")
    print(f"[+] FILE: {TOKEN_FILE}")
    print(f"[+] NEW TOKEN COUNT: {len(valid)}")
else:
    print("\n[!] NO NEW TOKENS GENERATED")
    print("[!] OLD TOKENS PRESERVED")

print("\n========== FINISHED ==========")
