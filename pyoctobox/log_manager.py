"""
PyOctobox - Log Manager
Reads and monitors log files for Apache, MySQL, Nginx, and PHP.
"""
import os
import collections

import sys
from octobox_paths import OCTOBOX_ROOT, BASE_DIR


def _find_versioned_dir(base_dir):
    """Find the first versioned subdirectory."""
    if os.path.isdir(base_dir):
        for entry in os.listdir(base_dir):
            full = os.path.join(base_dir, entry)
            if os.path.isdir(full):
                return full
    return None


class LogManager:
    """Manages reading log files from various services."""

    def __init__(self):
        self.log_paths = self._discover_logs()

    def _discover_logs(self):
        """Discover available log files."""
        logs = {}
        bin_dir = os.path.join(OCTOBOX_ROOT, "bin")

        # Apache logs
        apache_dir = _find_versioned_dir(os.path.join(bin_dir, "apache"))
        if apache_dir:
            logs_dir = os.path.join(apache_dir, "logs")
            if os.path.isdir(logs_dir):
                for f in ["error.log", "access.log"]:
                    path = os.path.join(logs_dir, f)
                    if os.path.exists(path):
                        logs[f"apache_{f.replace('.log', '')}"] = path

        # MySQL logs
        data_dir = os.path.join(OCTOBOX_ROOT, "data")
        if os.path.isdir(data_dir):
            for entry in os.listdir(data_dir):
                if entry.startswith("mysql"):
                    mysql_data = os.path.join(data_dir, entry)
                    for f in os.listdir(mysql_data):
                        if f.endswith(".err"):
                            logs["mysql_error"] = os.path.join(mysql_data, f)

        # Nginx logs
        nginx_dir = _find_versioned_dir(os.path.join(bin_dir, "nginx"))
        if nginx_dir:
            logs_dir = os.path.join(nginx_dir, "logs")
            if os.path.isdir(logs_dir):
                for f in ["error.log", "access.log"]:
                    path = os.path.join(logs_dir, f)
                    if os.path.exists(path):
                        logs[f"nginx_{f.replace('.log', '')}"] = path

        # PHP error log
        php_dir = _find_versioned_dir(os.path.join(bin_dir, "php"))
        if php_dir:
            php_log = os.path.join(php_dir, "logs", "php_error.log")
            if os.path.exists(php_log):
                logs["php_error"] = php_log

        return logs

    def get_available_logs(self):
        """Return list of available log names."""
        return list(self.log_paths.keys())

    def read_log(self, log_name, lines=100):
        """Read last N lines of a log file."""
        if log_name not in self.log_paths:
            return {"error": f"Log bulunamadı: {log_name}"}

        path = self.log_paths[log_name]
        if not os.path.exists(path):
            return {"lines": [], "path": path, "size": 0}

        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                all_lines = f.readlines()
                tail = all_lines[-lines:] if len(all_lines) > lines else all_lines
                return {
                    "lines": [l.rstrip() for l in tail],
                    "path": path,
                    "size": os.path.getsize(path),
                    "total_lines": len(all_lines),
                }
        except Exception as e:
            return {"error": str(e)}

    def clear_log(self, log_name):
        """Clear a log file."""
        if log_name not in self.log_paths:
            return {"error": f"Log bulunamadı: {log_name}"}

        path = self.log_paths[log_name]
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("")
            return {"status": "cleared", "message": f"{log_name} temizlendi"}
        except Exception as e:
            return {"error": str(e)}

    def get_log_sizes(self):
        """Get sizes for all log files."""
        sizes = {}
        for name, path in self.log_paths.items():
            if os.path.exists(path):
                size = os.path.getsize(path)
                if size < 1024:
                    sizes[name] = f"{size} B"
                elif size < 1024 * 1024:
                    sizes[name] = f"{size / 1024:.1f} KB"
                else:
                    sizes[name] = f"{size / (1024*1024):.1f} MB"
            else:
                sizes[name] = "0 B"
        return sizes
