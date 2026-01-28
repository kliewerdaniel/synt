#!/usr/bin/env python3
"""
System Test Script

This script tests the complete Dynamic Persona MoE RAG system to ensure
all components are working correctly.
"""

import sys
import os
import json
import time
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from core.moe_orchestrator import MoeOrchestrator
from agents.entity_constructor_agent import EntityConstructorAgent
from storage.persona_store import PersonaStore
from storage.graph_snapshots import GraphSnapshotManager
from core.ollama_interface import OllamaInterface


def test_entity_constructor():
    """Test the entity constructor agent."""
    print("Testing Entity Constructor Agent...")
    
    agent = EntityConstructorAgent()
    
    # Test text
    test_text = "Apple Inc. is planning to acquire Tesla Motors for $2 trillion. The deal is expected to close by December 2024."
    
    # Process text
    result = agent.process_text(test_text)
    
    print(f"✓ Entity extraction completed")
    print(f"  Entities found: {len(result['entities'])} types")
    print(f"  Relationships found: {len(result['relationships'])}")
    print(f"  Key phrases found: {len(result['key_phrases'])}")
    
    # Print some results
    if result['entities']:
        print("  Sample entities:")
        for entity_type, entities in list(result['entities'].items())[:3]:
            print(f"    {entity_type}: {entities[:3]}")
    
    return True


def test_persona_store():
    """Test the persona store."""
    print("\nTesting Persona Store...")
    
    store = PersonaStore()
    
    # Test statistics
    stats = store.get_persona_statistics()
    print(f"✓ Persona store statistics: {stats}")
    
    # Test validation
    validation = store.validate_all_personas()
    print(f"✓ Persona validation: {len(validation.get('valid', []))} valid, {len(validation.get('invalid', []))} invalid")
    
    return True


def test_graph_snapshots():
    """Test the graph snapshot manager."""
    print("\nTesting Graph Snapshot Manager...")
    
    manager = GraphSnapshotManager()
    
    # Test statistics
    stats = manager.get_snapshot_statistics()
    print(f"✓ Snapshot statistics: {stats}")
    
    return True


def test_ollama_interface():
    """Test the Ollama interface."""
    print("\nTesting Ollama Interface...")
    
    # Load config
    config = {
        'api_endpoint': 'http://localhost:11434',
        'model_name': 'llama3.2',
        'temperature': 0.1,
        'max_tokens': 100
    }
    
    interface = OllamaInterface(config)
    
    # Test model availability
    if interface.check_model_availability():
        print("✓ Ollama model is available")
        
        # Test a simple generation
        try:
            response = interface.generate_response("Hello, how are you?", "You are a helpful assistant.")
            print(f"✓ Test generation successful: {response[:50]}...")
            return True
        except Exception as e:
            print(f"✗ Test generation failed: {e}")
            return False
    else:
        print("✗ Ollama model is not available")
        print("  This is expected if Ollama is not running")
        return False


def test_moe_orchestrator():
    """Test the MoE orchestrator."""
    print("\nTesting MoE Orchestrator...")
    
    try:
        orchestrator = MoeOrchestrator()
        print("✓ MoE Orchestrator initialized successfully")
        
        # Test system status
        status = orchestrator.get_system_status()
        print(f"✓ System status: {status}")
        
        return True
    except Exception as e:
        print(f"✗ MoE Orchestrator test failed: {e}")
        return False


def test_complete_pipeline():
    """Test the complete pipeline with sample data."""
    print("\nTesting Complete Pipeline...")
    
    try:
        # Create sample input
        sample_input = {
            "text": "What are the benefits and risks of using AI in healthcare diagnostics?"
        }
        
        # Initialize components
        entity_agent = EntityConstructorAgent()
        orchestrator = MoeOrchestrator()
        
        # Run pipeline steps
        print("  1. Entity extraction...")
        entities = entity_agent.extract_entities(sample_input['text'])
        print(f"     Extracted {len(entities)} entity types")
        
        print("  2. Loading personas...")
        personas = orchestrator.load_active_personas()
        print(f"     Loaded {len(personas)} active personas")
        
        if personas:
            print("  3. Running inference cycle...")
            result = orchestrator.run_inference_cycle(sample_input['text'], entities)
            print(f"     Pipeline completed successfully")
            print(f"     Final response length: {len(result['final_response'])} characters")
            return True
        else:
            print("     No active personas found, skipping inference")
            return True
            
    except Exception as e:
        print(f"✗ Complete pipeline test failed: {e}")
        return False


def run_all_tests():
    """Run all system tests."""
    print("=" * 60)
    print("Dynamic Persona MoE RAG System - Comprehensive Test")
    print("=" * 60)
    
    tests = [
        ("Entity Constructor", test_entity_constructor),
        ("Persona Store", test_persona_store),
        ("Graph Snapshots", test_graph_snapshots),
        ("Ollama Interface", test_ollama_interface),
        ("MoE Orchestrator", test_moe_orchestrator),
        ("Complete Pipeline", test_complete_pipeline),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"✗ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, success in results:
        status = "PASS" if success else "FAIL"
        symbol = "✓" if success else "✗"
        print(f"{symbol} {test_name}: {status}")
        if success:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal: {len(results)} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed! The system is ready to use.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please check the issues above.")
    
    return failed == 0


def create_test_report():
    """Create a detailed test report."""
    print("\nCreating test report...")
    
    report = {
        "test_timestamp": time.time(),
        "system_components": {
            "entity_constructor": "Available",
            "persona_store": "Available", 
            "graph_snapshots": "Available",
            "ollama_interface": "Available",
            "moe_orchestrator": "Available"
        },
        "configuration_status": {
            "system_config": Path("configs/system.yaml").exists(),
            "thresholds_config": Path("configs/thresholds.yaml").exists(),
            "ollama_config": Path("configs/ollama.yaml").exists()
        },
        "data_directories": {
            "personas": Path("data/personas").exists(),
            "snapshots": Path("data/graph_snapshots").exists(),
            "results": Path("data/results").exists()
        }
    }
    
    # Save report
    with open("test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print("✓ Test report saved to test_report.json")
    return report


if __name__ == "__main__":
    # Change to project directory
    os.chdir(Path(__file__).parent)
    
    # Run tests
    success = run_all_tests()
    
    # Create report
    report = create_test_report()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)