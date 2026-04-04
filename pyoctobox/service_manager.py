"""
PyOctobox - Service Manager
Manages starting, stopping, and monitoring of web development services.
"""
import subprocess
import os
import signal
import time
import psutil

import sys
from octobox_paths import OCTOBOX_ROOT, BASE_DIR
BIN_DIR = os.path.join(OCTOBOX_ROOT, "bin")
ETC_DIR = os.path.join(OCTOBOX_ROOT, "etc")
DATA_DIR = os.path.join(OCTOBOX_ROOT, "data")
TMP_DIR = os.path.join(OCTOBOX_ROOT, "tmp")
WWW_DIR = os.path.join(OCTOBOX_ROOT, "www")


def _find_versioned_dir(base_dir):
    """Find the first versioned subdirectory inside a bin folder."""
    if os.path.isdir(base_dir):
        for entry in os.listdir(base_dir):
            full = os.path.join(base_dir, entry)
            if os.path.isdir(full):
                return full
    return None


class ServiceProcess:
    """Tracks a running service process."""

    def __init__(self, name, process=None, pid=None):
        self.name = name
        self.process = process
        self.pid = pid
        self.start_time = None

    def is_running(self):
        if self.pid:
            try:
                p = psutil.Process(self.pid)
                return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                return False
        if self.process:
            return self.process.poll() is None
        return False


class ServiceManager:
    """Manages all web development services."""

    def __init__(self, config_mgr=None):
        self.services = {}
        self.config_mgr = config_mgr
        self._discover_paths()

    def _discover_paths(self):
        """Discover installed service binary paths."""
        self.paths = {}

        # Apache
        apache_dir = _find_versioned_dir(os.path.join(BIN_DIR, "apache"))
        if apache_dir:
            self.paths["apache"] = {
                "dir": apache_dir,
                "bin": os.path.join(apache_dir, "bin", "httpd.exe"),
                "conf": os.path.join(apache_dir, "conf", "httpd.conf"),
            }

        # MySQL
        mysql_dir = _find_versioned_dir(os.path.join(BIN_DIR, "mysql"))
        if mysql_dir:
            self.paths["mysql"] = {
                "dir": mysql_dir,
                "bin": os.path.join(mysql_dir, "bin", "mysqld.exe"),
                "data_dir": os.path.join(DATA_DIR, "mysql-8.4"),  # adapt as needed
            }

        # Nginx
        nginx_dir = _find_versioned_dir(os.path.join(BIN_DIR, "nginx"))
        if nginx_dir:
            self.paths["nginx"] = {
                "dir": nginx_dir,
                "bin": os.path.join(nginx_dir, "nginx.exe"),
                "conf": os.path.join(nginx_dir, "conf", "nginx.conf"),
            }

        # PHP
        php_dir = _find_versioned_dir(os.path.join(BIN_DIR, "php"))
        if php_dir:
            self.paths["php"] = {
                "dir": php_dir,
                "bin": os.path.join(php_dir, "php-cgi.exe"),
                "ini": os.path.join(php_dir, "php.ini"),
            }

        # Redis
        redis_dir = _find_versioned_dir(os.path.join(BIN_DIR, "redis"))
        if redis_dir:
            redis_bin = os.path.join(redis_dir, "redis-server.exe")
            if os.path.exists(redis_bin):
                self.paths["redis"] = {
                    "dir": redis_dir,
                    "bin": redis_bin,
                }

        # Memcached
        memcached_dir = _find_versioned_dir(os.path.join(BIN_DIR, "memcached"))
        if memcached_dir:
            memcached_bin = os.path.join(memcached_dir, "memcached.exe")
            if os.path.exists(memcached_bin):
                self.paths["memcached"] = {
                    "dir": memcached_dir,
                    "bin": memcached_bin,
                }

        # Cronical (Cron)
        cronical_dir = os.path.join(BIN_DIR, "cronical")
        if os.path.isdir(cronical_dir):
            cronical_bin = os.path.join(cronical_dir, "Cronical.exe")
            if os.path.exists(cronical_bin):
                self.paths["cronical"] = {
                    "dir": cronical_dir,
                    "bin": cronical_bin,
                }

        # Tor
        tor_dir = os.path.join(BIN_DIR, "tor")
        if os.path.isdir(tor_dir):
            tor_bin = os.path.join(tor_dir, "tor.exe")
            if os.path.exists(tor_bin):
                self.paths["tor"] = {
                    "dir": tor_dir,
                    "bin": tor_bin,
                }

    def get_nodejs_info(self):
        """Get list of installed Node.js versions and current selection."""
        nodejs_base = os.path.join(BIN_DIR, "nodejs")
        versions = []
        if os.path.exists(nodejs_base):
            for entry in os.listdir(nodejs_base):
                full = os.path.join(nodejs_base, entry)
                if os.path.isdir(full):
                    # Try to get version from node -v if possible, or just dir name
                    node_exe = os.path.join(full, "node.exe")
                    if os.path.exists(node_exe):
                        versions.append({
                            "id": entry,
                            "path": full,
                            "bin": node_exe
                        })
        
        current = ""
        if self.config_mgr:
            current = self.config_mgr.get_nodejs_version()
        
        # If no current, pick the first one
        if not current and versions:
            current = versions[0]["id"]
            
        return {
            "versions": versions,
            "current": current
        }

    def get_npm_packages(self, node_dir):
        """List global npm packages for a specific node version."""
        npm_bin = os.path.join(node_dir, "npm.cmd")
        if not os.path.exists(npm_bin):
            return []
            
        try:
            # Run npm list -g --depth=0 --json
            result = subprocess.run(
                [npm_bin, "list", "-g", "--depth=0", "--json"],
                capture_output=True, text=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                packages = []
                for name, info in data.get("dependencies", {}).items():
                    packages.append({
                        "name": name,
                        "version": info.get("version", "unknown")
                    })
                return packages
        except Exception:
            pass
        return []

    def get_available_services(self):
        """Return list of available (installed AND enabled) service names."""
        installed = list(self.paths.keys())
        if not self.config_mgr:
            return installed
            
        # Filter by enabled state in config if available
        enabled_services = []
        for svc in installed:
            if self.config_mgr.is_service_enabled(svc):
                enabled_services.append(svc)
        return enabled_services

    def start(self, service_name):
        """Start a service."""
        service_name = service_name.lower()
        if service_name in self.services and self.services[service_name].is_running():
            return {"status": "already_running", "message": f"{service_name} zaten çalışıyor"}

        if service_name not in self.paths:
            return {"status": "error", "message": f"{service_name} bulunamadı"}

        try:
            if service_name == "apache":
                return self._start_apache()
            elif service_name == "mysql":
                return self._start_mysql()
            elif service_name == "nginx":
                return self._start_nginx()
            elif service_name == "php":
                return self._start_php_cgi()
            elif service_name == "redis":
                return self._start_generic(service_name)
            elif service_name == "memcached":
                return self._start_generic(service_name)
            elif service_name == "cronical":
                return self._start_generic(service_name, args=["--console"])
            elif service_name == "tor":
                return self._start_tor()
            elif service_name == "pubdomain":
                return self._start_pub_domain()
            else:
                return {"status": "error", "message": f"{service_name} için başlatma desteği yok"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def stop(self, service_name):
        """Stop a service."""
        service_name = service_name.lower()

        if service_name == "apache":
            return self._stop_apache()
        elif service_name == "nginx":
            return self._stop_nginx()

        if service_name not in self.services:
            # Try to find by process name
            return self._kill_by_name(service_name)

        svc = self.services[service_name]
        if not svc.is_running():
            del self.services[service_name]
            return {"status": "not_running", "message": f"{service_name} zaten durmuş"}

        try:
            if svc.pid:
                parent = psutil.Process(svc.pid)
                children = parent.children(recursive=True)
                for child in children:
                    child.terminate()
                parent.terminate()
                gone, alive = psutil.wait_procs([parent] + children, timeout=5)
                for p in alive:
                    p.kill()
            elif svc.process:
                svc.process.terminate()
                try:
                    svc.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    svc.process.kill()

            del self.services[service_name]
            
            # Persist state if config_mgr is available
            if self.config_mgr:
                self.config_mgr.set_service_enabled(service_name, False)
                
            return {"status": "stopped", "message": f"{service_name} durduruldu"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def restart(self, service_name):
        """Restart a service."""
        self.stop(service_name)
        time.sleep(1)
        return self.start(service_name)

    def status(self, service_name):
        """Get status of a service."""
        service_name = service_name.lower()

        # Check tracked processes
        if service_name in self.services and self.services[service_name].is_running():
            svc = self.services[service_name]
            uptime = ""
            if svc.start_time:
                elapsed = time.time() - svc.start_time
                mins = int(elapsed // 60)
                secs = int(elapsed % 60)
                uptime = f"{mins}dk {secs}sn"
            return {
                "running": True,
                "pid": svc.pid,
                "uptime": uptime
            }

        # Check if running externally (not started by us)
        process_names = {
            "tor": "tor.exe",
            "apache": "httpd.exe",
            "mysql": "mysqld.exe",
            "nginx": "nginx.exe",
            "php": "php-cgi.exe",
            "redis": "redis-server.exe",
            "memcached": "memcached.exe",
            "cronical": "Cronical.exe",
        }

        pname = process_names.get(service_name)
        if pname:
            for proc in psutil.process_iter(["name", "pid"]):
                try:
                    if proc.info["name"] and proc.info["name"].lower() == pname.lower():
                        # Track it
                        sp = ServiceProcess(service_name, pid=proc.info["pid"])
                        sp.start_time = proc.create_time()
                        self.services[service_name] = sp
                        elapsed = time.time() - sp.start_time
                        mins = int(elapsed // 60)
                        secs = int(elapsed % 60)
                        return {
                            "running": True,
                            "pid": proc.info["pid"],
                            "uptime": f"{mins}dk {secs}sn"
                        }
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

        return {"running": False, "pid": None, "uptime": ""}

    def get_all_status(self):
        """Get status for all available services."""
        result = {}
        all_services = ["apache", "mysql", "nginx", "php", "redis", "memcached", "cronical", "tor", "pubdomain"]
        for svc in all_services:
            info = self.paths.get(svc)
            st = self.status(svc)
            item_data = {
                "installed": svc in self.paths if svc != "pubdomain" else True,
                "enabled": self.config_mgr.is_service_enabled(svc) if self.config_mgr else True,
                "running": st["running"],
                "pid": st.get("pid"),
                "uptime": st.get("uptime", ""),
                "path": info["bin"] if info else None,
                "version": self._get_version_from_path(svc),
            }
            
            # Special case for pubdomain which doesn't have a simple bin path in paths dict
            if svc == "pubdomain":
                from pub_domain_manager import PubDomainManager
                pdm = PubDomainManager(self.config_mgr)
                pdm_status = pdm.get_status()
                provider = pdm_status["provider"]
                item_data["installed"] = pdm_status[provider]["installed"]
                item_data["path"] = provider
                
            result[svc] = item_data
        return result

    def _get_version_from_path(self, service_name):
        """Extract version from directory name."""
        if service_name in self.paths:
            dirname = os.path.basename(self.paths[service_name]["dir"])
            # e.g. "httpd-2.4.62-240904-win64-VS17" -> "2.4.62"
            parts = dirname.split("-")
            for part in parts:
                if part and part[0].isdigit() and "." in part:
                    return part
        return ""

    # --- Service-specific start methods ---

    def _start_apache(self):
        """Start Apache httpd."""
        info = self.paths["apache"]
        cmd = [info["bin"]]
        env = os.environ.copy()
        env["PATH"] = os.path.join(info["dir"], "bin") + ";" + env.get("PATH", "")

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(1)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"Apache başlatılamadı: {stderr}"}

        sp = ServiceProcess("apache", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["apache"] = sp
        
        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("apache", True)
            
        return {"status": "started", "message": "Apache başlatıldı", "pid": proc.pid}

    def _stop_apache(self):
        """Stop Apache gracefully."""
        info = self.paths.get("apache")
        if info:
            try:
                subprocess.run(
                    [info["bin"], "-k", "stop"],
                    cwd=info["dir"],
                    timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            except Exception:
                pass

        if "apache" in self.services:
            del self.services["apache"]

        # Kill any remaining httpd processes
        self._kill_by_name("apache")
        return {"status": "stopped", "message": "Apache durduruldu"}

    def _start_mysql(self):
        """Start MySQL server."""
        info = self.paths["mysql"]
        data_dir = info.get("data_dir", "")

        # Find actual data directory
        if not os.path.isdir(data_dir):
            # Try to find it
            for entry in os.listdir(DATA_DIR):
                if entry.startswith("mysql"):
                    data_dir = os.path.join(DATA_DIR, entry)
                    break

        cmd = [
            info["bin"],
            f"--datadir={data_dir}",
            "--port=3306",
            f"--socket={os.path.join(TMP_DIR, 'mysql.sock')}",
        ]

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(2)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"MySQL başlatılamadı: {stderr}"}

        sp = ServiceProcess("mysql", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["mysql"] = sp

        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("mysql", True)

        return {"status": "started", "message": "MySQL başlatıldı", "pid": proc.pid}

    def _start_nginx(self):
        """Start Nginx."""
        info = self.paths["nginx"]
        cmd = [info["bin"]]

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(1)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"Nginx başlatılamadı: {stderr}"}

        sp = ServiceProcess("nginx", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["nginx"] = sp
        
        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("nginx", True)
            
        return {"status": "started", "message": "Nginx başlatıldı", "pid": proc.pid}

    def _stop_nginx(self):
        """Stop Nginx gracefully."""
        info = self.paths.get("nginx")
        if info:
            try:
                subprocess.run(
                    [info["bin"], "-s", "stop"],
                    cwd=info["dir"],
                    timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            except Exception:
                pass

        if "nginx" in self.services:
            del self.services["nginx"]

        self._kill_by_name("nginx")
        return {"status": "stopped", "message": "Nginx durduruldu"}

    def _start_php_cgi(self):
        """Start PHP FastCGI process."""
        info = self.paths["php"]
        env = os.environ.copy()
        env["PHP_FCGI_MAX_REQUESTS"] = "0"
        env["PHP_FCGI_CHILDREN"] = "4"

        cmd = [info["bin"], "-b", "127.0.0.1:10987"]

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(1)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"PHP-CGI başlatılamadı: {stderr}"}

        sp = ServiceProcess("php", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["php"] = sp
        
        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("php", True)
            
        return {"status": "started", "message": "PHP-CGI başlatıldı", "pid": proc.pid}

    def _start_generic(self, service_name, args=None):
        """Start a generic service (redis, memcached)."""
        info = self.paths[service_name]
        cmd = [info["bin"]]
        if args:
            cmd.extend(args)

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(1)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"{service_name} başlatılamadı: {stderr}"}

        sp = ServiceProcess(service_name, process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services[service_name] = sp
        
        # Persist state if config_mgr is available
        if self.config_mgr:
            self.config_mgr.set_service_enabled(service_name, True)
            
        return {"status": "started", "message": f"{service_name} başlatıldı", "pid": proc.pid}

    def _start_tor(self):
        """Start Tor service with hidden service config."""
        from tor_manager import TorManager, TOR_RC_PATH
        tm = TorManager(self.config_mgr)
        
        # Determine target port (Apache or Nginx)
        web_port = 80
        if self.config_mgr:
            if self.config_mgr.is_service_enabled("nginx"):
                web_port = self.config_mgr.get_service_port("nginx")
            else:
                web_port = self.config_mgr.get_service_port("apache")
        
        tm.generate_torrc(web_port)
        
        info = self.paths["tor"]
        cmd = [info["bin"], "-f", TOR_RC_PATH]

        proc = subprocess.Popen(
            cmd, cwd=info["dir"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(2)

        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"Tor başlatılamadı: {stderr}"}

        sp = ServiceProcess("tor", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["tor"] = sp

        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("tor", True)

        # Try to update vhost alias after a short delay (once Tor generates hostname)
        def _update_later():
            time.sleep(10)
            tm.update_vhost_alias(self)
        
        import threading
        threading.Thread(target=_update_later, daemon=True).start()

        return {"status": "started", "message": "Tor başlatıldı", "pid": proc.pid}

    def _start_pub_domain(self):
        """Start Cloudflare Tunnel or Ngrok."""
        from pub_domain_manager import PubDomainManager
        pdm = PubDomainManager(self.config_mgr)
        cmd = pdm.get_start_command()
        
        if not cmd:
            return {"status": "error", "message": "Public Domain yapılandırması eksik (Token veya Proje)"}
        
        provider = pdm.get_status()["provider"]
        
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        time.sleep(2)
        
        if proc.poll() is not None:
            stderr = proc.stderr.read().decode("utf-8", errors="replace")
            return {"status": "error", "message": f"Public Domain başlatılamadı: {stderr}"}
            
        sp = ServiceProcess("pubdomain", process=proc, pid=proc.pid)
        sp.start_time = time.time()
        self.services["pubdomain"] = sp
        
        # Persist state
        if self.config_mgr:
            self.config_mgr.set_service_enabled("pubdomain", True)
            
        return {"status": "started", "message": f"Public Domain ({provider}) başlatıldı", "pid": proc.pid}

    def _kill_by_name(self, service_name):
        """Kill a service by process name."""
        process_names = {
            "tor": "tor.exe",
            "apache": "httpd.exe",
            "mysql": "mysqld.exe",
            "nginx": "nginx.exe",
            "php": "php-cgi.exe",
            "redis": "redis-server.exe",
            "memcached": "memcached.exe",
            "cronical": "Cronical.exe",
            "pubdomain": ["cloudflared.exe", "ngrok.exe"],
        }
        pname = process_names.get(service_name)
        if not pname:
            return {"status": "error", "message": f"{service_name} işlem adı bilinmiyor"}

        killed = False
        for proc in psutil.process_iter(["name", "pid"]):
            try:
                curr_name = proc.info["name"]
                if not curr_name: continue
                
                is_match = False
                if isinstance(pname, list):
                    is_match = any(curr_name.lower() == p.lower() for p in pname)
                else:
                    is_match = curr_name.lower() == pname.lower()
                    
                if is_match:
                    proc.kill()
                    killed = True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if service_name in self.services:
            del self.services[service_name]

        if killed:
            return {"status": "stopped", "message": f"{service_name} durduruldu"}
        return {"status": "not_running", "message": f"{service_name} zaten durmuş"}

    def start_all(self):
        """Start all available and enabled services."""
        results = {}
        # We use a prioritized list for starting
        priority = ["mysql", "apache", "nginx", "php", "redis", "memcached", "cronical"]
        available_and_enabled = self.get_available_services()
        
        for svc in priority:
            if svc in available_and_enabled:
                results[svc] = self.start(svc)
                
        # Any other services that might be available but not in priority list
        for svc in available_and_enabled:
            if svc not in results:
                results[svc] = self.start(svc)
                
        return results

    def stop_all(self):
        """Stop all running services."""
        results = {}
        # Use known services list
        all_services = ["apache", "mysql", "nginx", "php", "redis", "memcached", "mongodb", "postgresql", "mailpit", "cronical"]
        for svc in all_services:
            results[svc] = self.stop(svc)
        return results
