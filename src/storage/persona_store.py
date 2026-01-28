"""
Persona Store

This module handles the storage and management of persona JSON files,
including loading, saving, and lifecycle management.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
from jsonschema import validate, ValidationError

from ..personas.persona_schema import PERSONA_SCHEMA


class PersonaStore:
    """
    Manages persona storage and lifecycle.
    """

    def __init__(self, data_dir: str = "data/personas"):
        """
        Initialize the persona store.

        Args:
            data_dir: Directory to store persona files.
        """
        self.data_dir = Path(data_dir)
        self.active_dir = self.data_dir / "active"
        self.stable_dir = self.data_dir / "stable"
        self.experimental_dir = self.data_dir / "experimental"
        self.pruned_dir = self.data_dir / "pruned"
        
        # Create directories
        for directory in [self.active_dir, self.stable_dir, self.experimental_dir, self.pruned_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Persona store initialized at {self.data_dir}")

    def load_persona_from_file(self, filepath: Path) -> Dict[str, Any]:
        """
        Load a persona JSON file from disk.

        Args:
            filepath: Path to the persona JSON file.

        Returns:
            Dictionary containing persona data.

        Raises:
            ValueError: If the persona file is invalid.
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                persona_data = json.load(f)
            
            # Validate against schema
            validate(instance=persona_data, schema=PERSONA_SCHEMA)
            
            return persona_data
            
        except ValidationError as e:
            self.logger.error(f"Invalid persona schema in {filepath}: {e}")
            raise ValueError(f"Invalid persona schema: {e}")
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in {filepath}: {e}")
            raise ValueError(f"Invalid JSON: {e}")
        except Exception as e:
            self.logger.error(f"Failed to load persona from {filepath}: {e}")
            raise

    def save_persona_to_file(self, persona_data: Dict[str, Any], filepath: Path) -> bool:
        """
        Save persona data to a JSON file.

        Args:
            persona_data: Dictionary containing persona data.
            filepath: Path where to save the persona file.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Validate before saving
            validate(instance=persona_data, schema=PERSONA_SCHEMA)
            
            # Ensure directory exists
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Save with pretty formatting
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(persona_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Saved persona to {filepath}")
            return True
            
        except ValidationError as e:
            self.logger.error(f"Invalid persona schema for {filepath}: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to save persona to {filepath}: {e}")
            return False

    def get_active_personas(self) -> List[Dict[str, Any]]:
        """
        Load all active personas.

        Returns:
            List of active persona dictionaries.
        """
        return self._load_personas_from_directory(self.active_dir)

    def get_stable_personas(self) -> List[Dict[str, Any]]:
        """
        Load all stable personas.

        Returns:
            List of stable persona dictionaries.
        """
        return self._load_personas_from_directory(self.stable_dir)

    def get_experimental_personas(self) -> List[Dict[str, Any]]:
        """
        Load all experimental personas.

        Returns:
            List of experimental persona dictionaries.
        """
        return self._load_personas_from_directory(self.experimental_dir)

    def get_pruned_personas(self) -> List[Dict[str, Any]]:
        """
        Load all pruned personas.

        Returns:
            List of pruned persona dictionaries.
        """
        return self._load_personas_from_directory(self.pruned_dir)

    def get_all_personas_with_performance(self) -> List[Dict[str, Any]]:
        """
        Get all personas with their performance data.

        Returns:
            List of all persona dictionaries.
        """
        all_personas = []
        
        for directory in [self.active_dir, self.stable_dir, self.experimental_dir, self.pruned_dir]:
            all_personas.extend(self._load_personas_from_directory(directory))
        
        return all_personas

    def _load_personas_from_directory(self, directory: Path) -> List[Dict[str, Any]]:
        """Load all personas from a specific directory."""
        personas = []
        
        if not directory.exists():
            return personas
        
        for filepath in directory.glob("*.json"):
            try:
                persona_data = self.load_persona_from_file(filepath)
                personas.append(persona_data)
            except Exception as e:
                self.logger.error(f"Failed to load persona from {filepath}: {e}")
                continue
        
        return personas

    def create_persona(self, persona_data: Dict[str, Any]) -> bool:
        """
        Create a new persona.

        Args:
            persona_data: Dictionary containing persona data.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Validate required fields
            required_fields = ['persona_id', 'name', 'traits', 'expertise', 'activation_cost']
            for field in required_fields:
                if field not in persona_data:
                    raise ValueError(f"Missing required field: {field}")
            
            # Set default metadata if not provided
            if 'metadata' not in persona_data:
                persona_data['metadata'] = {}
            
            metadata = persona_data['metadata']
            current_time = datetime.utcnow().isoformat() + 'Z'
            
            metadata.update({
                'created_at': current_time,
                'updated_at': current_time,
                'version': '1.0',
                'status': metadata.get('status', 'experimental')
            })
            
            # Set default historical performance if not provided
            if 'historical_performance' not in persona_data:
                persona_data['historical_performance'] = {
                    'total_queries': 0,
                    'average_score': 0.0,
                    'last_used': None,
                    'success_rate': 0.0
                }
            
            # Save to appropriate directory based on status
            status = metadata['status']
            if status == 'active':
                target_dir = self.active_dir
            elif status == 'stable':
                target_dir = self.stable_dir
            elif status == 'experimental':
                target_dir = self.experimental_dir
            elif status == 'pruned':
                target_dir = self.pruned_dir
            else:
                raise ValueError(f"Invalid status: {status}")
            
            filepath = target_dir / f"{persona_data['persona_id']}.json"
            return self.save_persona_to_file(persona_data, filepath)
            
        except Exception as e:
            self.logger.error(f"Failed to create persona: {e}")
            return False

    def update_persona_performance(self, persona_id: str, score: float) -> bool:
        """
        Update persona performance metrics.

        Args:
            persona_id: ID of the persona to update.
            score: New performance score.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Find the persona file
            persona_file = self._find_persona_file(persona_id)
            if not persona_file:
                self.logger.error(f"Persona {persona_id} not found")
                return False
            
            # Load current persona data
            persona_data = self.load_persona_from_file(persona_file)
            
            # Update performance metrics
            performance = persona_data['historical_performance']
            performance['total_queries'] += 1
            performance['last_used'] = datetime.utcnow().isoformat() + 'Z'
            
            # Calculate new average score
            old_avg = performance['average_score']
            total_queries = performance['total_queries']
            new_avg = ((old_avg * (total_queries - 1)) + score) / total_queries
            performance['average_score'] = new_avg
            
            # Update success rate (simple calculation)
            if score >= 0.7:  # Consider scores >= 0.7 as successful
                old_success_rate = performance['success_rate']
                success_rate = ((old_success_rate * (total_queries - 1)) + 1.0) / total_queries
            else:
                old_success_rate = performance['success_rate']
                success_rate = ((old_success_rate * (total_queries - 1)) + 0.0) / total_queries
            
            performance['success_rate'] = success_rate
            
            # Update metadata timestamp
            persona_data['metadata']['updated_at'] = datetime.utcnow().isoformat() + 'Z'
            
            # Save updated persona
            return self.save_persona_to_file(persona_data, persona_file)
            
        except Exception as e:
            self.logger.error(f"Failed to update persona {persona_id} performance: {e}")
            return False

    def move_to_active(self, persona_id: str) -> bool:
        """Move persona to active status."""
        return self._move_persona(persona_id, 'active')

    def move_to_stable(self, persona_id: str) -> bool:
        """Move persona to stable status."""
        return self._move_persona(persona_id, 'stable')

    def move_to_experimental(self, persona_id: str) -> bool:
        """Move persona to experimental status."""
        return self._move_persona(persona_id, 'experimental')

    def move_to_pruned(self, persona_id: str) -> bool:
        """Move persona to pruned status."""
        return self._move_persona(persona_id, 'pruned')

    def _move_persona(self, persona_id: str, new_status: str) -> bool:
        """Move persona to a new status directory."""
        try:
            # Find current persona file
            current_file = self._find_persona_file(persona_id)
            if not current_file:
                self.logger.error(f"Persona {persona_id} not found for moving to {new_status}")
                return False
            
            # Load persona data
            persona_data = self.load_persona_from_file(current_file)
            
            # Update status in metadata
            persona_data['metadata']['status'] = new_status
            persona_data['metadata']['updated_at'] = datetime.utcnow().isoformat() + 'Z'
            
            # Determine target directory
            if new_status == 'active':
                target_dir = self.active_dir
            elif new_status == 'stable':
                target_dir = self.stable_dir
            elif new_status == 'experimental':
                target_dir = self.experimental_dir
            elif new_status == 'pruned':
                target_dir = self.pruned_dir
            else:
                raise ValueError(f"Invalid status: {new_status}")
            
            # Move file
            target_file = target_dir / f"{persona_id}.json"
            
            # Remove from current location
            current_file.unlink()
            
            # Save to new location
            return self.save_persona_to_file(persona_data, target_file)
            
        except Exception as e:
            self.logger.error(f"Failed to move persona {persona_id} to {new_status}: {e}")
            return False

    def _find_persona_file(self, persona_id: str) -> Optional[Path]:
        """Find persona file by ID across all directories."""
        for directory in [self.active_dir, self.stable_dir, self.experimental_dir, self.pruned_dir]:
            persona_file = directory / f"{persona_id}.json"
            if persona_file.exists():
                return persona_file
        return None

    def delete_persona(self, persona_id: str) -> bool:
        """
        Delete a persona file.

        Args:
            persona_id: ID of the persona to delete.

        Returns:
            True if successful, False otherwise.
        """
        try:
            persona_file = self._find_persona_file(persona_id)
            if persona_file:
                persona_file.unlink()
                self.logger.info(f"Deleted persona {persona_id}")
                return True
            else:
                self.logger.warning(f"Persona {persona_id} not found for deletion")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to delete persona {persona_id}: {e}")
            return False

    def get_persona_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored personas.

        Returns:
            Dictionary containing persona statistics.
        """
        try:
            stats = {
                'total_personas': 0,
                'by_status': {
                    'active': len(list(self.active_dir.glob("*.json"))),
                    'stable': len(list(self.stable_dir.glob("*.json"))),
                    'experimental': len(list(self.experimental_dir.glob("*.json"))),
                    'pruned': len(list(self.pruned_dir.glob("*.json")))
                },
                'directories': {
                    'active': str(self.active_dir),
                    'stable': str(self.stable_dir),
                    'experimental': str(self.experimental_dir),
                    'pruned': str(self.pruned_dir)
                }
            }
            
            stats['total_personas'] = sum(stats['by_status'].values())
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get persona statistics: {e}")
            return {'error': str(e)}

    def validate_all_personas(self) -> Dict[str, Any]:
        """
        Validate all persona files against the schema.

        Returns:
            Dictionary containing validation results.
        """
        results = {
            'valid': [],
            'invalid': [],
            'errors': []
        }
        
        all_personas = self.get_all_personas_with_performance()
        
        for persona in all_personas:
            try:
                validate(instance=persona, schema=PERSONA_SCHEMA)
                results['valid'].append(persona['persona_id'])
            except ValidationError as e:
                results['invalid'].append(persona['persona_id'])
                results['errors'].append(f"{persona['persona_id']}: {e}")
        
        return results