"""
PyOctobox Pro - Main Application
Flask web server + System Tray integration + Extended APIs.
"""
import os
import sys
import io
import platform
import shutil
import socket
import subprocess
import time
import winreg

# Fix Windows console encoding for Turkish characters
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

import json
import threading
import webbrowser
import psutil
import ctypes
from flask import Flask, render_template, jsonify, request
from PIL import Image, ImageTk

# Add pyoctobox directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from service_manager import ServiceManager
from config_manager import ConfigManager
from vhost_manager import VHostManager
from log_manager import LogManager
from ddns_manager import DDNSManager

import sys
import os
from octobox_paths import OCTOBOX_ROOT, BASE_DIR

APP_PORT = 8080

app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, "templates"),
            static_folder=os.path.join(BASE_DIR, "static"))

config_mgr = ConfigManager()
service_mgr = ServiceManager(config_mgr=config_mgr)
vhost_mgr = VHostManager()
log_mgr = LogManager()
ddns_mgr = DDNSManager(config_mgr=config_mgr)

# DDNS Background Worker
def ddns_worker():
    while True:
        try:
            if config_mgr.get_preference("DDNS_Enabled", fallback="0") == "1":
                ddns_mgr.update_ddns()
        except:
            pass
        time.sleep(300) # 5 mins

threading.Thread(target=ddns_worker, daemon=True).start()

# Track app start time
APP_START_TIME = time.time()


# ─── Web Routes ───────────────────────────────────────────────

def get_translations():
    lang = config_mgr.get_language().lower()
    # Normalize language code
    if "turkish" in lang or lang == "tr":
        lang_file = os.path.join(BASE_DIR, "lang", "tr.json")
    else:
        lang_file = os.path.join(BASE_DIR, "lang", "en.json")
    
    try:
        with open(lang_file, "r", encoding="utf-8") as f:
            translations = json.load(f)
    except Exception:
        # Fallback to English if file missing
        en_file = os.path.join(BASE_DIR, "lang", "en.json")
        try:
            with open(en_file, "r", encoding="utf-8") as f:
                translations = json.load(f)
        except Exception:
            translations = {}
    return translations

def update_startup_registry(enabled):
    """Add or remove PyOctobox from Windows Startup registry."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "PyOctoboxPro"
    # Get absolute path to the current executable
    if getattr(sys, 'frozen', False):
        exe_path = f'"{sys.executable}"'
    else:
        # For development, we don't usually add it to startup
        return

    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        if enabled:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, exe_path)
        else:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception as e:
        print(f"[PyOctobox] Startup registry error: {e}")
        lang_code = "tr"
    else:
        lang_code = "en"
        
    path = os.path.join(BASE_DIR, "lang", f"{lang_code}.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    
    # Fallback to English if file missing or corrupt
    en_path = os.path.join(BASE_DIR, "lang", "en.json")
    if os.path.exists(en_path):
        with open(en_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

@app.route("/")
def index():
    t = get_translations()
    return render_template("index.html", t=t)


# ─── API: Services ───────────────────────────────────────────

@app.route("/api/services")
def api_services():
    return jsonify(service_mgr.get_all_status())

@app.route("/api/services/<name>/start", methods=["POST"])
def api_start_service(name):
    return jsonify(service_mgr.start(name))

@app.route("/api/services/<name>/stop", methods=["POST"])
def api_stop_service(name):
    return jsonify(service_mgr.stop(name))

@app.route("/api/services/<name>/restart", methods=["POST"])
def api_restart_service(name):
    return jsonify(service_mgr.restart(name))

@app.route("/api/services/start-all", methods=["POST"])
def api_start_all():
    return jsonify(service_mgr.start_all())

@app.route("/api/services/stop-all", methods=["POST"])
def api_stop_all():
    return jsonify(service_mgr.stop_all())


# ─── API: Tor Hidden Service ───────────────────────────────

@app.route("/api/tor/status")
def api_tor_status():
    from tor_manager import TorManager
    tm = TorManager(config_mgr)
    return jsonify(tm.get_status())

@app.route("/api/tor/project", methods=["POST"])
def api_tor_set_project():
    data = request.json
    project = data.get("project", "")
    config_mgr.set_tor_project(project)
    
    # If Tor is running, try to update alias immediately
    from tor_manager import TorManager
    tm = TorManager(config_mgr)
    tm.update_vhost_alias(service_mgr)
    
    return jsonify({"status": "ok"})

@app.route("/api/tor/reset", methods=["POST"])
def api_tor_reset():
    from tor_manager import TorManager
    tm = TorManager(config_mgr)
    tm.reset_onion(service_mgr)
    return jsonify({"status": "ok"})


# ─── API: Public Domain (Cloudflare / Ngrok) ───────────────

@app.route("/api/pubdomain/status")
def api_pubdomain_status():
    from pub_domain_manager import PubDomainManager
    pdm = PubDomainManager(config_mgr)
    return jsonify(pdm.get_status())

@app.route("/api/pubdomain/config", methods=["POST"])
def api_pubdomain_config():
    data = request.json
    provider = data.get("provider", "cloudflare")
    token = data.get("token", "")
    project = data.get("project", "")
    
    from pub_domain_manager import PubDomainManager
    pdm = PubDomainManager(config_mgr)
    pdm.set_config(provider, token, project)
    
    return jsonify({"status": "ok"})


# ─── API: Dynamic DNS (DuckDNS / No-IP / etc) ─────────────

@app.route("/api/ddns/status")
def api_ddns_status():
    return jsonify(ddns_mgr.get_status())

@app.route("/api/ddns/config", methods=["POST"])
def api_ddns_config():
    data = request.json
    provider = data.get("provider", "")
    config_mgr.set_preference("DDNS_Provider", provider)
    
    if provider == "duckdns":
        config_mgr.set_preference("DDNS_Token", data.get("token", ""))
        config_mgr.set_preference("DDNS_Domain", data.get("domain", ""))
    elif provider == "noip":
        config_mgr.set_preference("DDNS_User", data.get("user", ""))
        config_mgr.set_preference("DDNS_Pass", data.get("pass", ""))
        config_mgr.set_preference("DDNS_Host", data.get("host", ""))
    elif provider == "freedns":
        config_mgr.set_preference("DDNS_Token", data.get("token", ""))

    threading.Thread(target=ddns_mgr.update_ddns).start()
    return jsonify({"status": "ok"})

@app.route("/api/ddns/update-now", methods=["POST"])
def api_ddns_update_now():
    success = ddns_mgr.update_ddns()
    return jsonify({"status": "ok" if success else "error", "message": ddns_mgr.last_status})

@app.route("/api/ddns/start", methods=["POST"])
def api_ddns_start():
    config_mgr.set_preference("DDNS_Enabled", "1")
    threading.Thread(target=ddns_mgr.update_ddns).start()
    return jsonify({"status": "ok"})

@app.route("/api/ddns/stop", methods=["POST"])
def api_ddns_stop():
    config_mgr.set_preference("DDNS_Enabled", "0")
    ddns_mgr.last_status = "Stopped"
    return jsonify({"status": "ok"})


# ─── API: Projects / Virtual Hosts ───────────────────────────

@app.route("/api/projects")
def api_projects():
    return jsonify(vhost_mgr.get_projects())

@app.route("/api/projects/<name>/vhost", methods=["POST"])
def api_create_vhost(name):
    apache_conf = vhost_mgr.create_apache_vhost(name)
    hosts_result = vhost_mgr.add_to_hosts(name)
    return jsonify({"apache_conf": apache_conf, "hosts": hosts_result})

@app.route("/api/projects/<name>/vhost", methods=["DELETE"])
def api_delete_vhost(name):
    return jsonify({"deleted": vhost_mgr.delete_vhost(name)})

@app.route("/api/projects/auto-vhosts", methods=["POST"])
def api_auto_vhosts():
    return jsonify(vhost_mgr.auto_create_vhosts())


# ─── API: Logs ───────────────────────────────────────────────

@app.route("/api/logs")
def api_logs():
    return jsonify({
        "available": log_mgr.get_available_logs(),
        "sizes": log_mgr.get_log_sizes(),
    })

@app.route("/api/logs/<name>")
def api_read_log(name):
    lines = request.args.get("lines", 100, type=int)
    return jsonify(log_mgr.read_log(name, lines))

@app.route("/api/logs/<name>/clear", methods=["POST"])
def api_clear_log(name):
    return jsonify(log_mgr.clear_log(name))


# ─── API: Configuration ─────────────────────────────────────

@app.route("/api/config")
def api_config():
    return jsonify(config_mgr.to_dict())

@app.route("/api/config/services")
def api_config_services():
    config = config_mgr.get_all_services_config()
    # Add running status for UI logic (e.g. disable port change if running)
    for svc_name in config:
        config[svc_name]["running"] = service_mgr.status(svc_name)["running"]
    return jsonify(config)

@app.route("/api/config/service/<name>", methods=["POST"])
def api_config_service(name):
    data = request.json
    enabled = data.get("enabled")
    if enabled is not None:
        config_mgr.set_service_enabled(name, enabled)
    return jsonify({"status": "ok"})

@app.route("/api/config/service/<name>/hide", methods=["POST"])
def api_config_service_hide(name):
    data = request.json
    hidden = data.get("hidden", False)
    config_mgr.set_service_hidden(name, hidden)
    return jsonify({"status": "ok"})

@app.route("/api/config/quicklinks", methods=["POST"])
def api_config_quicklinks_save():
    data = request.json
    links = data.get("links", [])
    config_mgr.set_custom_quicklinks(links)
    return jsonify({"status": "ok"})

@app.route("/api/config/service/<name>/port", methods=["POST"])
def api_config_service_port(name):
    data = request.json
    port = data.get("port")
    if port:
        config_mgr.set_service_port(name, port)
    return jsonify({"status": "ok"})

@app.route("/api/config/preference", methods=["POST"])
def api_config_preference():
    data = request.json
    key = data.get("key")
    value = data.get("value")
    if key and value is not None:
        config_mgr.set_preference(key, value)
        
        # Side effects for specific preferences
        if key == "RunAtStartup":
            enabled = str(value) in ("-1", "1", "true", "True")
            update_startup_registry(enabled)
            
        return jsonify({"status": "ok"})
    return jsonify({"status": "error", "message": "key and value required"}), 400


# ─── API: System Info & Monitoring ───────────────────────────

@app.route("/api/info")
def api_info():
    return jsonify({
        "octobox_root": OCTOBOX_ROOT,
        "www_dir": os.path.join(OCTOBOX_ROOT, "www"),
        "document_root": config_mgr.get_document_root(),
        "auto_vhosts": config_mgr.get_auto_virtual_hosts(),
        "language": config_mgr.get_language(),
        "run_at_startup": config_mgr.get_run_at_startup(),
        "start_minimized": config_mgr.get_minimize_when_run(),
        "auto_start_services": config_mgr.get_auto_start_services(),
        "vhost_tld": config_mgr.get_tld(),
        "available_services": service_mgr.get_available_services(),
        "pyoctobox_port": APP_PORT,
        "python_version": platform.python_version(),
        "os_info": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "hostname": socket.gethostname(),
    })

@app.route("/api/system/stats")
def api_system_stats():
    """Real-time system resource monitoring."""
    cpu_percent = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(OCTOBOX_ROOT)
    
    # Per-service resource usage
    service_resources = {}
    process_names = {
        "apache": "httpd.exe",
        "mysql": "mysqld.exe",
        "nginx": "nginx.exe",
        "php": "php-cgi.exe",
        "redis": "redis-server.exe",
        "memcached": "memcached.exe",
    }
    
    for svc_name, proc_name in process_names.items():
        total_cpu = 0
        total_mem = 0
        pid_list = []
        for proc in psutil.process_iter(["name", "pid", "cpu_percent", "memory_info"]):
            try:
                if proc.info["name"] and proc.info["name"].lower() == proc_name.lower():
                    total_cpu += proc.info.get("cpu_percent", 0) or 0
                    mem_info = proc.info.get("memory_info")
                    if mem_info:
                        total_mem += mem_info.rss
                    pid_list.append(proc.info["pid"])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        if pid_list:
            service_resources[svc_name] = {
                "cpu": round(total_cpu, 1),
                "memory_mb": round(total_mem / (1024 * 1024), 1),
                "pids": pid_list,
            }
    
    # App uptime
    uptime_seconds = int(time.time() - APP_START_TIME)
    
    # Tor Info
    from tor_manager import TorManager
    tm = TorManager(config_mgr)
    tor_status = tm.get_status()
    
    hours = uptime_seconds // 3600
    minutes = (uptime_seconds % 3600) // 60
    secs = uptime_seconds % 60
    uptime_str = f"{hours}s {minutes}dk {secs}sn"
    
    return jsonify({
        "cpu_percent": cpu_percent,
        "cpu_count": psutil.cpu_count(),
        "memory": {
            "total_gb": round(memory.total / (1024**3), 1),
            "used_gb": round(memory.used / (1024**3), 1),
            "percent": memory.percent,
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 1),
            "used_gb": round(disk.used / (1024**3), 1),
            "free_gb": round(disk.free / (1024**3), 1),
            "percent": round(disk.percent, 1),
        },
        "service_resources": service_resources,
        "uptime": uptime_str,
        "tor": tor_status,
    })

@app.route("/api/www")
def api_www():
    """List www directory contents."""
    www = os.path.join(OCTOBOX_ROOT, "www")
    items = []
    if os.path.isdir(www):
        for entry in sorted(os.listdir(www)):
            full = os.path.join(www, entry)
            items.append({
                "name": entry,
                "is_dir": os.path.isdir(full),
                "path": full.replace("\\", "/"),
            })
    return jsonify(items)


# ─── API: PHP Versions ──────────────────────────────────────

@app.route("/api/php/versions")
def api_php_versions():
    """List available PHP versions."""
    php_dir = os.path.join(OCTOBOX_ROOT, "bin", "php")
    versions = []
    current = ""
    if os.path.isdir(php_dir):
        for entry in sorted(os.listdir(php_dir)):
            full = os.path.join(php_dir, entry)
            if os.path.isdir(full):
                # Extract version
                parts = entry.split("-")
                ver = ""
                for p in parts:
                    if p and p[0].isdigit() and "." in p:
                        ver = p
                        break
                has_cgi = os.path.exists(os.path.join(full, "php-cgi.exe"))
                versions.append({
                    "name": entry,
                    "version": ver,
                    "path": full,
                    "has_cgi": has_cgi,
                })
    # Determine current
    if service_mgr.paths.get("php"):
        current = os.path.basename(service_mgr.paths["php"]["dir"])
    return jsonify({"versions": versions, "current": current})


# ─── API: Database Management ────────────────────────────────

@app.route("/api/databases")
def api_databases():
    """List MySQL databases."""
    mysql_path = service_mgr.paths.get("mysql")
    if not mysql_path:
        return jsonify({"error": "MySQL not installed"}), 404
    
    mysql_bin = os.path.join(mysql_path["dir"], "bin", "mysql.exe")
    if not os.path.exists(mysql_bin):
        return jsonify({"error": "mysql.exe not found"}), 404
    
    try:
        result = subprocess.run(
            [mysql_bin, "-u", "root", "-e", "SHOW DATABASES;"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode != 0:
            return jsonify({"databases": [], "error": result.stderr or "MySQL baglantı hatası"}), 200
        
        databases = []
        for line in result.stdout.strip().split("\n")[1:]:
            db_name = line.strip()
            if db_name:
                databases.append({"name": db_name})
        return jsonify({"databases": databases})
    except subprocess.TimeoutExpired:
        return jsonify({"error": "MySQL connection timeout"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/databases", methods=["POST"])
def api_create_database():
    """Create a new MySQL database."""
    data = request.json
    db_name = data.get("name", "").strip()
    if not db_name or not db_name.isidentifier():
        return jsonify({"error": "Invalid database name"}), 400
    
    mysql_path = service_mgr.paths.get("mysql")
    if not mysql_path:
        return jsonify({"error": "MySQL not installed"}), 404
    
    mysql_bin = os.path.join(mysql_path["dir"], "bin", "mysql.exe")
    try:
        result = subprocess.run(
            [mysql_bin, "-u", "root", "-e", f"CREATE DATABASE `{db_name}`;"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode != 0:
            return jsonify({"error": result.stderr}), 500
        return jsonify({"status": "created", "name": db_name})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/databases/<name>", methods=["DELETE"])
def api_drop_database(name):
    """Drop a MySQL database."""
    mysql_path = service_mgr.paths.get("mysql")
    if not mysql_path:
        return jsonify({"error": "MySQL not installed"}), 404
    
    mysql_bin = os.path.join(mysql_path["dir"], "bin", "mysql.exe")
    try:
        result = subprocess.run(
            [mysql_bin, "-u", "root", "-e", f"DROP DATABASE `{name}`;"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode != 0:
            return jsonify({"error": result.stderr}), 500
        return jsonify({"status": "dropped", "name": name})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── API: Ports ──────────────────────────────────────────────

@app.route("/api/ports")
def api_ports():
    """Check common port status."""
    ports_to_check = {
        "HTTP": 80,
        "HTTPS": 443,
        "MySQL": 3306,
        "PostgreSQL": 5432,
        "Redis": 6379,
        "Memcached": 11211,
        "Nginx": 80,
        "Mailpit SMTP": 1025,
        "Mailpit Web": 8025,
        "PHP-CGI": 10987,
        "PyOctobox": APP_PORT,
    }
    results = {}
    for name, port in ports_to_check.items():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.3)
                result = s.connect_ex(("127.0.0.1", port))
                results[name] = {
                    "port": port,
                    "open": result == 0,
                }
        except Exception:
            results[name] = {"port": port, "open": False}
    return jsonify(results)


# ─── API: Hosts File ────────────────────────────────────────

HOSTS_FILE = r"C:\Windows\System32\drivers\etc\hosts"

@app.route("/api/hosts")
def api_hosts():
    """Read hosts file."""
    try:
        with open(HOSTS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        return jsonify({"content": content})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/hosts", methods=["POST"])
def api_hosts_save():
    """Save hosts file."""
    data = request.json
    content = data.get("content", "")
    try:
        with open(HOSTS_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        return jsonify({"status": "saved"})
    except PermissionError:
        return jsonify({"error": "Permission denied. Run as administrator."}), 403
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── API: Quick Links ───────────────────────────────────────

@app.route("/api/quicklinks")
def api_quicklinks():
    """Generate quick access links (system + custom)."""
    # System default links
    links = [
        {"name": "localhost", "url": "http://localhost", "icon": "globe", "desc": "Web root"},
        {"name": "phpMyAdmin", "url": "http://localhost/phpmyadmin", "icon": "database", "desc": "Database manager"},
        {"name": "Mailpit", "url": "http://localhost:8025", "icon": "mail", "desc": "Mail catcher"},
    ]
    # Add custom user links
    custom_links = config_mgr.get_custom_quicklinks()
    links.extend(custom_links)

    # Add project links
    for proj in vhost_mgr.get_projects():
        links.append({
            "name": proj["name"],
            "url": proj["url"],
            "icon": "folder",
            "desc": f"Project: {proj['name']}",
        })
    return jsonify(links)


# ─── API: Command Runner ────────────────────────────────────

@app.route("/api/run", methods=["POST"])
def api_run_command():
    """Run a shell command and return output."""
    data = request.json
    cmd = data.get("command", "")
    cwd = data.get("cwd", os.path.join(OCTOBOX_ROOT, "www"))
    
    if not cmd:
        return jsonify({"error": "No command specified"}), 400
    
    # Build environment with Octobox binaries in PATH
    env = os.environ.copy()
    bin_paths = []
    for svc_name, info in service_mgr.paths.items():
        svc_dir = info.get("dir", "")
        bin_dir = os.path.join(svc_dir, "bin") if os.path.isdir(os.path.join(svc_dir, "bin")) else svc_dir
        if os.path.isdir(bin_dir):
            bin_paths.append(bin_dir)
    
    # Add common tools
    for tool in ["git", "nodejs", "composer", "python"]:
        tool_dir = os.path.join(OCTOBOX_ROOT, "bin", tool)
        if os.path.isdir(tool_dir):
            versioned = None
            if tool == "nodejs":
                # Use selected version if available
                node_info = service_mgr.get_nodejs_info()
                selected_id = node_info.get("current")
                if selected_id:
                    versioned = os.path.join(tool_dir, selected_id)
            
            if not versioned:
                # Fallback to first available versioned directory
                for entry in os.listdir(tool_dir):
                    full = os.path.join(tool_dir, entry)
                    if os.path.isdir(full):
                        versioned = full
                        break
            
            if versioned:
                bin_paths.append(versioned)
                bin_sub = os.path.join(versioned, "bin")
                if os.path.isdir(bin_sub):
                    bin_paths.append(bin_sub)
    
    env["PATH"] = ";".join(bin_paths) + ";" + env.get("PATH", "")
    
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True,
            timeout=30, cwd=cwd, env=env,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return jsonify({
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
        })
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Command timeout (30s)"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── API: Node.js Management ────────────────────────────────

@app.route("/api/nodejs/info")
def api_nodejs_info():
    """Get Node.js versions and selection."""
    return jsonify(service_mgr.get_nodejs_info())

@app.route("/api/nodejs/select", methods=["POST"])
def api_nodejs_select():
    """Switch high-level Node.js version."""
    data = request.json
    version_id = data.get("version")
    if not version_id:
        return jsonify({"error": "No version specified"}), 400
    
    config_mgr.set_nodejs_version(version_id)
    return jsonify({"status": "success", "message": f"Node.js version switched to {version_id}"})

@app.route("/api/nodejs/packages")
def api_nodejs_packages():
    """List global npm packages for current Node.js."""
    info = service_mgr.get_nodejs_info()
    current_id = info.get("current")
    if not current_id:
        return jsonify({"packages": []})
        
    current_path = os.path.join(OCTOBOX_ROOT, "bin", "nodejs", current_id)
    packages = service_mgr.get_npm_packages(current_path)
    return jsonify({"packages": packages})


# ─── API: Installed Tools ───────────────────────────────────

@app.route("/api/tools")
def api_tools():
    """List installed tools/binaries."""
    tools = []
    bin_dir = os.path.join(OCTOBOX_ROOT, "bin")
    
    tool_list = {
        "git": {"icon": "git-branch", "label": "Git"},
        "nodejs": {"icon": "hexagon", "label": "Node.js"},
        "composer": {"icon": "package", "label": "Composer"},
        "python": {"icon": "code", "label": "Python"},
        "ngrok": {"icon": "globe", "label": "Ngrok"},
        "heidisql": {"icon": "database", "label": "HeidiSQL"},
        "notepad++": {"icon": "edit", "label": "Notepad++"},
        "cmder": {"icon": "terminal", "label": "Cmder"},
    }
    
    for name, meta in tool_list.items():
        tool_dir = os.path.join(bin_dir, name)
        if os.path.isdir(tool_dir):
            # Find version
            version = ""
            for entry in os.listdir(tool_dir):
                if os.path.isdir(os.path.join(tool_dir, entry)):
                    parts = entry.split("-")
                    for p in parts:
                        if p and p[0].isdigit() and "." in p:
                            version = p
                            break
                    break
            tools.append({
                "name": name,
                "label": meta["label"],
                "icon": meta["icon"],
                "version": version,
                "path": tool_dir,
                "installed": True,
            })
    
    return jsonify(tools)


# ─── System Tray ─────────────────────────────────────────────

def create_tray_icon():
    try:
        import pystray
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("[PyOctobox] pystray or Pillow not installed. System tray disabled.")
        return

    def create_icon_image():
        logo_path = os.path.join(BASE_DIR, "logo.png")
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                # Resize specifically for system tray to avoid display glitches
                img = img.resize((64, 64), Image.Resampling.LANCZOS)
                return img
            except Exception:
                pass

        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        for i in range(32, 0, -1):
            r = int(100 + (155 * (32 - i) / 32))
            g = int(50 + (100 * (32 - i) / 32))
            b = int(200 + (55 * (32 - i) / 32))
            draw.ellipse([32 - i, 32 - i, 32 + i, 32 + i], fill=(r, g, b, 255))
        try:
            font = ImageFont.truetype("arial.ttf", 22)
        except Exception:
            font = ImageFont.load_default()
        draw.text((14, 18), "PL", fill=(255, 255, 255, 255), font=font)
        return img

    def on_open(icon, item):
        webbrowser.open(f"http://localhost:{APP_PORT}")

    def on_start_all(icon, item):
        service_mgr.start_all()

    def on_stop_all(icon, item):
        service_mgr.stop_all()

    def on_settings(icon, item):
        import tkinter as tk
        from tkinter import messagebox
        from octobox_paths import prompt_user_for_root
        
        # Must run in separated thread to avoid blocking icon event loop
        def run_prompt():
            t = get_translations()
            res = prompt_user_for_root()
            if res:
                title = "Yeniden Başlatılıyor" if t.get("LANG_ENGLISH") != "English" else "Restarting"
                msg = "Yeni kök dizin kaydedildi. Değişikliklerin etkili olması için PyOctobox kapatılacak. Lütfen kendiniz tekrar başlatın." if t.get("LANG_ENGLISH") != "English" else "New root directory saved. PyOctobox will close to apply changes. Please restart it manually."
                messagebox.showinfo(title, msg)
                try:
                    service_mgr.stop_all()
                except: pass
                icon.stop()
                os._exit(0)
                
        threading.Thread(target=run_prompt, daemon=True).start()

    def on_exit(icon, item):
        try:
            service_mgr.stop_all()
        except:
            pass
        icon.stop()
        os._exit(0)

    def on_phpmyadmin(icon, item):
        webbrowser.open("http://localhost/phpmyadmin/")

    try:
        icon_img = create_icon_image()
        translations = get_translations()
        icon = pystray.Icon(
            "PyOctoboxPro",
            icon_img,
            "PyOctobox Pro",
            menu=pystray.Menu(
                pystray.MenuItem(translations.get("TRAY_OPEN", "Dashboard"), on_open, default=True),
                pystray.MenuItem("phpMyAdmin", on_phpmyadmin),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(translations.get("TRAY_START_ALL", "Start All"), on_start_all),
                pystray.MenuItem(translations.get("TRAY_STOP_ALL", "Stop All"), on_stop_all),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(translations.get("TRAY_SETTINGS", "Settings"), on_settings),
                pystray.MenuItem(translations.get("TRAY_EXIT", "Exit"), on_exit),
            )
        )
        icon.run()
    except Exception as e:
        print(f"[PyOctobox] Tray error: {e}")


def show_splash():
    """Show a splash screen with the logo for a short duration."""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.overrideredirect(True) # Remove title bar and borders
        
        # Site deep background color
        root.configure(bg="#060a13")
        
        # Center splash
        width, height = 400, 300
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw // 2) - (width // 2)
        y = (sh // 2) - (height // 2)
        root.geometry(f"{width}x{height}+{x}+{y}")
        
        # Show Logo
        logo_path = os.path.join(BASE_DIR, "static", "logo.png")
        if os.path.exists(logo_path):
            img = Image.open(logo_path)
            # Resize logo to fit nicely
            img = img.resize((180, 180), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            label = tk.Label(root, image=photo, bg="#060a13")
            label.image = photo # Keep reference
            label.pack(expand=True)
            
            # Add some text
            text_label = tk.Label(root, text="PYOCTOBOX PRO", 
                                 fg="#fe4500", bg="#060a13",
                                 font=("Inter", 14, "bold"))
            text_label.pack(pady=(0, 20))
        
        # Close after 2.5 seconds
        root.after(2500, root.destroy)
        root.mainloop()
    except Exception as e:
        print(f"[PyOctobox] Splash error: {e}")


# ─── Main Entry Point ───────────────────────────────────────

def main():
    # Enforce single instance on Windows
    if platform.system() == "Windows":
        mutex_name = "Global\\PyOctoboxPro_SingleInstance_Mutex"
        kernel32 = ctypes.windll.kernel32
        # Keep handle alive by assigning to a variable that persists in main()
        process_mutex = kernel32.CreateMutexW(None, False, mutex_name)
        if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            try:
                import tkinter as tk
                from tkinter import messagebox
                root = tk.Tk()
                root.withdraw()  # Hide main window
                t = get_translations()
                messagebox.showwarning(
                    t.get("MSG_ALREADY_RUNNING_TITLE", "Application Already Running"),
                    t.get("MSG_ALREADY_RUNNING_BODY", "PyOctobox is already running in the background. Please check the system tray icon.")
                )
                root.destroy()
            except Exception:
                print("[PyOctobox] Error: Application is already running.")
            sys.exit(0)

    print("""
    +-------------------------------------------+
    |         PyOctobox Pro v2.0                |
    |         github.com/halitartuc             |
    |   Python Web Development Environment      |
    |                                           |
    |   Dashboard: http://localhost:{port}        |
    +-------------------------------------------+
    """.format(port=APP_PORT))

    print(f"[PyOctobox] Root: {OCTOBOX_ROOT}")
    print(f"[PyOctobox] Services: {', '.join(service_mgr.get_available_services())}")

    # Show splash screen (interactive, blocks until closed or timeout)
    show_splash()

    tray_thread = threading.Thread(target=create_tray_icon, daemon=True)
    tray_thread.start()

    # Browser will not open automatically so the app starts minimized to tray
    t = get_translations()
    msg = "[PyOctobox] Uygulama basariyla baslatildi ve sistem tepsisine kucultuldu." if t.get("LANG_ENGLISH") != "English" else "[PyOctobox] Application started successfully and minimized to system tray."
    print(msg)

    # Auto-start services if enabled
    if config_mgr.get_auto_start_services():
        print("[PyOctobox] Otomatik servis baslatma aktif...")
        service_mgr.start_all()

    # Open dashboard on launch only if not minimized
    if not config_mgr.get_minimize_when_run():
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{APP_PORT}")).start()

    app.run(host="127.0.0.1", port=APP_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
