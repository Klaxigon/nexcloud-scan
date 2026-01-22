#!/usr/bin/env python3
import subprocess
import shutil
from datetime import datetime
from pathlib import Path

TARGET = "https://cloud.wit.gmbh"
DOMAIN = "cloud.wit.gmbh"

BASE = Path("results") / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
BASE.mkdir(parents=True, exist_ok=True)


def run(cmd, name):
    print(f"\n[+] Starte {name}")
    out = BASE / f"{name}.txt"
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False
        )
        out.write_text(result.stdout)
        print(f"[+] {name} fertig → {out}")
    except FileNotFoundError:
        print(f"[!] {name} nicht gefunden – überspringe")


print("[+] Starte Check nmap")
print(shutil.which("nmap") or "/usr/bin/nmap")

run([
    "nmap",
    "-sV",
    "-p-",
    "--stats-every",
    "10s",
    DOMAIN
], "nmap")

print("[+] Starte Check testssl")
TESTSSL = shutil.which("testssl.sh")

if TESTSSL:
    run([TESTSSL, "--quiet", TARGET], "testssl")
else:
    print("[!] testssl.sh nicht installiert – TLS Scan übersprungen")

print("[+] Starte Check nikto")
if shutil.which("nikto"):
    run(["nikto", "-h", TARGET], "nikto")
else:
    print("[!] nikto nicht installiert – übersprungen")

print("[+] Starte Check nuclei")
if shutil.which("nuclei"):
    run(["nuclei", "-u", TARGET, "-severity", "medium,high,critical"], "nuclei")
else:
    print("[!] nuclei nicht installiert – übersprungen")

print("\n[+] Alle Checks abgeschlossen")
