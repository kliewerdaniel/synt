#!/usr/bin/env python3
"""
Setup script for Dynamic Persona MoE RAG System

This script sets up the environment, installs dependencies, and initializes
the system structure.
"""

import os
import sys
import subprocess
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors."""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed:")
        print(f"  Error: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"✗ Python 3.8+ is required, but found {version.major}.{version.minor}")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro} is compatible")
    return True


def install_dependencies():
    """Install required Python dependencies."""
    print("Installing Python dependencies...")
    
    # Check if pip is available
    if not run_command("pip --version", "Checking pip availability"):
        return False
    
    # Install dependencies from requirements.txt
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        return False
    
    return True


def setup_directories():
    """Create necessary directories."""
    directories = [
        "data/personas/active",
        "data/personas/stable", 
        "data/personas/experimental",
        "data/personas/pruned",
        "data/graph_snapshots",
        "data/results",
        "logs"
    ]
    
    print("Setting up directory structure...")
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    return True


def validate_configuration():
    """Validate configuration files."""
    print("Validating configuration files...")
    
    config_files = [
        "configs/system.yaml",
        "configs/thresholds.yaml", 
        "configs/ollama.yaml"
    ]
    
    for config_file in config_files:
        if Path(config_file).exists():
            print(f"✓ Found configuration file: {config_file}")
        else:
            print(f"✗ Missing configuration file: {config_file}")
            return False
    
    return True


def check_ollama():
    """Check if Ollama is available."""
    print("Checking Ollama availability...")
    
    # Check if Ollama is running
    if run_command("curl -s http://localhost:11434/api/tags", "Checking Ollama API"):
        print("✓ Ollama is running and accessible")
        return True
    else:
        print("✗ Ollama is not running or not accessible")
        print("  Please install and start Ollama: https://ollama.com/")
        print("  Then pull a model: ollama pull llama3.2")
        return False


def create_sample_data():
    """Create sample data for testing."""
    print("Creating sample data...")
    
    # Create a sample input file
    sample_input = {
        "text": "Analyze the impact of artificial intelligence on modern healthcare systems, focusing on diagnostic accuracy, patient outcomes, and ethical considerations."
    }
    
    with open("data/sample_input.json", "w") as f:
        import json
        json.dump(sample_input, f, indent=2)
    
    print("✓ Created sample input file: data/sample_input.json")
    return True


def main():
    """Main setup function."""
    print("=" * 60)
    print("Dynamic Persona MoE RAG System Setup")
    print("=" * 60)
    
    # Change to the project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    print(f"Working directory: {project_dir}")
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("\nSetup failed during dependency installation.")
        sys.exit(1)
    
    # Setup directories
    if not setup_directories():
        print("\nSetup failed during directory creation.")
        sys.exit(1)
    
    # Validate configuration
    if not validate_configuration():
        print("\nSetup failed due to missing configuration files.")
        sys.exit(1)
    
    # Check Ollama
    if not check_ollama():
        print("\nWarning: Ollama is not available. The system will run in dry-run mode.")
    
    # Create sample data
    if not create_sample_data():
        print("\nSetup failed during sample data creation.")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Setup completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Start Ollama if not already running: ollama serve")
    print("2. Pull a model: ollama pull llama3.2")
    print("3. Test the system: python scripts/run_pipeline.py --input data/sample_input.json --create-sample-personas")
    print("\nFor more options, run: python scripts/run_pipeline.py --help")


if __name__ == "__main__":
    main()