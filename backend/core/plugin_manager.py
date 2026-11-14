import os
import requests
import zipfile
import io
from backend.core.paths import PLUGINS_DIR

class PluginManager:
    def __init__(self, plugin_dir=None):
        plugin_dir = plugin_dir or str(PLUGINS_DIR)
        self.plugin_dir = os.path.abspath(plugin_dir)
        os.makedirs(self.plugin_dir, exist_ok=True)
        self.default_repositories = [
            repo.strip()
            for repo in os.getenv("PRIVATE_AGENT_PLUGIN_REPOS", "").split(",")
            if repo.strip()
        ]

    async def initialize_plugins(self):
        skills_dir = os.path.join(self.plugin_dir, "skills")
        skill_count = 0
        for root, _, files in os.walk(skills_dir):
            if "SKILL.md" in files:
                skill_count += 1
        print(f"Plugin startup: discovered {skill_count} local skills.")

        if os.getenv("PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS", "").lower() == "true":
            for repo_url in self.default_repositories:
                self.download_and_extract(repo_url)
        elif self.default_repositories:
            print("Plugin downloads configured but disabled. Set PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true to enable.")

    def download_and_extract(self, zip_url: str):
        repo_name = zip_url.split("/")[-5]
        target_path = os.path.join(self.plugin_dir, repo_name)
        if os.path.exists(target_path):
            print(f"Plugin {repo_name} already exists. Skipping download.")
            return

        print(f"Downloading {repo_name} from GitHub...")
        try:
            response = requests.get(zip_url)
            response.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(response.content)) as zip_ref:
                zip_ref.extractall(self.plugin_dir)
            print(f"Extracted {repo_name} successfully.")
        except Exception as e:
            print(f"Failed to download {zip_url}: {e}")

    def install_dependencies(self):
        print("Automatic plugin dependency installation is disabled. Install plugin requirements manually when needed.")
