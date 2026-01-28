"""
Mixture-of-Experts Orchestrator

This module orchestrates the mixture-of-experts system by loading active personas
from JSON files, iterating through persona inference cycles, and collecting outputs and scores.
"""

import os
import json
import logging
import time
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import yaml
from jsonschema import validate, ValidationError

from ..personas.persona_store import PersonaStore
from ..graph.graph import DynamicKnowledgeGraph
from ..core.persona_traversal import TraversalFactory
from ..core.ollama_interface import OllamaInterface
from ..evaluation.metrics import MetricsCalculator
from ..storage.graph_snapshots import GraphSnapshotManager
from ..personas.pruning import PersonaPruner


class MoeOrchestrator:
    """
    Orchestrates the mixture-of-experts RAG system.
    """

    def __init__(self, config_path: str = "configs"):
        """
        Initialize the MoE orchestrator.

        Args:
            config_path: Path to configuration directory.
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.logger = self._setup_logging()
        
        # Initialize components
        self.persona_store = PersonaStore()
        self.ollama_interface = OllamaInterface(self.config['ollama'])
        self.metrics_calculator = MetricsCalculator(self.config['thresholds'])
        self.graph_snapshot_manager = GraphSnapshotManager()
        self.persona_pruner = PersonaPruner(self.config['thresholds'])
        
        # Runtime state
        self.active_personas = []
        self.outputs = []
        self.scores = []
        self.current_query_id = None
        self.graph = None
        
        self.logger.info("MoE Orchestrator initialized")

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML files."""
        config = {}
        
        # Load system config
        with open(self.config_path / "system.yaml", 'r') as f:
            config['system'] = yaml.safe_load(f)
        
        # Load thresholds config
        with open(self.config_path / "thresholds.yaml", 'r') as f:
            config['thresholds'] = yaml.safe_load(f)
        
        # Load Ollama config
        with open(self.config_path / "ollama.yaml", 'r') as f:
            config['ollama'] = yaml.safe_load(f)
        
        return config

    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, self.config['system']['log_level']),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def load_active_personas(self) -> List[Dict[str, Any]]:
        """
        Load active personas from JSON files.

        Returns:
            List of active persona dictionaries.
        """
        try:
            self.active_personas = self.persona_store.get_active_personas()
            self.logger.info(f"Loaded {len(self.active_personas)} active personas")
            return self.active_personas
        except Exception as e:
            self.logger.error(f"Failed to load active personas: {e}")
            return []

    def expansion_phase(self, query: str, entities: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Expansion phase: Generate diverse outputs from active personas.

        Args:
            query: The input query.
            entities: Extracted entities from the query.

        Returns:
            List of persona outputs.
        """
        self.logger.info("Starting expansion phase")
        
        if not self.active_personas:
            self.logger.warning("No active personas available")
            return []

        # Create dynamic knowledge graph for this query
        self.graph = DynamicKnowledgeGraph()
        self.current_query_id = f"query_{int(time.time())}"
        self.graph.start_query(self.current_query_id, query)

        # Build graph from entities
        self._build_graph_from_entities(entities)

        # Generate outputs from each persona
        persona_outputs = []
        for persona in self.active_personas:
            try:
                output = self._generate_persona_output(persona, query, entities)
                persona_outputs.append({
                    'persona_id': persona['persona_id'],
                    'output': output,
                    'timestamp': time.time()
                })
            except Exception as e:
                self.logger.error(f"Failed to generate output for persona {persona['persona_id']}: {e}")

        self.outputs = persona_outputs
        self.logger.info(f"Expansion phase completed with {len(persona_outputs)} outputs")
        return persona_outputs

    def _build_graph_from_entities(self, entities: Dict[str, Any]):
        """Build knowledge graph from extracted entities."""
        # Add entity nodes
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                node_data = {
                    'type': entity_type,
                    'value': entity,
                    'relevance_score': 0.8,  # Base relevance
                    'novelty_score': 0.5,
                    'utility_score': 0.6
                }
                self.graph.add_node(f"{entity_type}_{entity}", node_data)

        # Add relationship edges (simplified for now)
        entity_nodes = list(self.graph.nodes.keys())
        for i, node1 in enumerate(entity_nodes):
            for j, node2 in enumerate(entity_nodes[i+1:], i+1):
                edge_data = {
                    'type': 'semantic_relation',
                    'weight': 0.5,
                    'strength': 0.5
                }
                self.graph.add_edge(node1, node2, edge_data)

    def _generate_persona_output(self, persona: Dict[str, Any], query: str, 
                               entities: Dict[str, Any]) -> str:
        """
        Generate output for a specific persona.

        Args:
            persona: The persona configuration.
            query: The input query.
            entities: Extracted entities.

        Returns:
            Generated output string.
        """
        # Get traversal path based on persona
        start_node = None
        end_node = None
        
        if self.graph.nodes:
            start_node = list(self.graph.nodes.values())[0]
            end_node = list(self.graph.nodes.values())[-1]

        if start_node and end_node:
            traversal_path = TraversalFactory.get_traversal_path_with_strategy(
                self.graph, start_node, end_node, persona
            )
            context = self._build_context_from_path(traversal_path, entities)
        else:
            context = self._build_simple_context(entities)

        # Generate prompt with persona lens
        prompt = self._build_persona_prompt(persona, query, context)
        
        # Get response from Ollama
        response = self.ollama_interface.generate_response(prompt)
        
        return response

    def _build_context_from_path(self, path: List[Any], entities: Dict[str, Any]) -> str:
        """Build context string from traversal path."""
        context_parts = []
        
        for node in path:
            if hasattr(node, 'data'):
                node_info = f"{node.data.get('type', 'entity')}: {node.data.get('value', 'unknown')}"
                context_parts.append(node_info)
        
        return " | ".join(context_parts)

    def _build_simple_context(self, entities: Dict[str, Any]) -> str:
        """Build simple context from entities."""
        context_parts = []
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                context_parts.append(f"{entity_type}: {entity}")
        
        return " | ".join(context_parts)

    def _build_persona_prompt(self, persona: Dict[str, Any], query: str, context: str) -> str:
        """Build prompt with persona lens applied."""
        # Build persona system prompt
        traits = persona.get('traits', {})
        system_prompt = f"You are a {persona.get('name', 'specialist')} with the following traits: "
        trait_descriptions = []
        
        for trait_name, trait_value in traits.items():
            trait_descriptions.append(f"{trait_name} ({trait_value:.2f})")
        
        system_prompt += ", ".join(trait_descriptions) + ". "
        system_prompt += persona.get('description', 'You are an expert in your field.')
        
        # Build user prompt with context
        user_prompt = f"Context: {context}\n\nQuery: {query}\n\nPlease provide a response based on the context and your expertise."
        
        return f"{system_prompt}\n\n{user_prompt}"

    def evaluation_phase(self) -> Dict[str, Any]:
        """
        Evaluation phase: Score and rank the generated outputs.

        Returns:
            Evaluation results with scores.
        """
        self.logger.info("Starting evaluation phase")
        
        if not self.outputs:
            self.logger.warning("No outputs to evaluate")
            return {}

        # Calculate scores for each output
        evaluation_results = []
        for output in self.outputs:
            scores = self.metrics_calculator.evaluate_output(
                output['output'], 
                self.current_query_id,
                output['persona_id']
            )
            
            evaluation_results.append({
                'persona_id': output['persona_id'],
                'output': output['output'],
                'scores': scores,
                'overall_score': scores['overall_score']
            })

        # Sort by overall score
        evaluation_results.sort(key=lambda x: x['overall_score'], reverse=True)
        
        self.scores = evaluation_results
        self.logger.info(f"Evaluation phase completed with {len(evaluation_results)} scored outputs")
        
        return {
            'evaluation_results': evaluation_results,
            'top_performer': evaluation_results[0] if evaluation_results else None
        }

    def pruning_phase(self) -> Dict[str, Any]:
        """
        Pruning phase: Remove underperforming personas and promote high performers.

        Returns:
            Pruning results summary.
        """
        self.logger.info("Starting pruning phase")
        
        if not self.scores:
            self.logger.warning("No scores available for pruning")
            return {}

        # Update persona performance
        for score_data in self.scores:
            persona_id = score_data['persona_id']
            overall_score = score_data['overall_score']
            
            # Update persona performance
            self.persona_store.update_persona_performance(persona_id, overall_score)

        # Perform pruning and promotion
        pruning_results = self.persona_pruner.prune_and_promote(self.persona_store)
        
        # Save graph snapshot
        if self.graph:
            self.graph_snapshot_manager.save_snapshot(
                self.graph, 
                self.current_query_id, 
                self.scores
            )

        self.logger.info("Pruning phase completed")
        return pruning_results

    def run_inference_cycle(self, input_query: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run a complete inference cycle for a given input query.

        Args:
            input_query: The input query to process.
            entities: Extracted entities from the query.

        Returns:
            Final synthesized output and evaluation results.
        """
        self.logger.info(f"Starting inference cycle for query: {input_query[:50]}...")
        
        # Load active personas
        self.load_active_personas()
        
        # Expansion phase
        expansion_results = self.expansion_phase(input_query, entities)
        
        # Evaluation phase
        evaluation_results = self.evaluation_phase()
        
        # Pruning phase
        pruning_results = self.pruning_phase()
        
        # Synthesize final response
        final_response = self._synthesize_final_response()
        
        # Cleanup
        if self.graph:
            self.graph.end_query()
            self.graph = None

        result = {
            'query': input_query,
            'query_id': self.current_query_id,
            'expansion_results': expansion_results,
            'evaluation_results': evaluation_results,
            'pruning_results': pruning_results,
            'final_response': final_response,
            'timestamp': time.time()
        }
        
        self.logger.info("Inference cycle completed")
        return result

    def _synthesize_final_response(self) -> str:
        """Synthesize final response from top performers."""
        if not self.scores:
            return "No responses generated."
        
        # Get top 3 performers
        top_performers = self.scores[:3]
        
        # Build synthesis prompt
        synthesis_prompt = "Synthesize the following responses into a coherent answer:\n\n"
        for i, result in enumerate(top_performers, 1):
            synthesis_prompt += f"Response {i} (Score: {result['overall_score']:.3f}):\n"
            synthesis_prompt += f"{result['output']}\n\n"
        
        synthesis_prompt += "Please provide a synthesized response that combines the best aspects of these answers."
        
        # Generate synthesized response
        final_response = self.ollama_interface.generate_response(synthesis_prompt)
        
        return final_response

    def collect_outputs_and_scores(self) -> Dict[str, Any]:
        """
        Collect outputs and scores from the current inference cycle.

        Returns:
            Dictionary containing outputs and scores.
        """
        return {
            'outputs': self.outputs,
            'scores': self.scores,
            'query_id': self.current_query_id
        }

    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'active_personas_count': len(self.active_personas),
            'current_query_id': self.current_query_id,
            'graph_active': self.graph is not None and self.graph._is_active if self.graph else False,
            'outputs_generated': len(self.outputs),
            'scores_calculated': len(self.scores),
            'config_loaded': bool(self.config)
        }