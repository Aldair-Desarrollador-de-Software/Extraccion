<div align="center">

# 🔎 Extracción — Advanced Web Recon & Crawler

**Herramienta de reconocimiento OSINT y descarga masiva de recursos públicos para auditorías de seguridad autorizadas.**

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Estado](https://img.shields.io/badge/estado-en%20desarrollo-yellow)
![Uso](https://img.shields.io/badge/uso-solo%20con%20autorización-red)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)

</div>

---

## ⚠️ Aviso legal e importante

> Esta herramienta realiza **enumeración de directorios, crawling agresivo y descarga masiva de recursos** de un dominio, incluyendo rutas sensibles (paneles de administración, backups, archivos de configuración, etc.).
>
> **Úsala ÚNICAMENTE en dominios de tu propiedad o sobre los que tengas autorización explícita y por escrito para realizar pruebas de seguridad.** Escanear o descargar recursos de sitios de terceros sin permiso puede constituir un delito en la mayoría de los países (por ejemplo, bajo leyes de acceso no autorizado a sistemas informáticos). El autor y los colaboradores de este repositorio no se hacen responsables del uso indebido de esta herramienta.

## 📑 Tabla de contenido

- [Descripción](#-descripción)
- [Características](#-características)
- [Tecnologías](#-tecnologías)
- [Requisitos previos](#-requisitos-previos)
- [Instalación](#-instalación)
- [Uso](#-uso)
- [Qué hace internamente](#-qué-hace-internamente)
- [Estructura de salida](#-estructura-de-salida)
- [Configuración / parámetros](#-configuración--parámetros)
- [Roadmap](#-roadmap)
- [Contribuir](#-contribuir)
- [Licencia](#-licencia)
- [Autor](#-autor)

## 📖 Descripción

**Extracción** es un script en Python para **reconocimiento (recon) OSINT** y **crawling** de un dominio objetivo. Combina:

- Información de red (IP, WHOIS, tecnologías usadas)
- Enumeración de subdominios vía Certificate Transparency (`crt.sh`)
- Rastreo (crawling) recursivo de enlaces, incluyendo contenido renderizado con JavaScript (Playwright)
- Descarga organizada de los recursos públicos encontrados, clasificados por tipo de archivo

Pensado para flujos de trabajo de **pentesting autorizado**, auditorías internas o recolección de inventario de activos públicos de un dominio propio.

## ✨ Características

- 🧠 **Auto-instalador de dependencias**: instala automáticamente los paquetes de Python y el navegador Chromium (Playwright) si faltan.
- 🌐 **Reconocimiento de red**: resolución de IP, consulta WHOIS/RDAP y detección de tecnologías con `whatweb` (si está instalado).
- 🔗 **Enumeración de subdominios** a través de los registros de Certificate Transparency (`crt.sh`).
- 🕷️ **Crawler recursivo multihilo** con control de profundidad (`MAX_DEPTH`) y concurrencia (`MAX_THREADS`).
- 🧭 **Soporte para contenido dinámico**: usa Playwright (Chromium headless) para extraer enlaces generados por JavaScript.
- 📂 **Descarga y clasificación automática** de archivos encontrados (HTML, CSS, JS, imágenes, documentos, bases de datos, archivos comprimidos, configuraciones, etc.) en carpetas organizadas por tipo.
- 📜 **Lectura de `robots.txt` y `sitemap.xml`** del dominio.
- 🔍 **Enumeración de rutas comunes** (diccionario de directorios/archivos típicos) para identificar recursos expuestos.
- 💡 **Sugerencias de Google Dorks** orientadas a auditoría de exposición de información (archivos de configuración, backups, paneles de acceso, etc.).

## 🛠️ Tecnologías

| Categoría | Herramienta |
|---|---|
| Lenguaje | Python 3.9+ |
| HTTP / parsing | `requests`, `beautifulsoup4` |
| Renderizado dinámico | `playwright` (Chromium) |
| Información de red | `ipwhois` |
| Dominios | `tldextract` |
| Concurrencia | `concurrent.futures`, `threading` |
| Detección de tecnologías (opcional) | `whatweb` |

## 📋 Requisitos previos

- Python 3.9 o superior
- `pip`
- Sistema operativo Linux/macOS recomendado (Windows también funciona, con ajustes)
- Opcional: [`whatweb`](https://github.com/urbanadventurer/WhatWeb) instalado en el sistema para detección de tecnologías

## 🚀 Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/Aldair-Desarrollador-de-Software/Extraccion.git
cd Extraccion

# 2. (Opcional) crear un entorno virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependencias manualmente (el script también las instala solo)
pip install --break-system-packages requests beautifulsoup4 ipwhois tldextract playwright
playwright install chromium --with-deps

# 4. (Opcional, Linux/macOS) instalar WhatWeb para detección de tecnologías
sudo apt install whatweb -y
```

> El script incluye un **auto-instalador**: si ejecutas `aggressive_crawler.py` directamente, verificará e instalará las dependencias de Python y el navegador Chromium que falten.

## ▶️ Uso

```bash
python3 aggressive_crawler.py
```

Al ejecutarlo, se te pedirá la URL objetivo:

```text
URL objetivo (ej: https://ejemplo.com): https://tu-dominio-autorizado.com
```

El script entonces:

1. Crea una carpeta de salida con el nombre del dominio.
2. Ejecuta el reconocimiento (IP, WHOIS, tecnologías, subdominios, dorks sugeridos).
3. Descarga `robots.txt` y `sitemap.xml` si existen.
4. Enumera rutas comunes/sensibles del diccionario interno.
5. Realiza el crawling recursivo y descarga los recursos encontrados.
6. Analiza enlaces dinámicos (JavaScript) con Playwright.
7. Muestra un resumen final con el total de archivos descargados y páginas visitadas.

## ⚙️ Qué hace internamente

| Módulo / función | Propósito |
|---|---|
| `install_missing_packages()` | Verifica e instala automáticamente las dependencias de Python y Chromium |
| `advanced_recon()` | IP, WHOIS/RDAP, tecnologías (`whatweb`), subdominios (`crt.sh`), dorks sugeridos |
| `parse_robots_sitemap()` | Descarga `robots.txt` y `sitemap.xml` |
| `aggressive_dir_enum()` | Prueba rutas comunes (`DIRECTORY_DICTIONARY`) para detectar recursos accesibles |
| `crawl()` | Recorre recursivamente los enlaces del sitio (multihilo, con límite de profundidad) |
| `extract_links()` | Extrae enlaces de etiquetas HTML y referencias dentro de scripts |
| `download_file()` | Descarga y clasifica los archivos encontrados por tipo |

## 📂 Estructura de salida

Por cada dominio analizado se genera una carpeta con subdirectorios por tipo de recurso:

```text
<dominio>/
├── html/        # Páginas HTML, PHP, ASP, etc.
├── js/          # Scripts JavaScript
├── css/         # Hojas de estilo
├── images/      # Imágenes
├── docs/        # PDFs, Word, Excel, PowerPoint
├── archives/    # ZIP, RAR, 7z, TAR, GZ
├── configs/     # .env, .yml, .ini, .sql, etc.
└── other/       # Cualquier otro recurso descargado
```

## 🔧 Configuración / parámetros

Estos valores se definen directamente en el script y pueden ajustarse según el alcance autorizado de la auditoría:

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `MAX_DEPTH` | Profundidad máxima del crawling | `4` |
| `MAX_THREADS` | Hilos concurrentes para descargas/crawling | `20` |
| `TIMEOUT` | Tiempo máximo de espera por petición (segundos) | `15` |
| `DELAY` | Pausa entre peticiones para no saturar el servidor | `0.2` |
| `DIRECTORY_DICTIONARY` | Lista de rutas/archivos comunes a probar | ver `aggressive_crawler.py` |
| `VALID_EXTS` | Extensiones de archivo a descargar | ver `aggressive_crawler.py` |

## 🗺️ Roadmap

- [ ] Parámetros por línea de comandos (`argparse`) en lugar de `input()`
- [ ] Modo "pasivo" sin descarga de archivos, solo reporte
- [ ] Exportar resultados del reconocimiento a JSON/HTML
- [ ] Soporte de proxies / rotación de User-Agent
- [ ] Pruebas unitarias
- [ ] Dockerización

## 🤝 Contribuir

1. Haz un *fork* del proyecto
2. Crea una rama: `git checkout -b feature/nueva-funcionalidad`
3. Realiza tus cambios y *commit*: `git commit -m "feat: agrega nueva funcionalidad"`
4. Sube la rama: `git push origin feature/nueva-funcionalidad`
5. Abre un *Pull Request*

## 📄 Licencia

Distribuido bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más información.

## 👨‍💻 Autor

**Aldair** – Desarrollador de Software

- GitHub: [@Aldair-Desarrollador-de-Software](https://github.com/Aldair-Desarrollador-de-Software)

---

<div align="center">⚠️ Recuerda: usa esta herramienta de forma ética y solo con autorización explícita ⚠️</div>
