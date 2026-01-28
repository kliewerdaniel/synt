"""
Dynamic Knowledge Graph

This module implements a dynamic knowledge graph with lazy node construction
and on-demand edge creation. The graph lifespan is scoped to a single query.
"""

import networkx as nx
from typing import Dict, List, Any, Optional, Tuple
from .node import Node
from .edge import Edge


class DynamicKnowledgeGraph:
    """
    A dynamic graph that constructs nodes and edges on-demand for a single query.
    """

    def __init__(self):
        """
        Initialize the dynamic knowledge graph.
        """
        self.graph = nx.DiGraph()  # Use NetworkX for robust graph operations
        self.nodes = {}  # Cache for Node objects
        self.edges = []  # Cache for Edge objects
        self.query_context = None  # Current query being processed
        self._is_active = False

    def start_query(self, query_id: str, query_text: str):
        """
        Start a new query session.

        Args:
            query_id: Unique identifier for the query
            query_text: The query text
        """
        self.query_context = {
            'query_id': query_id,
            'query_text': query_text,
            'timestamp': self._get_timestamp()
        }
        self._is_active = True
        self.graph.clear()
        self.nodes.clear()
        self.edges.clear()

    def end_query(self):
        """
        End the current query session and clear resources.
        """
        self.query_context = None
        self._is_active = False
        self.graph.clear()
        self.nodes.clear()
        self.edges.clear()

    def add_node(self, node_id: str, node_data: Dict[str, Any]) -> Node:
        """
        Lazily construct a node when needed.

        Args:
            node_id: Unique identifier for the node.
            node_data: Data associated with the node.

        Returns:
            Node: The created or existing node object.
        """
        if not self._is_active:
            raise RuntimeError("Cannot add nodes outside of query context")

        if node_id in self.nodes:
            return self.nodes[node_id]

        # Create NetworkX node with metadata
        node_attributes = {
            'id': node_id,
            'data': node_data,
            'timestamp': self._get_timestamp(),
            'query_id': self.query_context['query_id']
        }
        self.graph.add_node(node_id, **node_attributes)

        # Create and cache Node object
        node = Node(node_id, node_data)
        node.set_networkx_graph(self.graph)  # Link to NetworkX graph
        self.nodes[node_id] = node

        return node

    def add_edge(self, source_id: str, target_id: str, edge_data: Dict[str, Any]) -> Edge:
        """
        Create an edge on-demand between nodes.

        Args:
            source_id: ID of the source node.
            target_id: ID of the target node.
            edge_data: Data associated with the edge.

        Returns:
            Edge: The created edge object.
        """
        if not self._is_active:
            raise RuntimeError("Cannot add edges outside of query context")

        if source_id not in self.nodes or target_id not in self.nodes:
            raise ValueError(f"Source or target node not found: {source_id} -> {target_id}")

        # Create NetworkX edge with metadata
        edge_attributes = {
            'source': source_id,
            'target': target_id,
            'data': edge_data,
            'timestamp': self._get_timestamp(),
            'query_id': self.query_context['query_id'],
            'weight': edge_data.get('weight', 1.0)
        }
        self.graph.add_edge(source_id, target_id, **edge_attributes)

        # Create and cache Edge object
        edge = Edge(self.nodes[source_id], self.nodes[target_id], edge_data)
        self.edges.append(edge)

        return edge

    def query(self, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a query on the graph for a single query lifespan.

        Args:
            query_params: Parameters for the query.

        Returns:
            Query results.
        """
        if not self._is_active:
            raise RuntimeError("Cannot query outside of active query context")

        query_type = query_params.get('type', 'path')
        results = {}

        if query_type == 'path':
            source = query_params.get('source')
            target = query_params.get('target')
            if source and target:
                try:
                    path = nx.shortest_path(self.graph, source, target, weight='weight')
                    results['path'] = path
                    results['length'] = len(path) - 1
                except nx.NetworkXNoPath:
                    results['path'] = []
                    results['length'] = float('inf')

        elif query_type == 'neighbors':
            node_id = query_params.get('node_id')
            if node_id:
                neighbors = list(self.graph.neighbors(node_id))
                results['neighbors'] = neighbors

        elif query_type == 'centrality':
            centrality = nx.degree_centrality(self.graph)
            results['centrality'] = centrality

        elif query_type == 'subgraph':
            nodes_subset = query_params.get('nodes', [])
            if nodes_subset:
                subgraph = self.graph.subgraph(nodes_subset)
                results['subgraph'] = {
                    'nodes': list(subgraph.nodes()),
                    'edges': list(subgraph.edges())
                }

        return results

    def get_node(self, node_id: str) -> Optional[Node]:
        """Get a node by ID."""
        return self.nodes.get(node_id)

    def get_nodes(self) -> List[Node]:
        """Get all nodes in the graph."""
        return list(self.nodes.values())

    def get_edges(self) -> List[Edge]:
        """Get all edges in the graph."""
        return self.edges.copy()

    def get_graph_stats(self) -> Dict[str, Any]:
        """Get statistics about the current graph."""
        if not self._is_active:
            return {}

        return {
            'node_count': self.graph.number_of_nodes(),
            'edge_count': self.graph.number_of_edges(),
            'density': nx.density(self.graph),
            'connected_components': nx.number_connected_components(self.graph.to_undirected()),
            'query_id': self.query_context['query_id'],
            'query_text': self.query_context['query_text']
        }

    def clear(self):
        """
        Clear the graph after query completion.
        """
        self.end_query()

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + 'Z'

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.end_query()

    def __str__(self):
        """String representation of the graph."""
        if not self._is_active:
            return "DynamicKnowledgeGraph (inactive)"
        
        stats = self.get_graph_stats()
        return f"DynamicKnowledgeGraph(query={stats.get('query_id', 'N/A')}, nodes={stats['node_count']}, edges={stats['edge_count']})"