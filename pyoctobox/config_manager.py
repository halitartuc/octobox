"""
PyOctobox - Configuration Manager
Reads and writes the octobox.ini configuration file.
"""
import configparser
import os

import sys
from octobox_paths import OCTOBOX_ROOT, BASE_DIR
INI_PATH = os.path.join(OCTOBOX_ROOT, "usr", "octobox.ini")


class ConfigManager:
    """Manages reading/writing of octobox.ini configuration."""

    def __init__(self, ini_path=None):
        self.ini_path = ini_path or INI_PATH
        self.config = configparser.ConfigParser()
        self.config.optionxform = str  # Preserve case
        self.load()

    def load(self):
        """Load configuration from octobox.ini."""
        if os.path.exists(self.ini_path):
            self.config.read(self.ini_path, encoding="utf-8")

    def save(self):
        """Save configuration back to octobox.ini."""
        with open(self.ini_path, "w", encoding="utf-8") as f:
            self.config.write(f)

    def get_preferences(self):
        """Get all preferences."""
        prefs = {}
        if self.config.has_section("preferences"):
            for key, value in self.config.items("preferences"):
                prefs[key] = value
        return prefs

    def get_document_root(self):
        """Get the document root path."""
        return self.config.get("preferences", "DocumentRootList",
                               fallback=os.path.join(OCTOBOX_ROOT, "www"))

    def get_auto_virtual_hosts(self):
        """Check if auto virtual hosts is enabled."""
        val = self.config.get("preferences", "AutoVirtualHosts", fallback="0")
        return val in ("-1", "1", "true", "True")

    def get_run_at_startup(self):
        """Check if RunAtStartup is enabled."""
        val = self.config.get("preferences", "RunAtStartup", fallback="0")
        return val in ("-1", "1", "true", "True")

    def get_auto_start_services(self):
        """Check if AutoStart (services) is enabled."""
        val = self.config.get("preferences", "AutoStart", fallback="0")
        return val in ("-1", "1", "true", "True")

    def get_minimize_when_run(self):
        """Check if MinimizeWhenRun is enabled."""
        val = self.config.get("preferences", "MinimizeWhenRun", fallback="0")
        return val in ("-1", "1", "true", "True")

    def is_service_enabled(self, service_name):
        """Check if a service is enabled in configuration."""
        section = service_name.lower()
        if self.config.has_section(section):
            use_val = self.config.get(section, "Use", fallback="0")
            return use_val in ("-1", "1")
        return False

    def set_service_enabled(self, service_name, enabled):
        """Enable or disable a service in configuration."""
        section = service_name.lower()
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, "Use", "-1" if enabled else "0")
        self.save()

    def is_ssl_enabled(self, service_name):
        """Check if SSL is enabled for a service."""
        section = service_name.lower()
        if self.config.has_section(section):
            val = self.config.get(section, "SSLEnabled", fallback="0")
            return val in ("-1", "1")
        return False

    def get_all_services_config(self):
        """Get configuration for all services including ports."""
        services = ["apache", "mysql", "nginx", "php", "mongodb",
                     "postgresql", "memcached", "redis", "mailpit", "cronical", "tor"]
        result = {}
        for svc in services:
            result[svc] = {
                "enabled": self.is_service_enabled(svc),
                "ssl": self.is_ssl_enabled(svc),
                "port": self.get_service_port(svc),
                "hidden": svc in self.get_hidden_services()
            }
        return result

    def get_service_port(self, service_name):
        """Get the port for a service."""
        defaults = {
            "apache": "80", "nginx": "80", "mysql": "3306",
            "postgresql": "5432", "mongodb": "27017",
            "redis": "6379", "memcached": "11211", "mailpit": "8025"
        }
        section = service_name.lower()
        if self.config.has_section(section):
            return self.config.get(section, "Port", fallback=defaults.get(section, ""))
        return defaults.get(section, "")

    def set_service_port(self, service_name, port):
        """Set the port for a service."""
        section = service_name.lower()
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, "Port", str(port))
        self.save()

    def get_tld(self):
        """Getconfigured TLD for virtual hosts."""
        return self.config.get("preferences", "HostnameFormat", fallback=".test").replace("{name}", "")

    def set_preference(self, key, value):
        """Set a preference value."""
        if not self.config.has_section("preferences"):
            self.config.add_section("preferences")
        self.config.set("preferences", key, str(value))
        self.save()

    def get_preference(self, key, fallback=""):
        """Get a preference value."""
        if self.config.has_section("preferences"):
            return self.config.get("preferences", key, fallback=fallback)
        return fallback

    def get_language(self):
        """Get configured language."""
        return self.config.get("preferences", "Lang", fallback="English")

    def get_hidden_services(self):
        """Get list of services hidden from dashboard."""
        val = self.config.get("preferences", "HiddenServices", fallback="")
        return [s.strip() for s in val.split(",") if s.strip()]

    def get_tor_project(self):
        """Get the project name selected for Tor."""
        return self.config.get("preferences", "TorProject", fallback="")

    def get_nodejs_version(self):
        """Get the preferred Node.js version directory name."""
        return self.config.get("preferences", "NodeJSVersion", fallback="")

    def set_nodejs_version(self, version_dir):
        """Set the preferred Node.js version directory name."""
        self.set_preference("NodeJSVersion", version_dir)

    def set_tor_project(self, project_name):
        """Set the project name for Tor."""
        self.set_preference("TorProject", project_name)

    def set_service_hidden(self, service_name, hidden):
        """Show or hide a service on the dashboard."""
        hidden_list = self.get_hidden_services()
        if hidden and service_name not in hidden_list:
            hidden_list.append(service_name)
        elif not hidden and service_name in hidden_list:
            hidden_list.remove(service_name)
        self.set_preference("HiddenServices", ",".join(hidden_list))

    def get_custom_quicklinks(self):
        """Get custom quick links as a list of dicts."""
        import json
        val = self.config.get("preferences", "CustomQuickLinks", fallback="[]")
        try:
            return json.loads(val)
        except Exception:
            return []

    def set_custom_quicklinks(self, links_list):
        """Save custom quick links."""
        import json
        self.set_preference("CustomQuickLinks", json.dumps(links_list))

    def to_dict(self):
        """Export full config as dict."""
        result = {}
        for section in self.config.sections():
            result[section] = dict(self.config.items(section))
        return result
