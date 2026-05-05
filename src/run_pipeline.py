"""
Main Pipeline Orchestrator - Runs all steps in sequence
"""

import os
import sys
import json
import time
import importlib.util
from datetime import datetime

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv is not None:
    current_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(current_dir)
    load_dotenv(os.path.join(project_root, ".env"))
    load_dotenv(os.path.join(current_dir, ".env"))

def setup_environment():
    """Setup and verify environment"""
    print("=" * 80)
    print("GRAPHRAG PIPELINE - ENVIRONMENT SETUP")
    print("=" * 80)
    
    # Check for required packages
    required_packages = {
        'openai': 'OpenAI API client',
        'requests': 'HTTP library',
        'beautifulsoup4': 'Web scraping',
        'networkx': 'Graph visualization',
        'pandas': 'Data processing',
        'numpy': 'Numerical computing',
    }
    
    missing_packages = []
    for package, description in required_packages.items():
        try:
            __import__(package.replace('-', '_'))
            print(f"✓ {package}: {description}")
        except ImportError:
            print(f"✗ {package}: {description} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠ Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install " + " ".join(missing_packages))
        return False
    
    # Check for OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("\n⚠ OPENAI_API_KEY not set. Please set your OpenAI API key:")
        print("   set OPENAI_API_KEY=your_api_key")
        return False
    
    print("\n✓ Environment is ready!")
    return True

def run_step(step_num: int, step_name: str, module_name: str):
    """Run a single pipeline step"""
    print(f"\n{'=' * 80}")
    print(f"STEP {step_num}: {step_name}")
    print(f"{'=' * 80}\n")
    
    try:
        module_path = os.path.join(os.path.dirname(__file__), f"{module_name}.py")
        spec = importlib.util.spec_from_file_location(f"pipeline_step_{step_num}", module_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Unable to load module from {module_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.main()
        print(f"\n✓ STEP {step_num} completed successfully!")
        return True, result
    except Exception as e:
        print(f"\n✗ STEP {step_num} failed: {e}")
        import traceback
        traceback.print_exc()
        return False, None

def run_full_pipeline():
    """Run the complete GraphRAG pipeline"""
    
    start_time = time.time()
    
    # Welcome
    print("\n" + "=" * 80)
    print("GRAPHRAG SYSTEM - TECH COMPANY CORPUS")
    print("Building a Knowledge Graph RAG System")
    print("=" * 80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Setup environment
    if not setup_environment():
        print("\n✗ Environment setup failed. Please install required packages.")
        return False
    
    pipeline_steps = [
        (1, "SCRAPE TECH COMPANY DATA", "1_scrape_data"),
        (2, "EXTRACT ENTITIES AND RELATIONS", "2_extract_entities"),
        (3, "BUILD NEO4J KNOWLEDGE GRAPH", "3_build_graph"),
        (4, "INITIALIZE RAG SYSTEMS", "4_rag_systems"),
        (5, "RUN BENCHMARK COMPARISON", "5_benchmark_comparison"),
    ]
    
    results_summary = {
        'pipeline_started': datetime.now().isoformat(),
        'steps': {},
        'overall_status': 'success'
    }
    
    # Run each step
    for step_num, step_name, module_name in pipeline_steps:
        success, result = run_step(step_num, step_name, module_name)
        
        results_summary['steps'][f'step_{step_num}'] = {
            'name': step_name,
            'status': 'success' if success else 'failed',
            'timestamp': datetime.now().isoformat()
        }
        
        if not success:
            results_summary['overall_status'] = 'failed'
            print(f"\n⚠ Pipeline stopped at step {step_num}")
            break
    
    # Generate summary
    elapsed_time = time.time() - start_time
    results_summary['pipeline_completed'] = datetime.now().isoformat()
    results_summary['total_time_seconds'] = elapsed_time
    
    print("\n" + "=" * 80)
    print("PIPELINE EXECUTION SUMMARY")
    print("=" * 80)
    print(f"Status: {results_summary['overall_status'].upper()}")
    print(f"Total Time: {elapsed_time / 60:.2f} minutes")
    print(f"\nCompleted Steps:")
    
    for step_key, step_info in results_summary['steps'].items():
        status_icon = "✓" if step_info['status'] == 'success' else "✗"
        print(f"  {status_icon} {step_info['name']}: {step_info['status']}")
    
    # Save summary
    os.makedirs('results', exist_ok=True)
    summary_path = 'results/pipeline_summary.json'
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(results_summary, f, indent=2)
    
    print(f"\n✓ Summary saved to {summary_path}")
    print("=" * 80)
    
    return results_summary['overall_status'] == 'success'

if __name__ == "__main__":
    success = run_full_pipeline()
    sys.exit(0 if success else 1)
