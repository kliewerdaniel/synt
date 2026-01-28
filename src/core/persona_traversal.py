"""
Persona Traversal Interface

This module defines the abstract interface for persona traversal and provides
concrete implementations for different traversal strategies.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
from ..graph.graph import DynamicKnowledgeGraph
from ..graph.node import Node
from ..graph.edge import Edge


class PersonaTraversalInterface(ABC):
    """
    Abstract base class defining the interface for persona traversal.
    """

    @abstractmethod
    def evaluate_node_relevance(self, persona: Dict[str, Any], node: Node) -> float:
        """
        Evaluate how relevant a graph node is to a given persona.

        Args:
            persona: Dictionary containing persona traits and attributes.
            node: The node to evaluate.

        Returns:
            float: Relevance score between 0 and 1.
        """
        pass

    @abstractmethod
    def decide_traversal(self, current_node: Node, available_nodes: List[Node], 
                        persona: Dict[str, Any]) -> List[Node]:
        """
        Decide which nodes to traverse to next based on persona evaluation.

        Args:
            current_node: The current node in the traversal.
            available_nodes: List of available nodes to traverse to.
            persona: The persona making the traversal decision.

        Returns:
            list: Nodes to traverse to next.
        """
        pass

    @abstractmethod
    def get_traversal_path(self, graph: DynamicKnowledgeGraph, start_node: Node, 
                          end_node: Node, persona: Dict[str, Any]) -> List[Node]:
        """
        Get the traversal path from start to end node based on persona preferences.

        Args:
            graph: The knowledge graph to traverse.
            start_node: Starting node.
            end_node: Target node.
            persona: The persona guiding the traversal.

        Returns:
            list: Ordered list of nodes in the traversal path.
        """
        pass


class AnalyticalTraversal(PersonaTraversalInterface):
    """
    Analytical traversal strategy - focuses on logical connections and evidence.
    """

    def evaluate_node_relevance(self, persona: Dict[str, Any], node: Node) -> float:
        """
        Evaluate node relevance based on analytical traits.
        """
        analytical_rigor = persona.get('traits', {}).get('analytical_rigor', 0.5)
        evidence_weight = persona.get('traits', {}).get('evidence_based', 0.5)
        
        # Base relevance from node metadata
        node_relevance = node.data.get('relevance_score', 0.5)
        
        # Apply persona weighting
        weighted_relevance = (
            node_relevance * analytical_rigor * 0.6 +
            evidence_weight * 0.4
        )
        
        return min(max(weighted_relevance, 0.0), 1.0)

    def decide_traversal(self, current_node: Node, available_nodes: List[Node], 
                        persona: Dict[str, Any]) -> List[Node]:
        """
        Choose nodes based on analytical criteria.
        """
        # Evaluate all available nodes
        node_scores = []
        for node in available_nodes:
            score = self.evaluate_node_relevance(persona, node)
            node_scores.append((node, score))
        
        # Sort by score and return top candidates
        node_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return nodes above threshold or all if none qualify
        threshold = persona.get('traits', {}).get('analytical_rigor', 0.5)
        selected_nodes = [node for node, score in node_scores if score >= threshold]
        
        return selected_nodes if selected_nodes else [node for node, _ in node_scores[:3]]

    def get_traversal_path(self, graph: DynamicKnowledgeGraph, start_node: Node, 
                          end_node: Node, persona: Dict[str, Any]) -> List[Node]:
        """
        Find optimal path using analytical criteria.
        """
        # Use NetworkX shortest path with custom weights
        try:
            path = graph.graph.shortest_path(
                start_node.node_id, 
                end_node.node_id,
                weight=lambda u, v, d: self._calculate_edge_weight(u, v, d, persona)
            )
            return [graph.get_node(node_id) for node_id in path if graph.get_node(node_id)]
        except:
            # Fallback to simple path if weighted path fails
            try:
                path = graph.graph.shortest_path(start_node.node_id, end_node.node_id)
                return [graph.get_node(node_id) for node_id in path if graph.get_node(node_id)]
            except:
                return [start_node, end_node]

    def _calculate_edge_weight(self, source: str, target: str, edge_data: Dict[str, Any], 
                              persona: Dict[str, Any]) -> float:
        """
        Calculate edge weight based on persona preferences.
        """
        base_weight = edge_data.get('weight', 1.0)
        analytical_bias = persona.get('traits', {}).get('analytical_rigor', 0.5)
        
        # Lower weight for more analytical connections
        return base_weight * (1.0 - analytical_bias * 0.5)


class CreativeTraversal(PersonaTraversalInterface):
    """
    Creative traversal strategy - focuses on novel connections and lateral thinking.
    """

    def evaluate_node_relevance(self, persona: Dict[str, Any], node: Node) -> float:
        """
        Evaluate node relevance based on creative traits.
        """
        creativity = persona.get('traits', {}).get('creativity', 0.5)
        novelty_preference = persona.get('traits', {}).get('novelty_seeking', 0.5)
        
        # Base relevance with novelty bonus
        base_relevance = node.data.get('relevance_score', 0.5)
        novelty_bonus = node.data.get('novelty_score', 0.0)
        
        weighted_relevance = (
            base_relevance * creativity * 0.4 +
            novelty_bonus * novelty_preference * 0.6
        )
        
        return min(max(weighted_relevance, 0.0), 1.0)

    def decide_traversal(self, current_node: Node, available_nodes: List[Node], 
                        persona: Dict[str, Any]) -> List[Node]:
        """
        Choose nodes based on creative and novel connections.
        """
        node_scores = []
        for node in available_nodes:
            score = self.evaluate_node_relevance(persona, node)
            # Add randomness for creative exploration
            import random
            creative_boost = random.uniform(0, 0.3) * persona.get('traits', {}).get('creativity', 0.5)
            node_scores.append((node, score + creative_boost))
        
        # Sort by score and return candidates
        node_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return more candidates for creative exploration
        return [node for node, score in node_scores[:5]]


class PragmaticTraversal(PersonaTraversalInterface):
    """
    Pragmatic traversal strategy - focuses on efficiency and practical outcomes.
    """

    def evaluate_node_relevance(self, persona: Dict[str, Any], node: Node) -> float:
        """
        Evaluate node relevance based on pragmatic traits.
        """
        practicality = persona.get('traits', {}).get('practicality', 0.5)
        efficiency = persona.get('traits', {}).get('efficiency', 0.5)
        
        # Focus on nodes with high utility scores
        utility_score = node.data.get('utility_score', 0.5)
        
        weighted_relevance = (
            utility_score * practicality * 0.7 +
            efficiency * 0.3
        )
        
        return min(max(weighted_relevance, 0.0), 1.0)

    def decide_traversal(self, current_node: Node, available_nodes: List[Node], 
                        persona: Dict[str, Any]) -> List[Node]:
        """
        Choose the most efficient and practical nodes.
        """
        node_scores = []
        for node in available_nodes:
            score = self.evaluate_node_relevance(persona, node)
            # Add distance penalty for efficiency
            distance_penalty = self._calculate_distance_penalty(current_node, node)
            node_scores.append((node, score - distance_penalty))
        
        # Sort by score and return most efficient options
        node_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return only the top efficient options
        return [node for node, score in node_scores[:2]]


class TraversalFactory:
    """
    Factory for creating traversal strategies based on persona traits.
    """

    @staticmethod
    def create_traversal_strategy(persona: Dict[str, Any]) -> PersonaTraversalInterface:
        """
        Create the appropriate traversal strategy based on persona traits.

        Args:
            persona: The persona to create a strategy for.

        Returns:
            PersonaTraversalInterface: The appropriate traversal strategy.
        """
        traits = persona.get('traits', {})
        
        # Determine dominant trait
        analytical_score = traits.get('analytical_rigor', 0.0)
        creative_score = traits.get('creativity', 0.0)
        pragmatic_score = traits.get('practicality', 0.0)
        
        max_score = max(analytical_score, creative_score, pragmatic_score)
        
        if max_score == analytical_score:
            return AnalyticalTraversal()
        elif max_score == creative_score:
            return CreativeTraversal()
        else:
            return PragmaticTraversal()

    @staticmethod
    def get_traversal_path_with_strategy(graph: DynamicKnowledgeGraph, start_node: Node, 
                                       end_node: Node, persona: Dict[str, Any]) -> List[Node]:
        """
        Get traversal path using the appropriate strategy for the persona.

        Args:
            graph: The knowledge graph to traverse.
            start_node: Starting node.
            end_node: Target node.
            persona: The persona guiding the traversal.

        Returns:
            list: Ordered list of nodes in the traversal path.
        """
        strategy = TraversalFactory.create_traversal_strategy(persona)
        return strategy.get_traversal_path(graph, start_node, end_node, persona)