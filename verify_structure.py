#!/usr/bin/env python3
"""Verify project structure before deployment."""
import os
import sys

def verify_structure():
    """Verify all required packages and files exist."""
    errors = []
    
    # Required directories
    required_dirs = ['core', 'telegram', 'scanner', 'trader']
    for dir_name in required_dirs:
        if not os.path.isdir(dir_name):
            errors.append(f"❌ Directory missing: {dir_name}/")
        elif not os.path.isfile(f"{dir_name}/__init__.py"):
            errors.append(f"❌ Missing __init__.py in {dir_name}/")
        else:
            print(f"✅ {dir_name}/ package verified")
    
    # Required files
    required_files = ['main.py', 'config.py', 'requirements.txt']
    for file_name in required_files:
        if not os.path.isfile(file_name):
            errors.append(f"❌ File missing: {file_name}")
        else:
            print(f"✅ {file_name} verified")
    
    # Test imports
    try:
        import core
        import core.errors
        import telegram
        import scanner
        import trader
        print("✅ All package imports successful")
    except ImportError as e:
        errors.append(f"❌ Import error: {e}")
    
    if errors:
        print("\n❌ Structure verification failed:")
        for error in errors:
            print(f"  {error}")
        sys.exit(1)
    else:
        print("\n✅ All structure checks passed!")
        return True

if __name__ == "__main__":
    verify_structure()

