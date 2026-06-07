import os
import subprocess
import sys

def build_executable():
    """
    Uses PyInstaller to bundle the backend and all its dependencies into a single executable.
    """
    print("Starting build process for Private Agent...")
    
    # Ensure pyinstaller is installed
    try:
        import PyInstaller
    except ImportError:
        print("PyInstaller not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    
    main_script = os.path.join("backend", "api", "main.py")
    
    # PyInstaller arguments
    # --onefile: Create a single executable
    # --name: Name of the executable
    # --hidden-import: Ensure chromadb and fastapi dependencies are bundled
    args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", "PrivateAgent",
        "--hidden-import", "uvicorn",
        "--hidden-import", "fastapi",
        "--hidden-import", "chromadb",
        "--exclude-module", "tensorflow",
        "--exclude-module", "tensorboard",
        "--exclude-module", "torch",
        main_script
    ]
    
    try:
        subprocess.run(args, check=True)
        print("Build completed successfully. Executable is located in the 'dist' folder.")
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")

if __name__ == "__main__":
    build_executable()
