"""
PyOctobox - Public Domain Manager
Handles Cloudflare Tunnel and Ngrok for exposing local projects to the internet.
"""
import os
import subprocess
import time
from octobox_paths import OCTOBOX_ROOT, BASE_DIR

CLOUDFLARE_BIN = os.path.join(OCTOBOX_ROOT, "bin", "cloudflared", "cloudflared.exe")
NGROK_BIN = os.path.join(OCTOBOX_ROOT, "bin", "ngrok", "ngrok.exe")

class PubDomainManager:
    def __init__(self, config_mgr=None):
        self.config_mgr = config_mgr

    def get_status(self):
        """Get status of public domain providers."""
        return {
            "cloudflare": {
                "installed": os.path.exists(CLOUDFLARE_BIN),
                "token": self.config_mgr.get_preference("CF_Token") if self.config_mgr else "",
            },
            "ngrok": {
                "installed": os.path.exists(NGROK_BIN),
                "token": self.config_mgr.get_preference("Ngrok_Token") if self.config_mgr else "",
            },
            "project": self.config_mgr.get_preference("PubDomain_Project", fallback="") if self.config_mgr else "",
            "provider": self.config_mgr.get_preference("PubDomain_Provider", fallback="cloudflare") if self.config_mgr else "cloudflare"
        }

    def set_config(self, provider, token, project):
        """Save public domain configuration."""
        if not self.config_mgr: return
        
        if provider == "cloudflare":
            self.config_mgr.set_preference("CF_Token", token)
        else:
            self.config_mgr.set_preference("Ngrok_Token", token)
            
        self.config_mgr.set_preference("PubDomain_Provider", provider)
        self.config_mgr.set_preference("PubDomain_Project", project)

    def get_start_command(self):
        """Build the command to start the selected public domain provider."""
        if not self.config_mgr: return None
        
        provider = self.config_mgr.get_preference("PubDomain_Provider") or "cloudflare"
        project = self.config_mgr.get_preference("PubDomain_Project")
        
        if not project: return None
        
        # Determine target port (Apache or Nginx)
        port = 80
        if self.config_mgr.is_service_enabled("nginx"):
            port = self.config_mgr.get_service_port("nginx")
        else:
            port = self.config_mgr.get_service_port("apache")

        if provider == "cloudflare":
            token = self.config_mgr.get_preference("CF_Token")
            if not token: return None
            return [CLOUDFLARE_BIN, "tunnel", "--run", "--token", token]
        
        elif provider == "ngrok":
            token = self.config_mgr.get_preference("Ngrok_Token")
            if not token: return None
            # Set auth token first (config write)
            subprocess.run([NGROK_BIN, "config", "add-authtoken", token], creationflags=subprocess.CREATE_NO_WINDOW)
            return [NGROK_BIN, "http", str(port)]
            
        return None
