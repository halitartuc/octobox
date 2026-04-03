"""
PyOctobox - Tor Manager
Handles Tor service configuration and Hidden Service management.
"""
import os
import time
import subprocess
from stem.control import Controller
from octobox_paths import OCTOBOX_ROOT, BASE_DIR

TOR_BIN_DIR = os.path.join(OCTOBOX_ROOT, "bin", "tor")
TOR_DATA_DIR = os.path.join(OCTOBOX_ROOT, "usr", "tor")
TOR_SERVICE_DIR = os.path.join(TOR_DATA_DIR, "service")
TOR_RC_PATH = os.path.join(TOR_DATA_DIR, "torrc")

APACHE_SITE_ALIAS_REGEX = r'ServerAlias (.*)'
NGINX_SITE_ALIAS_REGEX = r'server_name (.*);'

class TorManager:
    def __init__(self, config_mgr=None):
        self.config_mgr = config_mgr
        self.onion_address = None
        self._ensure_dirs()

    def _ensure_dirs(self):
        """Ensure Tor data directories exist."""
        os.makedirs(TOR_DATA_DIR, exist_ok=True)
        os.makedirs(TOR_SERVICE_DIR, exist_ok=True)

    def generate_torrc(self, web_port=80):
        """Generate a basic torrc file for hidden service."""
        # Normalize paths for Tor (Tor likes forward slashes even on Windows)
        data_dir = TOR_DATA_DIR.replace("\\", "/")
        service_dir = TOR_SERVICE_DIR.replace("\\", "/")
        
        content = [
            f"DataDirectory {data_dir}",
            f"HiddenServiceDir {service_dir}",
            f"HiddenServicePort 80 127.0.0.1:{web_port}",
            "SocksPort 9050",
            "ControlPort 9051",
            "CookieAuthentication 1"
        ]
        
        with open(TOR_RC_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(content))
        return TOR_RC_PATH

    def get_onion_address(self):
        """Read the generated onion address from the hostname file."""
        hostname_file = os.path.join(TOR_SERVICE_DIR, "hostname")
        if os.path.exists(hostname_file):
            try:
                with open(hostname_file, "r") as f:
                    return f.read().strip()
            except Exception:
                pass
        return None

    def get_status(self):
        """Get Tor status and onion address."""
        address = self.get_onion_address()
        return {
            "address": address,
            "has_binary": os.path.exists(os.path.join(TOR_BIN_DIR, "tor.exe")),
            "project": self.config_mgr.get_tor_project() if self.config_mgr else ""
        }

    def update_vhost_alias(self, service_mgr):
        """Update the selected project's vhost to include the onion address."""
        if not self.config_mgr: return
        
        project = self.config_mgr.get_tor_project()
        onion = self.get_onion_address()
        if not project or not onion: return

        # Update Apache
        from vhost_manager import APACHE_SITES_DIR, NGINX_SITES_DIR
        tld = self.config_mgr.get_tld()
        
        apache_conf = os.path.join(APACHE_SITES_DIR, f"auto.{project}{tld}.conf")
        if os.path.exists(apache_conf):
            self._apply_alias(apache_conf, onion, "apache")

        # Update Nginx
        nginx_conf = os.path.join(NGINX_SITES_DIR, f"auto.{project}{tld}.conf")
        if os.path.exists(nginx_conf):
            self._apply_alias(nginx_conf, onion, "nginx")

        # Reload web servers
        if service_mgr.status("apache")["running"]: service_mgr.restart("apache")
        if service_mgr.status("nginx")["running"]: service_mgr.restart("nginx")

    def _apply_alias(self, conf_path, onion, svc_type):
        with open(conf_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        new_lines = []
        modified = False
        alias_exists = False
        
        for line in lines:
            if (svc_type == "apache" and "ServerAlias" in line) or \
               (svc_type == "nginx" and "server_name" in line):
                alias_exists = True
                if onion not in line:
                    if svc_type == "apache":
                        line = line.rstrip() + f" {onion}\n"
                    else:
                        line = line.replace(";", "").rstrip() + f" {onion};\n"
                    modified = True
            new_lines.append(line)
        
        # If no alias/name line found, try to insert it after ServerName
        if not alias_exists:
            temp_lines = []
            for line in new_lines:
                temp_lines.append(line)
                if (svc_type == "apache" and "ServerName" in line) or \
                   (svc_type == "nginx" and "listen 80" in line):
                    if svc_type == "apache":
                        temp_lines.append(f"    ServerAlias {onion}\n")
                    else:
                        # For nginx, we might need to find server_name. If missing, add it.
                        temp_lines.append(f"    server_name {onion};\n")
                    modified = True
            new_lines = temp_lines

        if modified:
            with open(conf_path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)

    def reset_onion(self, service_mgr):
        """Reset Tor hidden service (deletes keys to generate a new address)."""
        import shutil
        if os.path.exists(TOR_SERVICE_DIR):
            service_mgr.stop("tor")
            time.sleep(1)
            shutil.rmtree(TOR_SERVICE_DIR)
            os.makedirs(TOR_SERVICE_DIR, exist_ok=True)
            return True
        return False
