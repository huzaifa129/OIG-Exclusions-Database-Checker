#!/usr/bin/env python3
"""
One-click setup script for OIG Checker
Creates virtual environment, installs dependencies, and builds executable
"""

import subprocess
import sys
import os
import time
import platform
import shutil
from pathlib import Path

def run_command(command, description, critical=True):
    """Run a command and handle errors"""
    print(f"\n🔄 {description}...")
    try:
        if isinstance(command, list):
            result = subprocess.run(command, check=True, capture_output=True, text=True)
        else:
            result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr.strip() or e.stdout.strip()}")
        if critical:
            print("This error prevents continuation.")
        return False

def check_prerequisites():
    """Check system prerequisites"""
    print("🔍 Checking prerequisites...")
    
    # Check Python version
    try:
        python_version = subprocess.check_output([sys.executable, "--version"], text=True).strip()
        print(f"✅ {python_version}")
        
        # Check if Python version is sufficient (3.8+)
        version_parts = python_version.split()[1].split('.')
        major, minor = int(version_parts[0]), int(version_parts[1])
        if major < 3 or (major == 3 and minor < 8):
            print("❌ Python 3.8+ required")
            return False
            
    except Exception:
        print("❌ Python not found or not accessible")
        return False
    
    # Check if Firefox is available (warn but don't fail)
    try:
        if platform.system() == "Darwin":  # macOS
            firefox_check = subprocess.run(["which", "firefox"], capture_output=True)
            if firefox_check.returncode != 0:
                # Try common Firefox locations on macOS
                firefox_paths = [
                    "/Applications/Firefox.app/Contents/MacOS/firefox",
                    "/usr/local/bin/firefox"
                ]
                firefox_found = any(os.path.exists(path) for path in firefox_paths)
                if not firefox_found:
                    print("⚠️  Firefox not found. Please install Firefox browser before running the app.")
        elif platform.system() == "Windows":
            firefox_paths = [
                r"C:\Program Files\Mozilla Firefox\firefox.exe",
                r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe"
            ]
            firefox_found = any(os.path.exists(path) for path in firefox_paths)
            if not firefox_found:
                print("⚠️  Firefox not found. Please install Firefox browser before running the app.")
        else:  # Linux
            firefox_check = subprocess.run(["which", "firefox"], capture_output=True)
            if firefox_check.returncode != 0:
                print("⚠️  Firefox not found. Please install Firefox browser before running the app.")
    except Exception:
        print("⚠️  Could not verify Firefox installation")
    
    return True

def setup_virtual_environment():
    """Create and setup virtual environment"""
    venv_path = Path("venv")
    
    if venv_path.exists():
        response = input("🔄 Virtual environment exists. Recreate? (y/n): ").lower().strip()
        if response in ['y', 'yes']:
            shutil.rmtree(venv_path)
            print("🧹 Removed existing virtual environment")
        elif response in ['n', 'no']:
            print("✅ Using existing virtual environment")
            return True
        else:
            print("Please enter 'y' or 'n'")
            return setup_virtual_environment()
    
    # Create virtual environment
    if not run_command([sys.executable, "-m", "venv", "venv"], "Creating virtual environment"):
        return False
    
    return True

def get_venv_paths():
    """Get paths for virtual environment executables"""
    if platform.system() == "Windows":
        return {
            'python': Path("venv/Scripts/python.exe"),
            'pip': Path("venv/Scripts/pip.exe"),
            'activate': Path("venv/Scripts/activate.bat")
        }
    else:
        return {
            'python': Path("venv/bin/python"),
            'pip': Path("venv/bin/pip"),
            'activate': Path("venv/bin/activate")
        }

def install_dependencies():
    """Install project dependencies"""
    paths = get_venv_paths()
    
    # Upgrade pip first
    if not run_command([str(paths['pip']), "install", "--upgrade", "pip"], "Upgrading pip"):
        return False
    
    # Install requirements
    if not run_command([str(paths['pip']), "install", "-r", "requirements.txt"], "Installing dependencies"):
        return False
    
    return True

def test_application():
    """Test the application (optional)"""
    paths = get_venv_paths()
    
    print("\n🧪 Testing application (optional)...")
    print("Note: This will briefly open GUI windows. You can close them immediately.")
    
    test_choice = input("Run application test? (y/n): ").lower().strip()
    if test_choice not in ['y', 'yes']:
        print("⏭️  Skipping application test")
        return True
    
    print("Testing in 3 seconds... (close any GUI windows that appear)")
    time.sleep(3)
    
    # Run the application with timeout
    try:
        # Use timeout to prevent hanging
        result = subprocess.run([str(paths['python']), "oig_checker.py"], 
                              timeout=30, capture_output=True)
        print("✅ Application test completed")
        return True
    except subprocess.TimeoutExpired:
        print("✅ Application test completed (GUI windows closed)")
        return True
    except Exception as e:
        print(f"⚠️  Application test warning: {e}")
        return True  # Don't fail build for test issues

def build_executable():
    """Build executable using PyInstaller"""
    paths = get_venv_paths()
    
    build_choice = input("\n🔨 Build executable? This may take several minutes (y/n): ").lower().strip()
    if build_choice not in ['y', 'yes']:
        print("⏭️  Skipping executable build")
        return True
    
    # Clean previous builds
    clean_build_files()
    
    # Determine PyInstaller command based on OS
    app_name = "OIG_Checker"
    pyinstaller_cmd = [
        str(paths['python']), "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", app_name,
        "--add-data", f"requirements.txt{os.pathsep}.",
        "oig_checker.py"
    ]
    
    # Add platform-specific options
    if platform.system() == "Darwin":  # macOS
        pyinstaller_cmd.extend(["--target-arch", "universal2"])
    
    if not run_command(pyinstaller_cmd, "Building executable (this may take 5-10 minutes)"):
        return False
    
    # Verify executable was created
    if platform.system() == "Windows":
        exe_path = Path(f"dist/{app_name}.exe")
    else:
        exe_path = Path(f"dist/{app_name}")
    
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024*1024)
        print(f"✅ Executable created: {exe_path.absolute()}")
        print(f"📦 Size: {size_mb:.1f} MB")
        
        # Test executable
        test_exe = input("Test the executable? (y/n): ").lower().strip()
        if test_exe in ['y', 'yes']:
            print("🧪 Testing executable (close any GUI windows)...")
            try:
                subprocess.run([str(exe_path)], timeout=10)
                print("✅ Executable test completed")
            except subprocess.TimeoutExpired:
                print("✅ Executable test completed (GUI windows closed)")
            except Exception as e:
                print(f"⚠️  Executable test warning: {e}")
        
        return True
    else:
        print("❌ Executable not found in dist/ folder")
        return False

def clean_build_files():
    """Clean previous build files"""
    build_dirs = ['build', 'dist', '__pycache__']
    spec_files = list(Path('.').glob('*.spec'))
    
    for dir_name in build_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            shutil.rmtree(dir_path)
            print(f"🧹 Cleaned: {dir_name}/")
    
    for spec_file in spec_files:
        spec_file.unlink()
        print(f"🧹 Cleaned: {spec_file}")

def show_summary():
    """Show completion summary"""
    print("\n" + "="*60)
    print("🎉 Setup Complete!")
    print("="*60)
    
    paths = get_venv_paths()
    
    print("📂 Created files/folders:")
    print(f"  • Virtual environment: venv/")
    if Path("dist").exists():
        exe_name = "OIG_Checker.exe" if platform.system() == "Windows" else "OIG_Checker"
        print(f"  • Executable: dist/{exe_name}")
    if Path("build").exists():
        print(f"  • Build files: build/ (can be deleted)")
    
    print("\n💡 Next steps:")
    if Path("dist").exists():
        print("  • Run the executable directly from dist/ folder")
        print("  • Distribute the executable to other computers")
    
    print("  • For development:")
    if platform.system() == "Windows":
        print(f"    - Activate environment: venv\\Scripts\\activate")
    else:
        print(f"    - Activate environment: source venv/bin/activate")
    print(f"    - Run from source: {paths['python']} oig_checker.py")
    
    print("\n📚 Documentation: See README.md for usage instructions")

def main():
    """Main setup function"""
    print("🚀 OIG Checker - One-Click Setup")
    print("="*50)
    
    # Check if we're in the right directory
    required_files = ['oig_checker.py', 'requirements.txt']
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"  • {file}")
        print("\nPlease run this script from the project directory.")
        return False
    
    # Step 1: Check prerequisites
    if not check_prerequisites():
        print("\n❌ Prerequisites check failed. Please install missing requirements.")
        return False
    
    # Step 2: Setup virtual environment
    if not setup_virtual_environment():
        print("\n❌ Virtual environment setup failed.")
        return False
    
    # Step 3: Install dependencies
    if not install_dependencies():
        print("\n❌ Dependency installation failed.")
        return False
    
    # Step 4: Test application (optional)
    test_application()
    
    # Step 5: Build executable (optional)
    build_executable()
    
    # Step 6: Show summary
    show_summary()
    
    print("\n✨ Setup completed successfully!")
    return True

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            print("\n❌ Setup failed. Check the errors above and try again.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⏹️  Setup cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
    
    input("\nPress Enter to exit...")