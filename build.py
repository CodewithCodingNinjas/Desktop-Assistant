"""
Build script for Atlas Desktop Assistant
Creates standalone .exe using PyInstaller
"""
import subprocess
import sys
import os
from pathlib import Path


def install_dependencies():
    """Install required packages"""
    packages = [
        'pyinstaller',
        'customtkinter',
        'pillow',
        'pystray',
        'pyttsx3',
        'SpeechRecognition',
        'pyaudio',
        'pycaw',
        'comtypes',
        'psutil',
        'pyautogui',
        'pygetwindow',
        'pywin32',
        'screen-brightness-control',
        'requests',
        'wikipedia',
        'pynput',
    ]
    
    print("Installing dependencies...")
    for pkg in packages:
        try:
            subprocess.check_call(
                [sys.executable, '-m', 'pip', 'install', pkg],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            print(f"  ✓ {pkg}")
        except subprocess.CalledProcessError:
            print(f"  ✗ {pkg} (failed)")


def build_exe():
    """Build the executable"""
    print("\nBuilding executable...")
    
    # Get the directory containing this script
    script_dir = Path(__file__).parent
    spec_file = script_dir / 'atlas.spec'
    
    if not spec_file.exists():
        print("Error: atlas.spec not found!")
        return False
    
    try:
        subprocess.check_call([
            sys.executable, '-m', 'PyInstaller',
            '--clean',
            '--noconfirm',
            str(spec_file)
        ])
        print("\n✓ Build completed successfully!")
        print(f"  Output: {script_dir / 'dist' / 'Atlas.exe'}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n✗ Build failed: {e}")
        return False


def main():
    """Main build process"""
    print("=" * 50)
    print("Atlas Desktop Assistant - Build Script")
    print("=" * 50)
    
    # Check for --install flag
    if '--install' in sys.argv:
        install_dependencies()
    
    # Build
    if '--build' in sys.argv or len(sys.argv) == 1:
        build_exe()


if __name__ == "__main__":
    main()
