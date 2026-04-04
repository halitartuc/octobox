"""
PyOctobox - Virtual Host Manager
Automatically creates virtual hosts for projects in www/ directory.
"""
import os
import re

import sys
from octobox_paths import OCTOBOX_ROOT, BASE_DIR
WWW_DIR = os.path.join(OCTOBOX_ROOT, "www")
APACHE_SITES_DIR = os.path.join(OCTOBOX_ROOT, "etc", "apache2", "sites-enabled")
NGINX_SITES_DIR = os.path.join(OCTOBOX_ROOT, "etc", "nginx", "sites-enabled")
SSL_DIR = os.path.join(OCTOBOX_ROOT, "etc", "ssl")
HOSTS_FILE = r"C:\Windows\System32\drivers\etc\hosts"

APACHE_VHOST_TEMPLATE = '''define ROOT "{document_root}"
define SITE "{hostname}"

<VirtualHost *:80> 
    DocumentRoot "${{ROOT}}"
    ServerName ${{SITE}}
    ServerAlias *.${{SITE}}
    <Directory "${{ROOT}}">
        AllowOverride All
        Require all granted
    </Directory>
</VirtualHost>

<VirtualHost *:443>
    DocumentRoot "${{ROOT}}"
    ServerName ${{SITE}}
    ServerAlias *.${{SITE}}
    <Directory "${{ROOT}}">
        AllowOverride All
        Require all granted
    </Directory>

    SSLEngine on
    SSLCertificateFile      {ssl_cert}
    SSLCertificateKeyFile   {ssl_key}
 
</VirtualHost>
'''

NGINX_VHOST_TEMPLATE = '''server {{
    listen 80;
    server_name {hostname} *.{hostname};
    root "{document_root}";
    index index.html index.htm index.php;

    location / {{
        try_files $uri $uri/ /index.php$is_args$args;
    }}

    location ~ \\.php$ {{
        include fastcgi_params;
        fastcgi_pass php_upstream;
        fastcgi_index index.php;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
    }}
}}
'''


class VHostManager:
    """Manages virtual hosts for Apache and Nginx."""

    def __init__(self, tld=".test"):
        self.tld = tld
        self.www_dir = WWW_DIR

    def get_projects(self):
        """List all projects in www/ directory."""
        projects = []
        if os.path.isdir(self.www_dir):
            for entry in os.listdir(self.www_dir):
                full_path = os.path.join(self.www_dir, entry)
                if os.path.isdir(full_path):
                    hostname = entry + self.tld
                    has_vhost = self._has_apache_vhost(entry) or self._has_nginx_vhost(entry)
                    projects.append({
                        "name": entry,
                        "path": full_path.replace("\\", "/"),
                        "hostname": hostname,
                        "url": f"http://{hostname}",
                        "has_vhost": has_vhost,
                    })
        return projects

    def create_apache_vhost(self, project_name):
        """Create Apache virtual host for a project."""
        hostname = project_name + self.tld
        document_root = os.path.join(self.www_dir, project_name).replace("\\", "/")
        ssl_cert = os.path.join(SSL_DIR, "octobox.crt").replace("\\", "/")
        ssl_key = os.path.join(SSL_DIR, "octobox.key").replace("\\", "/")

        conf_content = APACHE_VHOST_TEMPLATE.format(
            document_root=document_root,
            hostname=hostname,
            ssl_cert=ssl_cert,
            ssl_key=ssl_key,
        )

        conf_path = os.path.join(APACHE_SITES_DIR, f"auto.{project_name}{self.tld}.conf")
        os.makedirs(APACHE_SITES_DIR, exist_ok=True)
        with open(conf_path, "w", encoding="utf-8") as f:
            f.write(conf_content)

        return conf_path

    def create_nginx_vhost(self, project_name):
        """Create Nginx virtual host for a project."""
        hostname = project_name + self.tld
        document_root = os.path.join(self.www_dir, project_name).replace("\\", "/")

        conf_content = NGINX_VHOST_TEMPLATE.format(
            document_root=document_root,
            hostname=hostname,
        )

        conf_path = os.path.join(NGINX_SITES_DIR, f"auto.{project_name}{self.tld}.conf")
        os.makedirs(NGINX_SITES_DIR, exist_ok=True)
        with open(conf_path, "w", encoding="utf-8") as f:
            f.write(conf_content)

        return conf_path

    def add_to_hosts(self, project_name):
        """Add hostname to Windows hosts file (IPv4 and IPv6)."""
        hostname = project_name + self.tld
        entry_v4 = f"127.0.0.1\t{hostname}"
        entry_v6 = f"::1\t{hostname}"

        try:
            with open(HOSTS_FILE, "r", encoding="utf-8") as f:
                content = f.read()

            if hostname in content:
                return {"status": "exists", "message": f"{hostname} zaten hosts dosyasında"}

            with open(HOSTS_FILE, "a", encoding="utf-8") as f:
                f.write(f"\n{entry_v4}\n{entry_v6}\n")

            return {"status": "added", "message": f"{hostname} hosts dosyasına eklendi"}
        except PermissionError:
            return {"status": "error", "message": "Hosts dosyasına yazma izni yok. Yönetici olarak çalıştırın."}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def remove_from_hosts(self, project_name):
        """Remove hostname from Windows hosts file."""
        hostname = project_name + self.tld

        try:
            with open(HOSTS_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()

            new_lines = [l for l in lines if hostname not in l]

            with open(HOSTS_FILE, "w", encoding="utf-8") as f:
                f.writelines(new_lines)

            return {"status": "removed", "message": f"{hostname} hosts dosyasından kaldırıldı"}
        except PermissionError:
            return {"status": "error", "message": "Hosts dosyasına yazma izni yok."}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def auto_create_vhosts(self):
        """Auto-create virtual hosts for all projects."""
        results = []
        for project in self.get_projects():
            if not project["has_vhost"]:
                apache_conf = self.create_apache_vhost(project["name"])
                self.add_to_hosts(project["name"])
                results.append({
                    "project": project["name"],
                    "hostname": project["hostname"],
                    "conf": apache_conf,
                })
        return results

    def delete_vhost(self, project_name):
        """Delete virtual host config files."""
        deleted = []
        for sites_dir in [APACHE_SITES_DIR, NGINX_SITES_DIR]:
            conf_path = os.path.join(sites_dir, f"auto.{project_name}{self.tld}.conf")
            if os.path.exists(conf_path):
                os.remove(conf_path)
                deleted.append(conf_path)
        self.remove_from_hosts(project_name)
        return deleted

    def _has_apache_vhost(self, project_name):
        conf = os.path.join(APACHE_SITES_DIR, f"auto.{project_name}{self.tld}.conf")
        return os.path.exists(conf)

    def _has_nginx_vhost(self, project_name):
        conf = os.path.join(NGINX_SITES_DIR, f"auto.{project_name}{self.tld}.conf")
        return os.path.exists(conf)
