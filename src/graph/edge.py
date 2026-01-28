"""
Graph Edge

This module defines the Edge class for the dynamic knowledge graph.
Edges are created on-demand to connect nodes during query processing.
"""

from typing import Dict, Any, Optional
from datetime import datetime


class Edge:
    """
    Represents an edge in the dynamic knowledge graph.
    
    Edges encapsulate relationships between entities and provide metadata
    about the connection strength, type, and other relationship properties.
    """

    def __init__(self, source_node, target_node, data: Dict[str, Any] = None):
        """
        Initialize a graph edge.

        Args:
            source_node: The source node of the edge.
            target_node: The target node of the edge.
            data: Associated data for the edge.
        """
        self.source = source_node
        self.target = target_node
        self.data = data or {}
        
        # Set default edge properties
        if 'weight' not in self.data:
            self.data['weight'] = 1.0
        if 'relationship_type' not in self.data:
            self.data['relationship_type'] = 'generic'
        if 'direction' not in self.data:
            self.data['direction'] = 'directed'
        
        self.data['created_at'] = datetime.utcnow().isoformat() + 'Z'

    def get_weight(self) -> float:
        """
        Get the weight or strength of the edge.

        Returns:
            float: Edge weight between 0 and 1.
        """
        return self.data.get('weight', 1.0)

    def set_weight(self, weight: float) -> None:
        """
        Set the weight of the edge.

        Args:
            weight: New weight value (should be between 0 and 1).
        """
        self.data['weight'] = max(0.0, min(1.0, weight))
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def get_relationship_type(self) -> str:
        """
        Get the semantic type of the relationship.

        Returns:
            str: Relationship type.
        """
        return self.data.get('relationship_type', 'generic')

    def set_relationship_type(self, relationship_type: str) -> None:
        """
        Set the semantic type of the relationship.

        Args:
            relationship_type: New relationship type.
        """
        self.data['relationship_type'] = relationship_type
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def is_directed(self) -> bool:
        """
        Check if the edge is directed.

        Returns:
            bool: True if directed, False if undirected.
        """
        direction = self.data.get('direction', 'directed')
        return direction.lower() == 'directed'

    def get_direction(self) -> str:
        """
        Get the direction type of the edge.

        Returns:
            str: Direction type ('directed', 'undirected', 'bidirectional').
        """
        return self.data.get('direction', 'directed')

    def set_direction(self, direction: str) -> None:
        """
        Set the direction type of the edge.

        Args:
            direction: New direction type.
        """
        valid_directions = ['directed', 'undirected', 'bidirectional']
        if direction.lower() not in valid_directions:
            raise ValueError(f"Invalid direction: {direction}. Must be one of {valid_directions}")
        
        self.data['direction'] = direction.lower()
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def update_data(self, new_data: Dict[str, Any]) -> None:
        """
        Update the edge's data by merging with new data.

        Args:
            new_data: New data to merge with existing data.
        """
        if new_data:
            self.data.update(new_data)
            self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def get_data(self) -> Dict[str, Any]:
        """
        Get the complete data dictionary for this edge.

        Returns:
            Dict: Edge data.
        """
        return self.data.copy()

    def get_property(self, key: str, default: Any = None) -> Any:
        """
        Get a specific property from the edge's data.

        Args:
            key: Property key.
            default: Default value if key doesn't exist.

        Returns:
            Property value or default.
        """
        return self.data.get(key, default)

    def set_property(self, key: str, value: Any) -> None:
        """
        Set a specific property in the edge's data.

        Args:
            key: Property key.
            value: Property value.
        """
        self.data[key] = value
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def remove_property(self, key: str) -> Any:
        """
        Remove a property from the edge's data.

        Args:
            key: Property key to remove.

        Returns:
            Removed value or None if key didn't exist.
        """
        if key in self.data:
            value = self.data.pop(key)
            self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'
            return value
        return None

    def get_confidence(self) -> float:
        """
        Get the confidence score of this relationship.

        Returns:
            float: Confidence score between 0 and 1.
        """
        return self.data.get('confidence', 1.0)

    def set_confidence(self, confidence: float) -> None:
        """
        Set the confidence score of this relationship.

        Args:
            confidence: New confidence score (should be between 0 and 1).
        """
        self.data['confidence'] = max(0.0, min(1.0, confidence))
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def get_timestamp(self) -> str:
        """
        Get the creation timestamp of this edge.

        Returns:
            str: ISO format timestamp.
        """
        return self.data.get('created_at', '')

    def get_last_updated(self) -> str:
        """
        Get the last update timestamp of this edge.

        Returns:
            str: ISO format timestamp or empty string if never updated.
        """
        return self.data.get('last_updated', '')

    def is_self_loop(self) -> bool:
        """
        Check if this edge is a self-loop (connects a node to itself).

        Returns:
            bool: True if self-loop, False otherwise.
        """
        return self.source.node_id == self.target.node_id

    def get_source_id(self) -> str:
        """
        Get the ID of the source node.

        Returns:
            str: Source node ID.
        """
        return self.source.node_id

    def get_target_id(self) -> str:
        """
        Get the ID of the target node.

        Returns:
            str: Target node ID.
        """
        return self.target.node_id

    def get_description(self) -> str:
        """
        Get a human-readable description of this edge.

        Returns:
            str: Edge description.
        """
        relationship_type = self.get_relationship_type()
        source_type = self.source.get_type()
        target_type = self.target.get_type()
        
        return f"{source_type} --[{relationship_type}]--> {target_type}"

    def get_strength(self) -> float:
        """
        Get the overall strength of this relationship.

        Returns:
            float: Combined strength score.
        """
        weight = self.get_weight()
        confidence = self.get_confidence()
        return weight * confidence

    def is_important(self, threshold: float = 0.7) -> bool:
        """
        Check if this edge is considered important based on strength.

        Args:
            threshold: Importance threshold (default 0.7).

        Returns:
            bool: True if important, False otherwise.
        """
        return self.get_strength() >= threshold

    def __str__(self) -> str:
        """String representation of the edge."""
        return f"Edge({self.source.node_id} -> {self.target.node_id}, weight={self.get_weight():.2f})"

    def __repr__(self) -> str:
        """Detailed string representation of the edge."""
        return (f"Edge(source='{self.source.node_id}', target='{self.target.node_id}', "
                f"relationship='{self.get_relationship_type()}', weight={self.get_weight():.2f}, "
                f"confidence={self.get_confidence():.2f})")

    def __eq__(self, other) -> bool:
        """Check equality with another edge."""
        if isinstance(other, Edge):
            return (self.source.node_id == other.source.node_id and 
                    self.target.node_id == other.target.node_id and
                    self.get_relationship_type() == other.get_relationship_type())
        return False

    def __hash__(self) -> int:
        """Hash function for edge."""
        return hash((self.source.node_id, self.target.node_id, self.get_relationship_type()))
