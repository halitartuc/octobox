import os
import sys
import json

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
CFG_PATH = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'PyOctobox', 'root_config.json')

def is_valid_octobox(path):
    if not path or not os.path.isdir(path):
        return False
    return os.path.isdir(os.path.join(path, "bin")) and os.path.isdir(os.path.join(path, "www"))

def get_saved_root():
    if os.path.exists(CFG_PATH):
        try:
            with open(CFG_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('OCTOBOX_ROOT')
        except:
            pass
    return None

def save_root(path):
    os.makedirs(os.path.dirname(CFG_PATH), exist_ok=True)
    with open(CFG_PATH, 'w', encoding='utf-8') as f:
        json.dump({'OCTOBOX_ROOT': path}, f)

def prompt_user_for_root():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    import locale
    
    # Simple language detection for first-run
    try:
        sys_lang = locale.getdefaultlocale()[0]
        is_tr = sys_lang and sys_lang.startswith('tr')
    except:
        is_tr = False

    t = {
        "title": "PyOctobox Setup" if not is_tr else "PyOctobox İlk Kurulum",
        "msg_intro": "Please select the Octobox root directory (must contain 'bin' and 'www' folders, e.g., C:\\octobox)." if not is_tr else "PyOctobox'un çalışması için Octobox kök dizinini seçmeniz gerekiyor.\n(Lütfen içerisinde 'bin' ve 'www' klasörleri bulunan ana dizini seçin, örn: C:\\octobox)",
        "dlg_title": "Select Octobox Root Directory" if not is_tr else "Octobox Kök Dizinini Seçin (C:\\octobox)",
        "err_msg": "Octobox folder not selected. PyOctobox cannot run.\nRetry?" if not is_tr else "Octobox kurulum dizini seçilmedi. PyOctobox çalışamaz.\nTekrar denemek ister misiniz?",
        "err_title": "Error" if not is_tr else "Hata",
        "invalid_msg": "Octobox not found in: {folder}\nPlease select the correct folder containing 'bin' and 'www'." if not is_tr else "Seçilen klasörde Octobox bulunamadı: {folder}\nLütfen 'bin' ve 'www' içeren doğru Octobox klasörünü seçin."
    }

    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    messagebox.showinfo(t["title"], t["msg_intro"])
    
    while True:
        folder = filedialog.askdirectory(title=t["dlg_title"])
        if not folder:
            resp = messagebox.askretrycancel(t["err_title"], t["err_msg"])
            if not resp:
                sys.exit(1)
        else:
            if is_valid_octobox(folder):
                save_root(folder)
                return folder
            else:
                messagebox.showerror(t["err_title"], t["invalid_msg"].format(folder=folder))

def resolve_octobox_root(force_prompt=False):
    if not force_prompt:
        saved = get_saved_root()
        if saved and is_valid_octobox(saved):
            return saved
    return prompt_user_for_root()

# Only resolve at import time if we are not forcing a prompt
# (We will resolve it globally here)
OCTOBOX_ROOT = resolve_octobox_root()
