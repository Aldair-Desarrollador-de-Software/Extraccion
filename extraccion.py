#pip install --break-system-packages requests beautifulsoup4 ipwhois tldextract playwright && playwright install chromium --with-deps
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Web Recon & Aggressive Ethical Crawler
Herramienta potente de reconnaissance OSINT y descarga masiva de recursos públicos.
USO: python3 aggressive_crawler.py
¡Úsalo SOLO en dominios con permiso explícito!
"""

import os
import socket
import requests
import subprocess
import json
import time
from urllib.parse import urljoin, urlparse, urlencode
from bs4 import BeautifulSoup
from ipwhois import IPWhois
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from playwright.sync_api import sync_playwright
import tldextract
import threading
import sys

# ======================
# Auto-instalador de dependencias (Break System Packages permitido)
# ======================

def install_missing_packages():
    print("[+] Comprobando e instalando dependencias automáticamente...")
    
    # Paquetes pip necesarios
    pip_packages = [
        "requests",
        "beautifulsoup4",
        "ipwhois",
        "tldextract",
        "playwright"
    ]
    
    # Intentar importar cada uno; si falla, instalar
    to_install = []
    for pkg in pip_packages:
        try:
            __import__(pkg.replace("-", "_") if "-" in pkg else pkg)
        except ImportError:
            to_install.append(pkg)
    
    if to_install:
        print(f"[+] Instalando paquetes faltantes: {' '.join(to_install)}")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "--break-system-packages", 
                *to_install
            ])
            print("[✓] Paquetes pip instalados correctamente.")
        except subprocess.CalledProcessError as e:
            print(f"[-] Error instalando paquetes pip: {e}")
            print("    Ejecuta manualmente: pip install --break-system-packages " + " ".join(to_install))
            sys.exit(1)
    else:
        print("[✓] Todas las dependencias pip ya están instaladas.")
    
    # Instalar Chromium para Playwright
    try:
        import playwright
        print("[+] Instalando Chromium para Playwright...")
        subprocess.check_call(["playwright", "install", "chromium", "--with-deps"])
        print("[✓] Chromium instalado.")
    except Exception as e:
        print(f"[-] Error instalando Chromium: {e}")
        print("    Ejecuta manualmente: playwright install chromium --with-deps")

    # Herramientas externas recomendadas (opcional pero muy útil)
    print("\n[+] Herramientas externas recomendadas (WhatWeb):")
    print("    sudo apt install whatweb -y   (o brew install whatweb en macOS)")
    print("    (Puedes continuar sin ellas, pero tendrás menos detección de tecnologías)")

# Ejecutar el auto-instalador al inicio
install_missing_packages()

# ======================
# Configuración agresiva
# ======================

MAX_DEPTH = 4
MAX_THREADS = 20
TIMEOUT = 15
DELAY = 0.2  # Respeto básico (anti-ban)

# Diccionario grande de directorios y archivos sensibles comunes
DIRECTORY_DICTIONARY = [
    # Configs y backups
    ".git/", ".svn/", ".hg/", "backup/", "backups/", "db/", "database/",
    "config.php", "configuration.php", "wp-config.php", "config.inc.php",
    ".env", ".env.bak", ".env.backup", "settings.py", "database.yml",
    
    # Paneles admin comunes
    "admin/", "administrator/", "login/", "wp-admin/", "admin.php", "admin.html",
    "cpanel/", "webmail/", "phpmyadmin/", "admin/login.php", "dashboard/",
    
    # Archivos sensibles
    "robots.txt", "sitemap.xml", "sitemap.xml.gz", ".DS_Store", "crossdomain.xml",
    "clientaccesspolicy.xml", "web.config", ".htaccess", ".htpasswd",
    
    # Backups de sitios
    "backup.sql", "dump.sql", "site.bak", "www.zip", "backup.tar.gz",
    "db_backup.sql", "wordpress.bak/", 
    
    # Otros comunes
    "uploads/", "files/", "media/", "images/", "docs/", "documents/",
    "test/", "dev/", "staging/", "beta/"
]

# Extensiones a descargar agresivamente
VALID_EXTS = [
    ".html", ".htm", ".php", ".asp", ".aspx", ".jsp", ".cfm", ".cgi",
    ".css", ".js", ".json", ".xml", ".txt", ".log", ".bak", ".old", ".~",
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".ico", ".webp", ".bmp",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt",
    ".sql", ".db", ".sqlite", ".mdb", ".zip", ".rar", ".7z", ".tar", ".gz",
    ".env", ".yml", ".yaml", ".ini", ".conf", ".config"
]

# Google Dorks más potentes (2025)
GOOGLE_DORKS = [
    ("Config files", 'ext:env OR ext:yml OR ext:ini OR ext:conf intext:password site:{domain}'),
    ("Database dumps", 'ext:sql OR ext:bak OR ext:old "CREATE TABLE" site:{domain}'),
    ("Admin panels", 'intitle:"admin" intitle:"login" site:{domain}'),
    ("Directory listing", 'intitle:"index of" site:{domain}'),
    ("WordPress config", 'inurl:wp-config.php site:{domain}'),
    ("Exposed .git", 'inurl:".git" site:{domain}'),
    ("Backup files", 'ext:zip OR ext:rar OR ext:tar.gz OR ext:7z "backup" site:{domain}'),
    ("Juicy files", 'ext:log OR ext:txt intext:password OR intext:api_key site:{domain}')
]

lock = threading.Lock()
visited = set()
downloaded = set()

# ======================
# Funciones base (el resto del código sigue igual que antes)
# ======================

def create_structured_folder(base_url):
    domain = urlparse(base_url).netloc.replace(":", "_")
    base_path = Path(domain)
    base_path.mkdir(exist_ok=True)
    
    for sub in ["html", "js", "css", "images", "docs", "archives", "configs", "other"]:
        (base_path / sub).mkdir(exist_ok=True)
    
    return str(base_path)

def get_file_category(url):
    path = urlparse(url).path.lower()
    if any(path.endswith(ext) for ext in [".js"]):
        return "js"
    elif any(path.endswith(ext) for ext in [".css"]):
        return "css"
    elif any(path.endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico"]):
        return "images"
    elif any(path.endswith(ext) for ext in [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".pptx"]):
        return "docs"
    elif any(path.endswith(ext) for ext in [".zip", ".rar", ".7z", ".tar", ".gz"]):
        return "archives"
    elif any(path.endswith(ext) for ext in [".env", ".yml", ".yaml", ".ini", ".conf", ".config", ".sql"]):
        return "configs"
    elif path.endswith((".html", ".htm", ".php")):
        return "html"
    else:
        return "other"

def download_file(url, folder):
    with lock:
        if url in downloaded:
            return
        downloaded.add(url)
    
    try:
        r = requests.get(url, stream=True, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code != 200:
            return
        
        filename = os.path.basename(urlparse(url).path)
        if not filename or filename.endswith("/"):
            filename = "index.html"
        
        category = get_file_category(url)
        filepath = Path(folder) / category / filename
        
        if filepath.exists():
            stem = filepath.stem
            suffix = filepath.suffix
            i = 1
            while filepath.exists():
                filepath = filepath.parent / f"{stem}_{i}{suffix}"
                i += 1
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "wb") as f:
            for chunk in r.iter_content(1024 * 1024):
                if chunk:
                    f.write(chunk)
        
        print(f"[+] DESCARGADO [{category.upper()}]: {filepath}")
    except Exception as e:
        print(f"[-] Error descargando {url}: {e}")
    time.sleep(DELAY)

def extract_links(page_url, html):
    links = set()
    soup = BeautifulSoup(html, "html.parser")
    
    for tag in soup.find_all(["a", "link", "script", "img", "source", "iframe", "frame", "embed"]):
        attr = "href" if tag.name in ["a", "link", "iframe", "frame"] else "src"
        link = tag.get(attr)
        if link:
            full = urljoin(page_url, link)
            links.add(full)
    
    for script in soup.find_all("script"):
        if script.string:
            for word in script.string.split():
                if word.startswith(("http://", "https://", "//")):
                    links.add(word.lstrip("/"))
    
    return links

def crawl(url, folder, depth=0):
    with lock:
        if url in visited or depth > MAX_DEPTH:
            return
        visited.add(url)
    
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (compatible; EthicalCrawler/1.0)'}
        r = requests.get(url, timeout=TIMEOUT, headers=headers)
        
        download_file(url, folder)
        
        if "text/html" not in r.headers.get("Content-Type", ""):
            return
        
        links = extract_links(url, r.text)
        
        parsed_base = urlparse(url)
        same_domain = [l for l in links if urlparse(l).netloc == parsed_base.netloc]
        
        with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
            futures = [executor.submit(download_file, link, folder) for link in links if any(link.lower().endswith(ext) for ext in VALID_EXTS)]
            for future in as_completed(futures):
                pass
        
        html_links = [l for l in same_domain if any(l.lower().endswith(ext) for ext in [".html", ".htm", ".php", "", "/"])]
        with ThreadPoolExecutor(max_workers=10) as executor:
            executor.map(lambda u: crawl(u, folder, depth + 1), html_links[:50])
        
    except Exception as e:
        print(f"[-] Error crawling {url}: {e}")
    time.sleep(DELAY)

def aggressive_dir_enum(base_url, folder):
    print("\n[🔥] Enumeración agresiva de directorios y archivos sensibles...")
    parsed = urlparse(base_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        futures = []
        for path in DIRECTORY_DICTIONARY:
            test_url = urljoin(base, path)
            futures.append(executor.submit(requests.head, test_url, timeout=8, allow_redirects=True))
        
        for future, path in zip(futures, DIRECTORY_DICTIONARY):
            try:
                r = future.result()
                test_url = urljoin(base, path)
                if r.status_code in [200, 301, 302, 403]:
                    status = "ACCESIBLE" if r.status_code == 200 else f"Código {r.status_code}"
                    print(f"[!] {status}: {test_url}")
                    if r.status_code == 200:
                        download_file(test_url, folder)
            except:
                pass

def parse_robots_sitemap(base_url, folder):
    for file in ["robots.txt", "sitemap.xml"]:
        url = urljoin(base_url, file)
        try:
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                download_file(url, folder)
                print(f"[+] {file} encontrado y descargado")
        except:
            pass

def advanced_recon(domain, start_url):
    print("\n[🕵️] Reconnaissance avanzado...")
    
    try:
        ip = socket.gethostbyname(domain)
        whois = IPWhois(ip).lookup_rdap()
        print(f"\nIP: {ip} | Org: {whois.get('network', {}).get('name', 'N/A')} | País: {whois.get('network', {}).get('country', 'N/A')}")
    except:
        pass
    
    try:
        result = subprocess.check_output(["whatweb", "-q", start_url], text=True, stderr=subprocess.DEVNULL)
        print(f"\nTecnologías detectadas:\n{result}")
    except:
        print("WhatWeb no disponible o no instalado")
    
    try:
        resp = requests.get(f"https://crt.sh/?q=%25.{domain}&output=json")
        subs = {e['name_value'].strip().lower() for e in resp.json()}
        print(f"\nSubdominios encontrados ({len(subs)}):")
        for s in sorted(subs)[:30]:
            print(f"  → {s}")
    except:
        pass
    
    print("\n[🔍] Google Dorks recomendados:")
    for name, tmpl in GOOGLE_DORKS:
        query = tmpl.format(domain=domain)
        url = f"https://www.google.com/search?q={requests.utils.quote(query)}"
        print(f"\n→ {name}: {url}")

def main():
    print("""
    ╔══════════════════════════════════════════════════╗
    ║     ADVANCED ETHICAL WEB CRAWLER & RECON         ║
    ║           ¡Modo agresivo + Auto-instalador!      ║
    ╚══════════════════════════════════════════════════╝
    """)
    
    start_url = input("URL objetivo (ej: https://ejemplo.com): ").strip()
    if not start_url.startswith(("http://", "https://")):
        start_url = "https://" + start_url
    
    domain = urlparse(start_url).netloc
    folder = create_structured_folder(start_url)
    
    print(f"\nCarpeta de salida: {folder}")
    print(f"Profundidad máxima: {MAX_DEPTH} | Threads: {MAX_THREADS}")
    
    advanced_recon(domain, start_url)
    parse_robots_sitemap(start_url, folder)
    aggressive_dir_enum(start_url, folder)
    
    print("\n[🚀] Iniciando crawling agresivo y descarga masiva...")
    crawl(start_url, folder)
    
    print("\n[⚡] Analizando enlaces dinámicos con JavaScript...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(start_url, timeout=60000)
            page.wait_for_load_state("networkidle")
            dynamic_links = [a.get_attribute("href") for a in page.query_selector_all("a")]
            browser.close()
            valid_links = [urljoin(start_url, l) for l in dynamic_links if l]
            for link in valid_links[:30]:
                crawl(link, folder, depth=1)
    except Exception as e:
        print(f"Playwright falló: {e}")
    
    print(f"\n[🎯] MISIÓN COMPLETADA. Todo guardado en: {folder}")
    print(f"Archivos descargados: {len(downloaded)} | Páginas visitadas: {len(visited)}")

if __name__ == "__main__":
    main()