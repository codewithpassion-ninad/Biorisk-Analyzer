"""
Setup and Test Script
Installs dependencies and runs comprehensive tests
"""

import subprocess
import sys
import os
from pathlib import Path

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 80)
    print(text)
    print("=" * 80 + "\n")

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"→ {description}...")
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"✓ {description} completed successfully")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main setup and test workflow"""
    print_header("CLINICAL SAFETY PLATFORM - SETUP & TEST")
    
    # Get project root
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    print(f"Project root: {project_root}")
    print(f"Python version: {sys.version}")
    
    # Step 1: Check if virtual environment exists
    print_header("Step 1: Virtual Environment Check")
    venv_path = project_root / "venv"
    
    if not venv_path.exists():
        print("Virtual environment not found. Creating one...")
        if not run_command(f"{sys.executable} -m venv venv", "Create virtual environment"):
            print("Please create a virtual environment manually:")
            print("  python -m venv venv")
            print("  venv\\Scripts\\activate  (Windows)")
            print("  source venv/bin/activate  (Linux/Mac)")
            return False
    else:
        print("✓ Virtual environment found")
    
    # Step 2: Upgrade pip
    print_header("Step 2: Upgrade pip")
    pip_cmd = "venv\\Scripts\\pip" if sys.platform == "win32" else "venv/bin/pip"
    run_command(f"{pip_cmd} install --upgrade pip", "Upgrade pip")
    
    # Step 3: Install dependencies
    print_header("Step 3: Install Dependencies")
    print("This may take several minutes...")
    
    if not run_command(f"{pip_cmd} install -r requirements.txt", "Install requirements"):
        print("\n⚠ Some packages may have failed to install")
        print("Common issues:")
        print("  - RDKit: May require conda (conda install -c conda-forge rdkit)")
        print("  - PyTorch: May need specific version for your system")
        print("  - Neo4j: Requires Neo4j database to be installed separately")
        print("\nContinuing with tests...")
    
    # Step 4: Create necessary directories
    print_header("Step 4: Create Directory Structure")
    directories = [
        "data/raw/toxicity",
        "data/raw/adr",
        "data/raw/ddi",
        "data/raw/knowledge",
        "data/raw/pubchem",
        "data/raw/chembl",
        "data/raw/faers",
        "data/processed",
        "data/knowledge_graph",
        "data/embeddings",
        "data/test/raw",
        "data/test/processed",
        "logs",
        "models/cache"
    ]
    
    for directory in directories:
        dir_path = project_root / directory
        dir_path.mkdir(parents=True, exist_ok=True)
    
    print("✓ All directories created")
    
    # Step 5: Create .env file if it doesn't exist
    print_header("Step 5: Environment Configuration")
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    
    if not env_file.exists() and env_example.exists():
        print("Creating .env file from .env.example...")
        with open(env_example, 'r') as f:
            content = f.read()
        with open(env_file, 'w') as f:
            f.write(content)
        print("✓ .env file created")
        print("⚠ Please update .env with your actual credentials")
    elif env_file.exists():
        print("✓ .env file already exists")
    else:
        print("⚠ No .env.example found")
    
    # Step 6: Run tests
    print_header("Step 6: Run Tests")
    python_cmd = "venv\\Scripts\\python" if sys.platform == "win32" else "venv/bin/python"
    
    test_script = project_root / "scripts" / "test_data_pipeline.py"
    if test_script.exists():
        print("Running data pipeline tests...")
        run_command(f"{python_cmd} {test_script}", "Run tests")
    else:
        print("⚠ Test script not found")
    
    # Final summary
    print_header("SETUP COMPLETE")
    print("Next steps:")
    print("1. Activate virtual environment:")
    print("   Windows: venv\\Scripts\\activate")
    print("   Linux/Mac: source venv/bin/activate")
    print("\n2. Update .env file with your credentials")
    print("\n3. Install Neo4j (for knowledge graph):")
    print("   https://neo4j.com/download/")
    print("\n4. Run data ingestion:")
    print("   python src/data_pipeline/data_ingestion.py")
    print("\n5. Run data cleaning:")
    print("   python src/data_pipeline/data_cleaning.py")
    print("\n6. Build knowledge graph:")
    print("   python src/knowledge_graph/graph_builder.py")
    print("\n" + "=" * 80)

if __name__ == "__main__":
    main()

# Made with Bob
