"""
Graph Node

This module defines the Node class for the dynamic knowledge graph.
Nodes are constructed lazily as needed during query processing.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime


class Node:
    """
    Represents a node in the dynamic knowledge graph.
    
    Nodes encapsulate entities and their metadata, providing an object-oriented
    interface to NetworkX graph operations while maintaining the underlying
    graph structure for efficient traversal.
    """

    def __init__(self, node_id: str, data: Dict[str, Any] = None):
        """
        Initialize a graph node.

        Args:
            node_id: Unique identifier for the node.
            data: Associated data for the node.
        """
        self.node_id = node_id
        self.data = data or {}
        self._networkx_graph = None  # Reference to the NetworkX graph
        self._edges = []  # Cache for edge objects

    def add_edge(self, edge) -> None:
        """
        Add an edge connected to this node.

        Args:
            edge: The edge to add.
        """
        if edge not in self._edges:
            self._edges.append(edge)

    def get_neighbors(self) -> List[str]:
        """
        Get neighboring nodes connected by edges.

        Returns:
            List of neighboring node IDs.
        """
        if self._networkx_graph and self.node_id in self._networkx_graph:
            return list(self._networkx_graph.neighbors(self.node_id))
        return []

    def get_degree(self) -> int:
        """
        Calculate the degree (number of connections) of this node.

        Returns:
            int: Node degree.
        """
        if self._networkx_graph and self.node_id in self._networkx_graph:
            return self._networkx_graph.degree(self.node_id)
        return 0

    def get_centrality(self, centrality_type: str = 'degree') -> float:
        """
        Calculate various centrality measures for this node.

        Args:
            centrality_type: Type of centrality to calculate ('degree', 'betweenness', 'closeness').

        Returns:
            float: Centrality measure value.
        """
        if not self._networkx_graph or self.node_id not in self._networkx_graph:
            return 0.0

        try:
            if centrality_type == 'degree':
                return self._networkx_graph.degree(self.node_id)
            elif centrality_type == 'betweenness':
                betweenness = self._calculate_betweenness_centrality()
                return betweenness.get(self.node_id, 0.0)
            elif centrality_type == 'closeness':
                closeness = self._calculate_closeness_centrality()
                return closeness.get(self.node_id, 0.0)
            else:
                return 0.0
        except Exception:
            return 0.0

    def _calculate_betweenness_centrality(self) -> Dict[str, float]:
        """Calculate betweenness centrality for all nodes."""
        try:
            return self._networkx_graph.betweenness_centrality()
        except Exception:
            return {}

    def _calculate_closeness_centrality(self) -> Dict[str, float]:
        """Calculate closeness centrality for all nodes."""
        try:
            return self._networkx_graph.closeness_centrality()
        except Exception:
            return {}

    def update_data(self, new_data: Dict[str, Any]) -> None:
        """
        Update the node's data by merging with new data.

        Args:
            new_data: New data to merge with existing data.
        """
        if new_data:
            # Update timestamp
            self.data.update(new_data)
            self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def get_data(self) -> Dict[str, Any]:
        """
        Get the complete data dictionary for this node.

        Returns:
            Dict: Node data.
        """
        return self.data.copy()

    def get_property(self, key: str, default: Any = None) -> Any:
        """
        Get a specific property from the node's data.

        Args:
            key: Property key.
            default: Default value if key doesn't exist.

        Returns:
            Property value or default.
        """
        return self.data.get(key, default)

    def set_property(self, key: str, value: Any) -> None:
        """
        Set a specific property in the node's data.

        Args:
            key: Property key.
            value: Property value.
        """
        self.data[key] = value
        self.data['last_updated'] = datetime.utcnow().isoformat() + 'Z'

    def remove_property(self, key: str) -> Any:
        """
        Remove a property from the node's data.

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

    def get_edge_count(self) -> int:
        """
        Get the number of edges connected to this node.

        Returns:
            int: Number of edges.
        """
        return len(self._edges)

    def get_edges(self) -> List:
        """
        Get all edges connected to this node.

        Returns:
            List: List of edge objects.
        """
        return self._edges.copy()

    def is_isolated(self) -> bool:
        """
        Check if this node is isolated (has no connections).

        Returns:
            bool: True if isolated, False otherwise.
        """
        return self.get_degree() == 0

    def get_type(self) -> str:
        """
        Get the type of entity this node represents.

        Returns:
            str: Entity type or 'unknown' if not specified.
        """
        return self.data.get('type', 'unknown')

    def get_weight(self) -> float:
        """
        Get the weight of this node.

        Returns:
            float: Node weight.
        """
        return self.data.get('weight', 1.0)

    def set_networkx_graph(self, graph) -> None:
        """
        Set the NetworkX graph reference for this node.

        Args:
            graph: NetworkX graph instance.
        """
        self._networkx_graph = graph

    def __str__(self) -> str:
        """String representation of the node."""
        return f"Node(id={self.node_id}, type={self.get_type()}, degree={self.get_degree()})"

    def __repr__(self) -> str:
        """Detailed string representation of the node."""
        return f"Node(id='{self.node_id}', data={self.data}, edges={len(self._edges)})"

    def __eq__(self, other) -> bool:
        """Check equality with another node."""
        if isinstance(other, Node):
            return self.node_id == other.node_id
        return False

    def __hash__(self) -> int:
        """Hash function for node."""
        return hash(self.node_id)
