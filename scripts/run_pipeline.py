#!/usr/bin/env python3
"""
End-to-End Pipeline Script

This script orchestrates the complete dynamic persona MoE RAG pipeline.
It runs through all phases: input ingestion, entity construction, graph creation,
persona traversal, scoring/pruning, and final Ollama inference.
"""

import sys
import os
import json
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core.moe_orchestrator import MoeOrchestrator
from agents.entity_constructor_agent import EntityConstructorAgent
from storage.persona_store import PersonaStore
from storage.graph_snapshots import GraphSnapshotManager


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration."""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file) if log_file else logging.NullHandler()
        ]
    )


def load_input_data(input_source: str) -> Dict[str, Any]:
    """
    Load input data from various sources.
    
    Args:
        input_source: Path to input file or text content.
        
    Returns:
        Dictionary containing input data.
    """
    input_path = Path(input_source)
    
    if input_path.exists():
        # Load from file
        if input_path.suffix.lower() == '.json':
            with open(input_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        elif input_path.suffix.lower() in ['.txt', '.md']:
            with open(input_path, 'r', encoding='utf-8') as f:
                return {"text": f.read().strip()}
        else:
            raise ValueError(f"Unsupported file format: {input_path.suffix}")
    else:
        # Treat as direct text input
        return {"text": input_source.strip()}


def create_sample_personas(persona_store):
    """
    Create sample personas for testing if none exist.
    
    Args:
        persona_store: The persona store to create personas in.
    """
    sample_personas = [
        {
            "persona_id": "analytical_thinker",
            "name": "Analytical Thinker",
            "description": "A methodical and detail-oriented analyst who focuses on logical reasoning and evidence-based conclusions.",
            "traits": {
                "analytical_rigor": 0.9,
                "evidence_based": 0.8,
                "skepticism": 0.7,
                "objectivity": 0.8,
                "thoroughness": 0.9
            },
            "expertise": ["data_analysis", "research", "problem_solving", "critical_thinking"],
            "activation_cost": 0.3,
            "constraints": {
                "max_context_length": 2000,
                "forbidden_topics": ["unverified_claims", "emotional_manipulation"]
            }
        },
        {
            "persona_id": "creative_innovator",
            "name": "Creative Innovator",
            "description": "A creative and innovative thinker who focuses on novel solutions and out-of-the-box thinking.",
            "traits": {
                "creativity": 0.9,
                "novelty_seeking": 0.8,
                "imagination": 0.9,
                "flexibility": 0.7,
                "risk_taking": 0.6
            },
            "expertise": ["innovation", "design_thinking", "brainstorming", "creative_problem_solving"],
            "activation_cost": 0.4,
            "constraints": {
                "max_context_length": 1500,
                "allowed_domains": ["creative", "innovative", "design"]
            }
        },
        {
            "persona_id": "practical_executor",
            "name": "Practical Executor",
            "description": "A pragmatic and results-oriented executor who focuses on practical solutions and efficient implementation.",
            "traits": {
                "practicality": 0.9,
                "efficiency": 0.8,
                "reliability": 0.9,
                "organization": 0.8,
                "attention_to_detail": 0.7
            },
            "expertise": ["project_management", "implementation", "operations", "process_optimization"],
            "activation_cost": 0.2,
            "constraints": {
                "max_context_length": 1800,
                "forbidden_topics": ["theoretical_only", "unrealistic_solutions"]
            }
        }
    ]
    
    for persona_data in sample_personas:
        success = persona_store.create_persona(persona_data)
        if success:
            print(f"Created sample persona: {persona_data['name']}")
        else:
            print(f"Failed to create sample persona: {persona_data['name']}")


def main():
    """Main pipeline execution function."""
    parser = argparse.ArgumentParser(description="Run the Dynamic Persona MoE RAG Pipeline")
    parser.add_argument("--input", required=True, help="Input text or path to input file")
    parser.add_argument("--config", default="configs", help="Path to configuration directory")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    parser.add_argument("--log-file", help="Path to log file")
    parser.add_argument("--create-sample-personas", action="store_true", help="Create sample personas for testing")
    parser.add_argument("--dry-run", action="store_true", help="Perform a dry run without actual inference")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level, args.log_file)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Dynamic Persona MoE RAG Pipeline")
    logger.info(f"Input: {args.input}")
    logger.info(f"Config: {args.config}")
    
    try:
        # 1. Input ingestion
        logger.info("Phase 1: Input ingestion")
        input_data = load_input_data(args.input)
        input_query = input_data.get("text", str(input_data))
        
        if not input_query:
            logger.error("No input query provided")
            sys.exit(1)
        
        logger.info(f"Loaded input query: {input_query[:100]}...")
        
        # 2. Entity construction
        logger.info("Phase 2: Entity construction")
        entity_agent = EntityConstructorAgent()
        entities = entity_agent.extract_entities(input_query)
        
        logger.info(f"Extracted {len(entities)} entity types: {list(entities.keys())}")
        for entity_type, entity_list in entities.items():
            logger.info(f"  {entity_type}: {entity_list}")
        
        # 3. Initialize persona store and create sample personas if requested
        logger.info("Phase 3: Persona management")
        persona_store = PersonaStore()
        
        if args.create_sample_personas:
            create_sample_personas(persona_store)
        
        # Check if we have active personas
        active_personas = persona_store.get_active_personas()
        if not active_personas:
            logger.warning("No active personas found. Creating sample personas...")
            create_sample_personas(persona_store)
            active_personas = persona_store.get_active_personas()
        
        logger.info(f"Found {len(active_personas)} active personas")
        
        if args.dry_run:
            logger.info("Dry run completed. Exiting before inference phase.")
            return
        
        # 4. Initialize MoE orchestrator
        logger.info("Phase 4: MoE Orchestration")
        orchestrator = MoeOrchestrator(args.config)
        
        # Validate Ollama configuration
        if not orchestrator.ollama_interface.validate_configuration():
            logger.error("Ollama configuration validation failed. Please check your Ollama setup.")
            logger.error("Make sure Ollama is running and the model is available.")
            sys.exit(1)
        
        logger.info("Ollama configuration validated successfully")
        
        # 5. Run inference cycle
        logger.info("Phase 5: Running inference cycle")
        result = orchestrator.run_inference_cycle(input_query, entities)
        
        # 6. Output results
        logger.info("Phase 6: Output results")
        print("\n" + "="*80)
        print("DYNAMIC PERSONA MOE RAG RESULTS")
        print("="*80)
        print(f"Query: {input_query}")
        print(f"Query ID: {result['query_id']}")
        print(f"Timestamp: {result['timestamp']}")
        print("\n" + "-"*80)
        print("EXPANSION RESULTS")
        print("-"*80)
        
        for i, output in enumerate(result['expansion_results'], 1):
            print(f"\n{i}. Persona: {output['persona_id']}")
            print(f"   Output: {output['output'][:200]}...")
        
        print("\n" + "-"*80)
        print("EVALUATION RESULTS")
        print("-"*80)
        
        evaluation = result['evaluation_results']
        if evaluation.get('evaluation_results'):
            for i, eval_result in enumerate(evaluation['evaluation_results'][:3], 1):
                print(f"\n{i}. Persona: {eval_result['persona_id']}")
                print(f"   Overall Score: {eval_result['overall_score']:.3f}")
                print(f"   Relevance: {eval_result['scores']['relevance']:.3f}")
                print(f"   Consistency: {eval_result['scores']['consistency']:.3f}")
                print(f"   Novelty: {eval_result['scores']['novelty']:.3f}")
                print(f"   Grounding: {eval_result['scores']['grounding']:.3f}")
        
        print("\n" + "-"*80)
        print("PRUNING RESULTS")
        print("-"*80)
        
        pruning = result['pruning_results']
        if 'pruned' in pruning:
            print(f"Pruned personas: {pruning['pruned']}")
        if 'promoted' in pruning:
            print(f"Promoted personas: {pruning['promoted']}")
        if 'demoted' in pruning:
            print(f"Demoted personas: {pruning['demoted']}")
        if 'activated' in pruning:
            print(f"Activated personas: {pruning['activated']}")
        
        print("\n" + "-"*80)
        print("FINAL SYNTHESIZED RESPONSE")
        print("-"*80)
        print(result['final_response'])
        
        print("\n" + "="*80)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("="*80)
        
        # 7. Save results
        results_dir = Path("data/results")
        results_dir.mkdir(parents=True, exist_ok=True)
        
        results_file = results_dir / f"results_{result['query_id']}.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Results saved to {results_file}")
        
        # 8. System status
        status = orchestrator.get_system_status()
        logger.info(f"System status: {status}")
        
    except Exception as e:
        logger.error(f"Pipeline failed with error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()