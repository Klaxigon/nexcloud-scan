#!/usr/bin/env python3
import subprocess
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

TARGET = "https://brillant-cleaning.de/"
DOMAIN = "brillant-cleaning.de"          # Besser ohne Leerzeichen
BASE = Path("results") / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
BASE.mkdir(parents=True, exist_ok=True)

WORDLIST = "/usr/share/wordlists/dirb/common.txt"
EXTENDED_WORDLIST = "/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt"

def run(cmd: List[str], name: str, timeout: int = 1800, check: bool = False) -> None:
    """Führt einen Befehl aus und speichert die Ausgabe."""
    print(f"\n[+] Starte {name}...")
    out_file = BASE / f"{name}.txt"
    
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=check
        )
        out_file.write_text(result.stdout)
        
        print(f"[+] {name} abgeschlossen → {out_file}")
        
        if result.returncode != 0:
            print(f"   [!] Warnung: {name} exited with code {result.returncode}")
            
    except FileNotFoundError:
        print(f"[!] {name} nicht gefunden (Tool nicht installiert)")
    except subprocess.TimeoutExpired:
        print(f"[!] {name} Timeout nach {timeout} Sekunden")
    except Exception as e:
        print(f"[!] Fehler bei {name}: {e}")


def main():
    print(f"[+] Security Scan für {TARGET} gestartet")
    print(f"[+] Ergebnisse werden gespeichert in: {BASE}\n")

    run(["nmap", "-sS", "-sV", "-O", "-Pn", "-T4", "-p-", "--script=vuln", DOMAIN], 
        "nmap_full", timeout=1200)
    
    run(["nmap", "-sV", "--script=http-enum,http-vuln*,http-sql-injection,http-headers", 
         TARGET.replace("https://", "").rstrip("/"), "-p80,443"], 
        "nmap_web")

    run(["curl", "-I", "-L", "-v", "--max-time", "30", TARGET], "headers")
    run(["curl", "-s", f"https://securityheaders.com/?q={TARGET}&followRedirects=on", 
         "-o", str(BASE / "securityheaders.html")], "securityheaders_com")

    if shutil.which("testssl.sh"):
        run(["testssl.sh", "--quiet", "--color", "0", "--fast", TARGET], "testssl")
    else:
        print("[!] testssl.sh nicht installiert → `sudo apt install testssl.sh`")

    if shutil.which("sslyze"):
        run(["sslyze", "--regular", TARGET], "sslyze")

    run(["whatweb", "-a3", TARGET], "whatweb")

    if shutil.which("gobuster"):
        run([
            "gobuster", "dir", "-u", TARGET, "-w", WORDLIST, 
            "-t", "50", "-e", "--random-agent", "-k"
        ], "gobuster_common")
        
        run(["gobuster", "dir", "-u", TARGET, "-w", EXTENDED_WORDLIST, "-t", "30", "-e", "-k"], "gobuster_extended")

    if shutil.which("nikto"):
        run(["nikto", "-h", TARGET, "-Tuning", "x", "-maxtime", "15m"], "nikto")

    if shutil.which("nuclei"):
        subprocess.run(["nuclei", "-update-templates"], check=False, timeout=60)
        run([
            "nuclei", "-u", TARGET, 
            "-severity", "low,medium,high,critical",
            "-etags", "dos,network,ssl",
            "-c", "80", "-silent"
        ], "nuclei_full", timeout=900)

    if shutil.which("sqlmap"):
        print("[+] Starte sqlmap (kann mehrere Minuten dauern)...")
        run([
            "sqlmap", "-u", TARGET, "--batch", "--level=3", "--risk=2",
            "--random-agent", "--threads=3", "--dbs", "--technique=BEUSTQ",
            "--flush-session"
        ], "sqlmap", timeout=3600)

    if shutil.which("subfinder"):
        run(["subfinder", "-d", DOMAIN, "-o", str(BASE / "subdomains.txt")], "subfinder")

    if shutil.which("amass"):
        run(["amass", "enum", "-passive", "-d", DOMAIN, "-o", str(BASE / "amass.txt")], "amass")

    run(["curl", "-s", f"https://crt.sh/?q=%25.{DOMAIN}&output=json"], "crt_sh")

    print("\n" + "="*70)
    print("[+] Scan abgeschlossen!")
    print(f"[+] Alle Ergebnisse: {BASE.resolve()}")
    print("[+] Schnellfilter: `grep -E 'CRITICAL|HIGH|VULN|SQL|XSS|403|429|500' *.txt`")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Scan durch Benutzer abgebrochen.")
        sys.exit(1)
