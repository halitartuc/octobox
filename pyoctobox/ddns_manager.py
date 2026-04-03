"""
PyOctobox - DDNS Manager
Handles periodic IP updates for DuckDNS, No-IP, and Afraid.org (FreeDNS).
"""
import requests
import time
import base64

class DDNSManager:
    def __init__(self, config_mgr=None):
        self.config_mgr = config_mgr
        self.last_update = 0
        self.last_status = "Not started"

    def get_public_ip(self):
        """Fetch current public IP address."""
        try:
            return requests.get("https://api.ipify.org", timeout=5).text
        except:
            return None

    def update_ddns(self):
        """Update DDNS for the configured provider."""
        if not self.config_mgr: return False
        
        provider = self.config_mgr.get_preference("DDNS_Provider", fallback="")
        if not provider:
            self.last_status = "Provider not configured"
            return False

        public_ip = self.get_public_ip()
        if not public_ip:
            self.last_status = "Could not fetch public IP"
            return False

        try:
            if provider == "duckdns":
                token = self.config_mgr.get_preference("DDNS_Token")
                domain = self.config_mgr.get_preference("DDNS_Domain")
                if not token or not domain: raise Exception("Missing credentials")
                url = f"https://www.duckdns.org/update?domains={domain}&token={token}&ip={public_ip}"
                res = requests.get(url, timeout=10)
                if res.text.strip() == "OK":
                    self.last_status = f"Update OK ({public_ip})"
                    self.last_update = time.time()
                    return True
                else:
                    self.last_status = f"Update Error: {res.text}"

            elif provider == "noip":
                user = self.config_mgr.get_preference("DDNS_User")
                pw = self.config_mgr.get_preference("DDNS_Pass")
                host = self.config_mgr.get_preference("DDNS_Host")
                if not user or not pw or not host: raise Exception("Missing credentials")
                
                auth = base64.b64encode(f"{user}:{pw}".encode()).decode()
                headers = {"Authorization": f"Basic {auth}", "User-Agent": "PyOctobox-DDNS/1.0 info@octobox.local"}
                url = f"https://dynupdate.no-ip.com/nic/update?hostname={host}&myip={public_ip}"
                res = requests.get(url, headers=headers, timeout=10)
                if "nochg" in res.text or "good" in res.text:
                    self.last_status = f"Update OK ({public_ip})"
                    self.last_update = time.time()
                    return True
                else:
                    self.last_status = f"Update Error: {res.text}"

            elif provider == "freedns":
                token = self.config_mgr.get_preference("DDNS_Token") # Usually the key from update URL
                if not token: raise Exception("Missing token")
                url = f"https://sync.afraid.org/u/{token}/?address={public_ip}"
                res = requests.get(url, timeout=10)
                if "Updated" in res.text or "has not changed" in res.text:
                    self.last_status = f"Update OK ({public_ip})"
                    self.last_update = time.time()
                    return True
                else:
                    self.last_status = f"Update Error: {res.text}"

            return False
        except Exception as e:
            self.last_status = f"Exception: {str(e)}"
            return False

    def get_status(self):
        """Get current DDNS status."""
        return {
            "last_update": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.last_update)) if self.last_update > 0 else "Never",
            "status": self.last_status,
            "enabled": self.config_mgr.get_preference("DDNS_Enabled", fallback="0") == "1",
            "provider": self.config_mgr.get_preference("DDNS_Provider", fallback="") if self.config_mgr else "",
            "domain": self.config_mgr.get_preference("DDNS_Domain", fallback="") if self.config_mgr else "",
            "host": self.config_mgr.get_preference("DDNS_Host", fallback="") if self.config_mgr else "",
            "user": self.config_mgr.get_preference("DDNS_User", fallback="") if self.config_mgr else "",
            "token": self.config_mgr.get_preference("DDNS_Token", fallback="") if self.config_mgr else ""
        }
