"""
Graph Snapshot Manager

This module handles the storage and management of graph snapshots,
including saving, loading, and archiving graph states for analysis.
"""

import os
import json
import gzip
import shutil
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging
import networkx as nx


class GraphSnapshotManager:
    """
    Manages graph snapshots for analysis and debugging.
    """

    def __init__(self, snapshot_dir: str = "data/graph_snapshots"):
        """
        Initialize the graph snapshot manager.

        Args:
            snapshot_dir: Directory to store graph snapshots.
        """
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Graph snapshot manager initialized at {self.snapshot_dir}")

    def save_snapshot(self, graph, query_id: str, scores: List[Dict[str, Any]], 
                     metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Save a snapshot of the current graph state.

        Args:
            graph: The graph to snapshot.
            query_id: ID of the query being processed.
            scores: List of evaluation scores.
            metadata: Optional additional metadata.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Create snapshot data
            snapshot_data = {
                'query_id': query_id,
                'timestamp': datetime.utcnow().isoformat(),
                'graph_data': self._serialize_graph(graph),
                'scores': scores,
                'metadata': metadata or {},
                'graph_stats': self._get_graph_stats(graph)
            }
            
            # Create filename
            timestamp_str = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"graph_snapshot_{query_id}_{timestamp_str}.json.gz"
            filepath = self.snapshot_dir / filename
            
            # Save compressed snapshot
            with gzip.open(filepath, 'wt', encoding='utf-8') as f:
                json.dump(snapshot_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Saved graph snapshot to {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save graph snapshot: {e}")
            return False

    def load_snapshot(self, snapshot_file: Path) -> Optional[Dict[str, Any]]:
        """
        Load a graph snapshot from file.

        Args:
            snapshot_file: Path to the snapshot file.

        Returns:
            Dictionary containing snapshot data, or None if failed.
        """
        try:
            with gzip.open(snapshot_file, 'rt', encoding='utf-8') as f:
                snapshot_data = json.load(f)
            
            self.logger.info(f"Loaded graph snapshot from {snapshot_file}")
            return snapshot_data
            
        except Exception as e:
            self.logger.error(f"Failed to load graph snapshot from {snapshot_file}: {e}")
            return None

    def load_latest_snapshot(self, query_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Load the latest graph snapshot.

        Args:
            query_id: Optional query ID to filter snapshots.

        Returns:
            Dictionary containing snapshot data, or None if no snapshots found.
        """
        try:
            snapshots = self.list_snapshots(query_id)
            if not snapshots:
                return None
            
            # Sort by timestamp and get the latest
            latest_snapshot = sorted(snapshots, key=lambda x: x['timestamp'], reverse=True)[0]
            return self.load_snapshot(latest_snapshot['filepath'])
            
        except Exception as e:
            self.logger.error(f"Failed to load latest snapshot: {e}")
            return None

    def list_snapshots(self, query_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all available graph snapshots.

        Args:
            query_id: Optional query ID to filter snapshots.

        Returns:
            List of snapshot information dictionaries.
        """
        snapshots = []
        
        for snapshot_file in self.snapshot_dir.glob("*.json.gz"):
            try:
                # Extract information from filename
                filename = snapshot_file.stem.replace('.json', '')
                parts = filename.split('_')
                
                if len(parts) >= 4:
                    snapshot_type = parts[0]  # "graph"
                    snapshot_id = parts[1]    # "snapshot"
                    file_query_id = parts[2]  # query ID
                    timestamp_str = parts[3]  # timestamp
                    
                    if query_id is None or file_query_id == query_id:
                        # Try to load basic info without decompressing
                        info = {
                            'filepath': snapshot_file,
                            'query_id': file_query_id,
                            'timestamp': timestamp_str,
                            'filename': snapshot_file.name
                        }
                        snapshots.append(info)
                        
            except Exception as e:
                self.logger.warning(f"Failed to parse snapshot file {snapshot_file}: {e}")
                continue
        
        return snapshots

    def get_snapshot_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored snapshots.

        Returns:
            Dictionary containing snapshot statistics.
        """
        try:
            snapshots = self.list_snapshots()
            
            stats = {
                'total_snapshots': len(snapshots),
                'snapshots_by_query': {},
                'date_range': None,
                'total_size_mb': 0.0
            }
            
            if snapshots:
                # Group by query ID
                for snapshot in snapshots:
                    query_id = snapshot['query_id']
                    if query_id not in stats['snapshots_by_query']:
                        stats['snapshots_by_query'][query_id] = 0
                    stats['snapshots_by_query'][query_id] += 1
                
                # Calculate date range
                timestamps = [s['timestamp'] for s in snapshots]
                stats['date_range'] = {
                    'earliest': min(timestamps),
                    'latest': max(timestamps)
                }
                
                # Calculate total size
                total_size = sum(f.stat().st_size for f in self.snapshot_dir.glob("*.json.gz"))
                stats['total_size_mb'] = round(total_size / (1024 * 1024), 2)
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get snapshot statistics: {e}")
            return {'error': str(e)}

    def archive_old_snapshots(self, archive_age_days: int = 30) -> Dict[str, Any]:
        """
        Archive old snapshots to save space.

        Args:
            archive_age_days: Age in days after which to archive snapshots.

        Returns:
            Dictionary containing archiving results.
        """
        try:
            archive_dir = self.snapshot_dir / "archive"
            archive_dir.mkdir(exist_ok=True)
            
            snapshots = self.list_snapshots()
            cutoff_date = datetime.utcnow() - timedelta(days=archive_age_days)
            
            archived = []
            total_size_archived = 0
            
            for snapshot in snapshots:
                try:
                    # Check file modification time
                    file_time = datetime.fromtimestamp(snapshot['filepath'].stat().st_mtime)
                    
                    if file_time < cutoff_date:
                        # Move to archive
                        target_file = archive_dir / snapshot['filename']
                        shutil.move(str(snapshot['filepath']), str(target_file))
                        archived.append(snapshot['filename'])
                        
                        # Track size
                        total_size_archived += snapshot['filepath'].stat().st_size
                        
                        self.logger.info(f"Archived old snapshot: {snapshot['filename']}")
                        
                except Exception as e:
                    self.logger.error(f"Failed to archive snapshot {snapshot['filename']}: {e}")
            
            # Convert size to MB
            size_mb = round(total_size_archived / (1024 * 1024), 2)
            
            return {
                'archived': archived,
                'count': len(archived),
                'size_mb': size_mb
            }
            
        except Exception as e:
            self.logger.error(f"Failed to archive old snapshots: {e}")
            return {'error': str(e)}

    def delete_snapshot(self, snapshot_file: Path) -> bool:
        """
        Delete a specific snapshot file.

        Args:
            snapshot_file: Path to the snapshot file to delete.

        Returns:
            True if successful, False otherwise.
        """
        try:
            if snapshot_file.exists():
                snapshot_file.unlink()
                self.logger.info(f"Deleted snapshot {snapshot_file}")
                return True
            else:
                self.logger.warning(f"Snapshot file not found: {snapshot_file}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to delete snapshot {snapshot_file}: {e}")
            return False

    def delete_all_snapshots(self) -> Dict[str, Any]:
        """
        Delete all snapshot files.

        Returns:
            Dictionary containing deletion results.
        """
        try:
            snapshots = self.list_snapshots()
            deleted = []
            total_size = 0
            
            for snapshot in snapshots:
                try:
                    file_size = snapshot['filepath'].stat().st_size
                    snapshot['filepath'].unlink()
                    deleted.append(snapshot['filename'])
                    total_size += file_size
                    self.logger.info(f"Deleted snapshot {snapshot['filename']}")
                    
                except Exception as e:
                    self.logger.error(f"Failed to delete snapshot {snapshot['filename']}: {e}")
                    continue
            
            size_mb = round(total_size / (1024 * 1024), 2)
            
            return {
                'deleted': deleted,
                'count': len(deleted),
                'total_size_mb': size_mb
            }
            
        except Exception as e:
            self.logger.error(f"Failed to delete all snapshots: {e}")
            return {'error': str(e)}

    def _serialize_graph(self, graph) -> Dict[str, Any]:
        """
        Serialize graph data for storage.

        Args:
            graph: The graph to serialize.

        Returns:
            Dictionary containing serialized graph data.
        """
        try:
            # Use NetworkX built-in serialization
            if hasattr(graph, 'graph'):
                # It's a NetworkX graph
                graph_data = nx.node_link_data(graph.graph)
            else:
                # It's our custom graph class
                graph_data = {
                    'nodes': [
                        {
                            'id': node_id,
                            'data': node_data
                        }
                        for node_id, node_data in graph.graph.nodes(data=True)
                    ],
                    'edges': [
                        {
                            'source': u,
                            'target': v,
                            'data': edge_data
                        }
                        for u, v, edge_data in graph.graph.edges(data=True)
                    ]
                }
            
            return graph_data
            
        except Exception as e:
            self.logger.error(f"Failed to serialize graph: {e}")
            return {}

    def _get_graph_stats(self, graph) -> Dict[str, Any]:
        """
        Get statistics about the graph.

        Args:
            graph: The graph to analyze.

        Returns:
            Dictionary containing graph statistics.
        """
        try:
            if hasattr(graph, 'get_graph_stats'):
                # Use our custom method
                return graph.get_graph_stats()
            else:
                # Calculate basic stats for NetworkX graph
                return {
                    'node_count': graph.graph.number_of_nodes(),
                    'edge_count': graph.graph.number_of_edges(),
                    'density': nx.density(graph.graph),
                    'connected_components': nx.number_connected_components(graph.graph.to_undirected())
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get graph stats: {e}")
            return {}

    def export_snapshot_for_analysis(self, snapshot_file: Path, export_dir: str) -> bool:
        """
        Export a snapshot in multiple formats for analysis.

        Args:
            snapshot_file: Path to the snapshot file.
            export_dir: Directory to export files to.

        Returns:
            True if successful, False otherwise.
        """
        try:
            export_path = Path(export_dir)
            export_path.mkdir(parents=True, exist_ok=True)
            
            # Load snapshot
            snapshot_data = self.load_snapshot(snapshot_file)
            if not snapshot_data:
                return False
            
            query_id = snapshot_data['query_id']
            timestamp = snapshot_data['timestamp']
            
            # Export as uncompressed JSON
            json_file = export_path / f"{query_id}_{timestamp}_full.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(snapshot_data, f, indent=2, ensure_ascii=False)
            
            # Export graph data separately
            if 'graph_data' in snapshot_data:
                graph_file = export_path / f"{query_id}_{timestamp}_graph.json"
                with open(graph_file, 'w', encoding='utf-8') as f:
                    json.dump(snapshot_data['graph_data'], f, indent=2, ensure_ascii=False)
            
            # Export scores separately
            if 'scores' in snapshot_data:
                scores_file = export_path / f"{query_id}_{timestamp}_scores.json"
                with open(scores_file, 'w', encoding='utf-8') as f:
                    json.dump(snapshot_data['scores'], f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Exported snapshot {snapshot_file} to {export_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export snapshot {snapshot_file}: {e}")
            return False