# <img src="pyoctobox/logo.png" width="100" align="center"> Octobox 🐙
### The Modern, Lightweight, and Professional Local Development Suite

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-blue.svg)](#installation)
[![Software Version](https://img.shields.io/badge/version-1.0.0-orange.svg)](#)
[![UI Design](https://img.shields.io/badge/Design-Senior%20Dev%20Aesthetic-eb4034.svg)](#)

**Octobox** is a powerful, senior-engineered local development environment designed to be the modern successor to outdated tools like XAMPP and Laragon. It provides an all-in-one ecosystem for developers who demand speed, isolation, and a premium user experience.

---

## 🚀 What is Octobox?
Octobox is a lightweight, portable server management tool that automates the setup of your local development projects. Whether you are building WordPress sites, Laravel applications, or core PHP configurations, Octobox handles the heavy lifting of service orchestration with a single click.

It is built specifically for developers who value performance and a clean UI over legacy bloat.

---

## ✨ Key Features
Octobox comes packed with features that elevate your productivity from day one:

*   **⚡ Instant Server Management**: One-click start/stop for Apache, MySQL/MariaDB, and PHP.
*   **🌐 Virtual Hosts Manager**: Create custom domains (e.g., `myproject.test`) automatically without manual hosts or config editing.
*   **🧅 Built-in Tor Support**: Host and test your local projects on the onion network natively for privacy or decentralized testing.
*   **🔄 Dynamic DNS (DDNS)**: Integrated support for DuckDNS, No-IP, and Afraid.org. Point your home-hosted projects to the world.
*   **🎨 Senior Developer Aesthetic**: A premium UI featuring a high-contrast Dark Mode and a minimalist tray icon system.
*   **📦 Portable & Lightweight**: Optimized binary size. No registry-cluttering installation required; your system stays clean.
*   **🚀 Multi-PHP Versioning**: Seamlessly switch between PHP versions to test legacy or bleeding-edge code.

---

## 🛠️ Why Octobox?
| Feature | Octobox | XAMPP | Laragon |
| :--- | :--- | :--- | :--- |
| **Speed** | 🚀 Extremely Fast | 🐢 Average | 🚄 Fast |
| **Interface** | 💎 Modern Dark UI | 📻 Legacy Win98-style | 🖥️ Desktop Native |
| **Onion Hosting** | ✅ Native Support | ❌ No | ❌ No |
| **DDNS Support** | ✅ Built-in | ❌ No | ❌ Plugin-based |
| **Size** | 🍃 < 100MB (Base) | 🐘 > 500MB | 📦 ~300MB |

---

## 💻 Installation

### 🟦 Windows
Octobox is primarily optimized for Windows 10/11:
1.  **Installer (Recommended)**: Download `OctoboxSetup.exe` from the latest releases and follow the wizard.
2.  **Portable Version**: Extract the `Octobox.zip` archive to any directory (e.g., `C:\Octobox`) and execute `Octobox.exe`.
3.  **Permissions**: Run as Administrator to allow the automatic management of the `hosts` file for VirtualHosts.

### 🐧 Linux
Octobox is cross-platform capable via Python:
1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/yourusername/octobox.git
    cd octobox
    ```
2.  **Install Dependencies**:
    ```bash
    pip install -r pyoctobox/requirements.txt
    ```
3.  **Run**:
    ```bash
    python pyoctobox/app.py
    ```

---

## 🎯 Who is it for?
*   **Senior Developers**: Those who want a clean, isolated environment without the overhead of heavy virtualization or containers.
*   **Full-Stack Students**: Beginners who need a simple, visual, one-click solution to start coding PHP/MySQL.
*   **Freelancers**: Devs managing multiple client projects with custom local domains and needing DDNS for quick demos.
*   **Privacy Advocates**: Users leveraging the **Tor Service** for private web testing and hidden services.

---

## 💸 Why is it Free?
Octobox belongs to the community. We believe in:
1.  **Open Education**: Providing high-quality tools for everyone to learn web development without barriers.
2.  **Better Standards**: Encouraging developers to use modern local environments instead of archaic legacy software.
3.  **Open Source spirit**: The project logic is transparent, secure, and open for contributions.

---

## 🧱 The Stack
*   **Management Core**: Python 3.12 (Service Management & Orchestration)
*   **UI Engine**: Flask-based Responsive Local Admin (Senior Aesthetic)
*   **Services**: Apache 2.4, MariaDB 10, PHP 8.x
*   **Networking**: Tor (PyStem Controller), DDNS API Integration

---

## 🤝 Contributing
Contributions are what make the open-source community such an amazing place to learn, inspire, and create.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📜 License
Distributed under the MIT License. See `LICENSE` for more information.

---

### Created with ❤️ by Octobox Community
*Elevating the local development experience since 2026. Join us on GitHub!*
