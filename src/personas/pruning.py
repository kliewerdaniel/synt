"""
Persona Pruning Logic

This module implements the persona lifecycle management including pruning,
promotion, and archival based on performance thresholds.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging


class PersonaPruner:
    """
    Handles persona pruning, promotion, and archival based on performance.
    """

    def __init__(self, thresholds_config: Dict[str, Any]):
        """
        Initialize the persona pruner.

        Args:
            thresholds_config: Configuration dictionary with threshold settings.
        """
        self.thresholds = thresholds_config
        self.pruning_threshold = thresholds_config.get('pruning_threshold', 0.3)
        self.promotion_threshold = thresholds_config.get('promotion_threshold', 0.8)
        self.demotion_threshold = thresholds_config.get('demotion_threshold', 0.5)
        self.activation_threshold = thresholds_config.get('activation_threshold', 0.6)
        
        self.max_persona_count = thresholds_config.get('max_persona_count', 20)
        self.min_persona_count = thresholds_config.get('min_persona_count', 5)
        self.evolution_rate = thresholds_config.get('evolution_rate', 0.1)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info("Persona pruner initialized")

    def prune_and_promote(self, persona_store) -> Dict[str, Any]:
        """
        Perform pruning and promotion of personas based on performance.

        Args:
            persona_store: The persona store to operate on.

        Returns:
            Dictionary containing pruning and promotion results.
        """
        try:
            # Get all personas with their performance
            all_personas = persona_store.get_all_personas_with_performance()
            
            if not all_personas:
                self.logger.warning("No personas found for pruning/promotion")
                return {'pruned': [], 'promoted': [], 'demoted': [], 'activated': []}

            # Categorize personas by status
            active_personas = [p for p in all_personas if p['metadata']['status'] == 'active']
            stable_personas = [p for p in all_personas if p['metadata']['status'] == 'stable']
            experimental_personas = [p for p in all_personas if p['metadata']['status'] == 'experimental']
            pruned_personas = [p for p in all_personas if p['metadata']['status'] == 'pruned']

            # Perform actions
            pruned = self._prune_underperforming(active_personas, persona_store)
            promoted = self._promote_high_performers(experimental_personas, persona_store)
            demoted = self._demote_underperforming(active_personas, persona_store)
            activated = self._activate_stable_personas(stable_personas, persona_store)

            # Ensure population limits
            self._enforce_population_limits(persona_store)

            results = {
                'pruned': pruned,
                'promoted': promoted,
                'demoted': demoted,
                'activated': activated,
                'timestamp': datetime.utcnow().isoformat()
            }

            self.logger.info(f"Pruning completed: {len(pruned)} pruned, {len(promoted)} promoted, {len(demoted)} demoted, {len(activated)} activated")
            return results

        except Exception as e:
            self.logger.error(f"Failed to perform pruning and promotion: {e}")
            return {'error': str(e)}

    def _prune_underperforming(self, active_personas: List[Dict[str, Any]], persona_store) -> List[str]:
        """Prune underperforming active personas."""
        pruned = []
        
        for persona in active_personas:
            performance = persona.get('historical_performance', {})
            avg_score = performance.get('average_score', 0.0)
            success_rate = performance.get('success_rate', 0.0)
            
            # Calculate composite performance score
            composite_score = (avg_score * 0.7) + (success_rate * 0.3)
            
            if composite_score < self.pruning_threshold:
                try:
                    persona_store.move_to_pruned(persona['persona_id'])
                    pruned.append(persona['persona_id'])
                    self.logger.info(f"Pruned persona {persona['persona_id']} (score: {composite_score:.3f})")
                except Exception as e:
                    self.logger.error(f"Failed to prune persona {persona['persona_id']}: {e}")
        
        return pruned

    def _promote_high_performers(self, experimental_personas: List[Dict[str, Any]], persona_store) -> List[str]:
        """Promote high-performing experimental personas to active."""
        promoted = []
        
        for persona in experimental_personas:
            performance = persona.get('historical_performance', {})
            avg_score = performance.get('average_score', 0.0)
            success_rate = performance.get('success_rate', 0.0)
            
            # Calculate composite performance score
            composite_score = (avg_score * 0.7) + (success_rate * 0.3)
            
            if composite_score >= self.promotion_threshold:
                try:
                    persona_store.move_to_active(persona['persona_id'])
                    promoted.append(persona['persona_id'])
                    self.logger.info(f"Promoted persona {persona['persona_id']} (score: {composite_score:.3f})")
                except Exception as e:
                    self.logger.error(f"Failed to promote persona {persona['persona_id']}: {e}")
        
        return promoted

    def _demote_underperforming(self, active_personas: List[Dict[str, Any]], persona_store) -> List[str]:
        """Demote underperforming active personas to stable."""
        demoted = []
        
        for persona in active_personas:
            performance = persona.get('historical_performance', {})
            avg_score = performance.get('average_score', 0.0)
            success_rate = performance.get('success_rate', 0.0)
            
            # Calculate composite performance score
            composite_score = (avg_score * 0.7) + (success_rate * 0.3)
            
            if composite_score < self.demotion_threshold and composite_score >= self.pruning_threshold:
                try:
                    persona_store.move_to_stable(persona['persona_id'])
                    demoted.append(persona['persona_id'])
                    self.logger.info(f"Demoted persona {persona['persona_id']} (score: {composite_score:.3f})")
                except Exception as e:
                    self.logger.error(f"Failed to demote persona {persona['persona_id']}: {e}")
        
        return demoted

    def _activate_stable_personas(self, stable_personas: List[Dict[str, Any]], persona_store) -> List[str]:
        """Activate stable personas based on need and performance."""
        activated = []
        
        # Get current active count
        current_active = len([p for p in persona_store.get_all_personas_with_performance() 
                            if p['metadata']['status'] == 'active'])
        
        # Only activate if we're below minimum or need replacements
        if current_active < self.min_persona_count:
            needed = self.min_persona_count - current_active
        else:
            needed = 0
        
        # Sort stable personas by performance
        stable_personas.sort(key=lambda p: p.get('historical_performance', {}).get('average_score', 0.0), reverse=True)
        
        for persona in stable_personas[:needed]:
            try:
                persona_store.move_to_active(persona['persona_id'])
                activated.append(persona['persona_id'])
                self.logger.info(f"Activated persona {persona['persona_id']}")
            except Exception as e:
                self.logger.error(f"Failed to activate persona {persona['persona_id']}: {e}")
        
        return activated

    def _enforce_population_limits(self, persona_store) -> None:
        """Ensure persona population stays within limits."""
        all_personas = persona_store.get_all_personas_with_performance()
        active_personas = [p for p in all_personas if p['metadata']['status'] == 'active']
        
        # If over limit, demote lowest performers
        if len(active_personas) > self.max_persona_count:
            # Sort by performance and demote the lowest
            active_personas.sort(key=lambda p: p.get('historical_performance', {}).get('average_score', 0.0))
            excess = len(active_personas) - self.max_persona_count
            
            for persona in active_personas[:excess]:
                try:
                    persona_store.move_to_stable(persona['persona_id'])
                    self.logger.info(f"Demoted {persona['persona_id']} to maintain population limit")
                except Exception as e:
                    self.logger.error(f"Failed to demote persona {persona['persona_id']}: {e}")

    def evaluate_pruning_thresholds(self, persona_performance: Dict[str, float], 
                                  thresholds: Dict[str, float]) -> str:
        """
        Evaluate persona against pruning thresholds.

        Args:
            persona_performance: Dictionary containing persona performance metrics.
            thresholds: Dictionary containing threshold values.

        Returns:
            String indicating action to take: 'keep', 'demote', 'prune'.
        """
        avg_score = persona_performance.get('average_score', 0.0)
        success_rate = persona_performance.get('success_rate', 0.0)
        
        composite_score = (avg_score * 0.7) + (success_rate * 0.3)
        
        if composite_score < thresholds.get('pruning_threshold', 0.3):
            return 'prune'
        elif composite_score < thresholds.get('demotion_threshold', 0.5):
            return 'demote'
        else:
            return 'keep'

    def move_persona_to_folder(self, persona_id: str, current_folder: str, target_folder: str) -> bool:
        """
        Move persona JSON file to appropriate archival folder.

        Args:
            persona_id: ID of the persona to move.
            current_folder: Current folder path.
            target_folder: Target folder path.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Create target folder if it doesn't exist
            Path(target_folder).mkdir(parents=True, exist_ok=True)
            
            # Move the file
            source_file = Path(current_folder) / f"{persona_id}.json"
            target_file = Path(target_folder) / f"{persona_id}.json"
            
            if source_file.exists():
                shutil.move(str(source_file), str(target_file))
                self.logger.info(f"Moved persona {persona_id} from {current_folder} to {target_folder}")
                return True
            else:
                self.logger.warning(f"Persona file not found: {source_file}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to move persona {persona_id}: {e}")
            return False

    def archive_old_pruned_personas(self, archive_age_days: int = 90) -> Dict[str, Any]:
        """
        Archive old pruned personas to long-term storage.

        Args:
            archive_age_days: Age in days after which to archive pruned personas.

        Returns:
            Dictionary with archiving results.
        """
        try:
            pruned_folder = Path("data/personas/pruned")
            archive_folder = Path("data/personas/archive")
            
            if not pruned_folder.exists():
                return {'archived': [], 'error': 'Pruned folder not found'}
            
            archived = []
            cutoff_date = datetime.utcnow() - timedelta(days=archive_age_days)
            
            for persona_file in pruned_folder.glob("*.json"):
                try:
                    # Check file modification time
                    file_time = datetime.fromtimestamp(persona_file.stat().st_mtime)
                    
                    if file_time < cutoff_date:
                        # Move to archive
                        target_file = archive_folder / persona_file.name
                        archive_folder.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(persona_file), str(target_file))
                        archived.append(persona_file.stem)
                        self.logger.info(f"Archived old pruned persona: {persona_file.stem}")
                        
                except Exception as e:
                    self.logger.error(f"Failed to archive persona {persona_file.stem}: {e}")
            
            return {'archived': archived, 'count': len(archived)}
            
        except Exception as e:
            self.logger.error(f"Failed to archive old pruned personas: {e}")
            return {'archived': [], 'error': str(e)}

    def get_pruning_statistics(self, persona_store) -> Dict[str, Any]:
        """
        Get statistics about persona pruning and lifecycle.

        Args:
            persona_store: The persona store to analyze.

        Returns:
            Dictionary containing pruning statistics.
        """
        try:
            all_personas = persona_store.get_all_personas_with_performance()
            
            stats = {
                'total_personas': len(all_personas),
                'by_status': {
                    'active': len([p for p in all_personas if p['metadata']['status'] == 'active']),
                    'stable': len([p for p in all_personas if p['metadata']['status'] == 'stable']),
                    'experimental': len([p for p in all_personas if p['metadata']['status'] == 'experimental']),
                    'pruned': len([p for p in all_personas if p['metadata']['status'] == 'pruned'])
                },
                'performance_stats': {
                    'avg_score_range': [0.0, 1.0],
                    'success_rate_range': [0.0, 1.0]
                },
                'thresholds': {
                    'pruning': self.pruning_threshold,
                    'promotion': self.promotion_threshold,
                    'demotion': self.demotion_threshold,
                    'activation': self.activation_threshold
                }
            }
            
            # Calculate performance statistics
            active_scores = [p.get('historical_performance', {}).get('average_score', 0.0) 
                           for p in all_personas if p['metadata']['status'] == 'active']
            
            if active_scores:
                stats['performance_stats']['avg_score_range'] = [min(active_scores), max(active_scores)]
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get pruning statistics: {e}")
            return {'error': str(e)}

    def update_persona_evolution(self, persona_id: str, input_heuristics: Dict[str, float]) -> Dict[str, Any]:
        """
        Apply bounded update function for persona evolution with explicit audit trail.

        Args:
            persona_id: ID of the persona to update
            input_heuristics: Dictionary containing heuristic values (sentiment, urgency, etc.)

        Returns:
            Dict: Evolution update results with audit trail
        """
        try:
            # Load current persona data
            persona_data = self._load_persona_data(persona_id)
            if not persona_data:
                return {'error': f'Persona {persona_id} not found'}

            # Calculate trait updates using bounded update function
            # Formula: ”w = f(heuristics) * (1 - w) where w is current trait weight
            traits = persona_data.get('traits', {})
            updated_traits = {}
            audit_trail = []

            for trait_name, current_weight in traits.items():
                # Extract relevant heuristics for this trait
                heuristic_value = self._extract_trait_heuristic(trait_name, input_heuristics)
                
                if heuristic_value != 0:
                    # Apply bounded update function
                    delta_weight = heuristic_value * (1.0 - current_weight)
                    new_weight = current_weight + (delta_weight * self.evolution_rate)
                    
                    # Ensure bounds [0.0, 1.0]
                    new_weight = max(0.0, min(1.0, new_weight))
                    
                    updated_traits[trait_name] = new_weight
                    
                    audit_trail.append({
                        'trait': trait_name,
                        'old_weight': current_weight,
                        'new_weight': new_weight,
                        'delta': delta_weight,
                        'heuristic_value': heuristic_value,
                        'update_factor': self.evolution_rate
                    })
                else:
                    updated_traits[trait_name] = current_weight

            # Update persona data
            persona_data['traits'] = updated_traits
            persona_data['metadata']['updated_at'] = datetime.utcnow().isoformat() + 'Z'
            
            # Add evolution audit trail
            evolution_log = persona_data.get('evolution_log', [])
            evolution_log.append({
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'input_heuristics': input_heuristics,
                'trait_updates': audit_trail,
                'evolution_rate': self.evolution_rate
            })
            persona_data['evolution_log'] = evolution_log[-10:]  # Keep last 10 evolutions

            # Save updated persona
            self._save_persona_data(persona_id, persona_data)

            return {
                'persona_id': persona_id,
                'updated_traits': updated_traits,
                'audit_trail': audit_trail,
                'success': True
            }

        except Exception as e:
            self.logger.error(f"Failed to update persona evolution for {persona_id}: {e}")
            return {'error': str(e), 'persona_id': persona_id}

    def extract_heuristics_from_input(self, text: str) -> Dict[str, float]:
        """
        Extract sentiment and urgency heuristics from input text.

        Args:
            text: Input text to analyze

        Returns:
            Dict: Extracted heuristics with values between -1.0 and 1.0
        """
        import re
        
        heuristics = {
            'sentiment': 0.0,
            'urgency': 0.0,
            'complexity': 0.0,
            'domain_specific': 0.0
        }

        # Sentiment analysis using keyword patterns
        positive_words = ['good', 'excellent', 'great', 'improve', 'better', 'success', 'positive']
        negative_words = ['bad', 'terrible', 'worse', 'fail', 'problem', 'issue', 'negative', 'concern']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        total_words = len(text.split())
        if total_words > 0:
            heuristics['sentiment'] = (positive_count - negative_count) / total_words

        # Urgency detection
        urgency_patterns = [
            r'\b(urgent|immediately|asap|now|quickly)\b',
            r'\b(emergency|critical|important)\b',
            r'\b(deadline|due date|time sensitive)\b'
        ]
        
        urgency_score = 0
        for pattern in urgency_patterns:
            matches = len(re.findall(pattern, text_lower, re.IGNORECASE))
            urgency_score += matches
        
        heuristics['urgency'] = min(urgency_score * 0.2, 1.0)

        # Complexity assessment
        complexity_indicators = [
            r'\b(analysis|research|investigate|examine)\b',
            r'\b(strategy|plan|framework|approach)\b',
            r'\b(technical|scientific|academic)\b'
        ]
        
        complexity_score = 0
        for pattern in complexity_indicators:
            matches = len(re.findall(pattern, text_lower, re.IGNORECASE))
            complexity_score += matches
        
        heuristics['complexity'] = min(complexity_score * 0.15, 1.0)

        # Domain-specific indicators
        domain_patterns = {
            'technical': r'\b(code|programming|algorithm|system)\b',
            'business': r'\b(market|business|strategy|revenue)\b',
            'academic': r'\b(study|research|theory|hypothesis)\b'
        }
        
        max_domain_score = 0
        for domain, pattern in domain_patterns.items():
            matches = len(re.findall(pattern, text_lower, re.IGNORECASE))
            domain_score = matches * 0.3
            if domain_score > max_domain_score:
                max_domain_score = domain_score
        
        heuristics['domain_specific'] = min(max_domain_score, 1.0)

        return heuristics

    def calculate_trait_drift(self, persona_id: str, time_period: str = '7d') -> Dict[str, Any]:
        """
        Track trait changes over time to detect drift patterns.

        Args:
            persona_id: ID of the persona to analyze
            time_period: Time period for analysis ('7d', '30d', '90d')

        Returns:
            Dict: Trait drift analysis results
        """
        try:
            persona_data = self._load_persona_data(persona_id)
            if not persona_data:
                return {'error': f'Persona {persona_id} not found'}

            evolution_log = persona_data.get('evolution_log', [])
            if not evolution_log:
                return {'persona_id': persona_id, 'drift_analysis': {}, 'message': 'No evolution history available'}

            # Filter by time period
            cutoff_date = self._get_cutoff_date(time_period)
            recent_evolution = [entry for entry in evolution_log 
                              if datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00')) >= cutoff_date]

            if len(recent_evolution) < 2:
                return {'persona_id': persona_id, 'drift_analysis': {}, 'message': 'Insufficient evolution data'}

            # Calculate drift for each trait
            drift_analysis = {}
            traits = persona_data.get('traits', {})
            
            for trait_name in traits.keys():
                trait_values = []
                timestamps = []
                
                for entry in recent_evolution:
                    # Find trait value in this evolution entry
                    for update in entry.get('trait_updates', []):
                        if update['trait'] == trait_name:
                            trait_values.append(update['new_weight'])
                            timestamps.append(entry['timestamp'])
                            break
                
                if len(trait_values) >= 2:
                    # Calculate drift metrics
                    initial_value = trait_values[0]
                    final_value = trait_values[-1]
                    max_value = max(trait_values)
                    min_value = min(trait_values)
                    
                    drift_magnitude = abs(final_value - initial_value)
                    volatility = max_value - min_value
                    
                    # Determine drift direction and pattern
                    if final_value > initial_value:
                        drift_direction = 'increasing'
                    elif final_value < initial_value:
                        drift_direction = 'decreasing'
                    else:
                        drift_direction = 'stable'
                    
                    drift_analysis[trait_name] = {
                        'initial_value': initial_value,
                        'final_value': final_value,
                        'drift_magnitude': drift_magnitude,
                        'volatility': volatility,
                        'direction': drift_direction,
                        'data_points': len(trait_values)
                    }

            return {
                'persona_id': persona_id,
                'time_period': time_period,
                'drift_analysis': drift_analysis,
                'total_evolutions': len(recent_evolution)
            }

        except Exception as e:
            self.logger.error(f"Failed to calculate trait drift for {persona_id}: {e}")
            return {'error': str(e), 'persona_id': persona_id}

    def generate_evolution_report(self, persona_id: str) -> Dict[str, Any]:
        """
        Create comprehensive evolution analysis for a persona.

        Args:
            persona_id: ID of the persona to analyze

        Returns:
            Dict: Comprehensive evolution report
        """
        try:
            persona_data = self._load_persona_data(persona_id)
            if not persona_data:
                return {'error': f'Persona {persona_id} not found'}

            evolution_log = persona_data.get('evolution_log', [])
            
            if not evolution_log:
                return {
                    'persona_id': persona_id,
                    'report': 'No evolution history available',
                    'recommendations': ['Enable persona evolution tracking']
                }

            # Analyze evolution patterns
            total_evolutions = len(evolution_log)
            avg_heuristics = self._calculate_average_heuristics(evolution_log)
            trait_stability = self._calculate_trait_stability(evolution_log)
            
            # Generate recommendations
            recommendations = self._generate_evolution_recommendations(
                persona_data, evolution_log, avg_heuristics, trait_stability
            )

            report = {
                'persona_id': persona_id,
                'current_traits': persona_data.get('traits', {}),
                'total_evolutions': total_evolutions,
                'average_heuristics': avg_heuristics,
                'trait_stability': trait_stability,
                'evolution_patterns': self._identify_evolution_patterns(evolution_log),
                'recommendations': recommendations,
                'last_updated': persona_data.get('metadata', {}).get('updated_at', 'N/A')
            }

            return report

        except Exception as e:
            self.logger.error(f"Failed to generate evolution report for {persona_id}: {e}")
            return {'error': str(e), 'persona_id': persona_id}

    def _extract_trait_heuristic(self, trait_name: str, input_heuristics: Dict[str, float]) -> float:
        """Extract relevant heuristic value for a specific trait."""
        # Map traits to relevant heuristics
        trait_heuristic_map = {
            'analytical_rigor': 'complexity',
            'creativity': 'domain_specific',
            'practicality': 'urgency',
            'empathy': 'sentiment',
            'confidence': 'urgency',
            'openness': 'domain_specific'
        }
        
        heuristic_key = trait_heuristic_map.get(trait_name, 'sentiment')
        return input_heuristics.get(heuristic_key, 0.0)

    def _load_persona_data(self, persona_id: str) -> Optional[Dict[str, Any]]:
        """Load persona data from file."""
        # This would integrate with the persona store
        # For now, return None to indicate placeholder
        return None

    def _save_persona_data(self, persona_id: str, persona_data: Dict[str, Any]) -> bool:
        """Save updated persona data to file."""
        # This would integrate with the persona store
        # For now, return False to indicate placeholder
        return False

    def _get_cutoff_date(self, time_period: str) -> datetime:
        """Get cutoff date for time period filtering."""
        days_map = {'7d': 7, '30d': 30, '90d': 90}
        days = days_map.get(time_period, 7)
        return datetime.utcnow() - timedelta(days=days)

    def _calculate_average_heuristics(self, evolution_log: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate average heuristic values across evolution history."""
        if not evolution_log:
            return {}
        
        heuristic_sums = {}
        counts = {}
        
        for entry in evolution_log:
            heuristics = entry.get('input_heuristics', {})
            for key, value in heuristics.items():
                heuristic_sums[key] = heuristic_sums.get(key, 0.0) + value
                counts[key] = counts.get(key, 0) + 1
        
        return {key: heuristic_sums[key] / counts[key] for key in heuristic_sums}

    def _calculate_trait_stability(self, evolution_log: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate stability metrics for each trait."""
        trait_values = {}
        
        for entry in evolution_log:
            for update in entry.get('trait_updates', []):
                trait_name = update['trait']
                if trait_name not in trait_values:
                    trait_values[trait_name] = []
                trait_values[trait_name].append(update['new_weight'])
        
        stability = {}
        for trait_name, values in trait_values.items():
            if len(values) >= 2:
                stability[trait_name] = 1.0 - (max(values) - min(values))
            else:
                stability[trait_name] = 1.0
        
        return stability

    def _generate_evolution_recommendations(self, persona_data: Dict[str, Any], 
                                          evolution_log: List[Dict[str, Any]],
                                          avg_heuristics: Dict[str, float],
                                          trait_stability: Dict[str, float]) -> List[str]:
        """Generate evolution recommendations based on analysis."""
        recommendations = []
        
        # Analyze heuristic patterns
        if avg_heuristics.get('urgency', 0) > 0.5:
            recommendations.append("High urgency patterns detected - consider increasing practicality trait")
        
        if avg_heuristics.get('complexity', 0) > 0.3:
            recommendations.append("Complex queries detected - consider enhancing analytical rigor")
        
        # Analyze trait stability
        for trait, stability in trait_stability.items():
            if stability < 0.7:
                recommendations.append(f"Trait {trait} shows high volatility - review evolution parameters")
        
        # General recommendations
        if len(evolution_log) < 5:
            recommendations.append("Limited evolution history - continue monitoring for patterns")
        else:
            recommendations.append("Sufficient evolution data available for pattern analysis")
        
        return recommendations

    def _identify_evolution_patterns(self, evolution_log: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify patterns in evolution history."""
        patterns = {
            'consistent_direction': [],
            'oscillating_traits': [],
            'rapid_changes': [],
            'stable_traits': []
        }
        
        # Analyze trait update patterns
        for entry in evolution_log:
            for update in entry.get('trait_updates', []):
                trait_name = update['trait']
                delta = update['delta']
                
                if abs(delta) > 0.1:
                    patterns['rapid_changes'].append(trait_name)
                elif abs(delta) < 0.01:
                    patterns['stable_traits'].append(trait_name)
        
        return patterns
