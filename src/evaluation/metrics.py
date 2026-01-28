"""
Metrics Calculator

This module provides comprehensive evaluation metrics for persona outputs,
including relevance, consistency, novelty, and entity grounding scores.
"""

import re
import math
from typing import Dict, List, Any, Optional, Tuple
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class MetricsCalculator:
    """
    Calculator for various evaluation metrics.
    """

    def __init__(self, thresholds_config: Dict[str, Any]):
        """
        Initialize the metrics calculator.

        Args:
            thresholds_config: Configuration dictionary with threshold settings.
        """
        self.thresholds = thresholds_config
        self.weights = {
            'relevance': thresholds_config.get('relevance_weight', 0.4),
            'consistency': thresholds_config.get('consistency_weight', 0.3),
            'novelty': thresholds_config.get('novelty_weight', 0.2),
            'grounding': thresholds_config.get('grounding_weight', 0.1)
        }
        
        # Initialize TF-IDF for text similarity
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            max_features=1000
        )

    def evaluate_output(self, output: str, query_id: str, persona_id: str) -> Dict[str, float]:
        """
        Evaluate a single output with all metrics.

        Args:
            output: The generated output text.
            query_id: ID of the query being evaluated.
            persona_id: ID of the persona that generated the output.

        Returns:
            Dictionary containing all metric scores.
        """
        # Calculate individual metrics
        relevance_score = self.score_relevance(output, query_id)
        consistency_score = self.score_consistency(output, query_id, persona_id)
        novelty_score = self.score_novelty(output, query_id, persona_id)
        grounding_score = self.score_entity_grounding(output, query_id)
        
        # Calculate weighted overall score
        overall_score = (
            relevance_score * self.weights['relevance'] +
            consistency_score * self.weights['consistency'] +
            novelty_score * self.weights['novelty'] +
            grounding_score * self.weights['grounding']
        )
        
        return {
            'relevance': relevance_score,
            'consistency': consistency_score,
            'novelty': novelty_score,
            'grounding': grounding_score,
            'overall_score': overall_score
        }

    def score_relevance(self, output: str, query_id: str) -> float:
        """
        Score the relevance of an output to the input query.

        Args:
            output: The generated output text.
            query_id: ID of the query being evaluated.

        Returns:
            Relevance score between 0 and 1.
        """
        # Extract query text from query ID (simplified)
        query_text = self._extract_query_text(query_id)
        
        if not query_text or not output:
            return 0.0
        
        # Use TF-IDF cosine similarity
        try:
            documents = [query_text, output]
            tfidf_matrix = self.vectorizer.fit_transform(documents)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            # Apply non-linear transformation to emphasize high similarity
            relevance_score = math.tanh(similarity * 3.0)
            
            return max(0.0, min(1.0, relevance_score))
            
        except Exception:
            # Fallback to keyword matching
            query_words = set(query_text.lower().split())
            output_words = set(output.lower().split())
            
            if not query_words:
                return 0.0
            
            overlap = len(query_words.intersection(output_words))
            relevance_score = overlap / len(query_words)
            
            return max(0.0, min(1.0, relevance_score))

    def score_consistency(self, output: str, query_id: str, persona_id: str) -> float:
        """
        Score the consistency of an output with reference outputs.

        Args:
            output: The generated output text.
            query_id: ID of the query being evaluated.
            persona_id: ID of the persona that generated the output.

        Returns:
            Consistency score between 0 and 1.
        """
        # Get reference outputs for this query (simplified implementation)
        reference_outputs = self._get_reference_outputs(query_id, persona_id)
        
        if not reference_outputs:
            return 0.5  # Neutral score if no references
        
        # Calculate similarity with each reference
        similarities = []
        for ref_output in reference_outputs:
            try:
                documents = [output, ref_output]
                tfidf_matrix = self.vectorizer.fit_transform(documents)
                similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
                similarities.append(similarity)
            except Exception:
                # Fallback to simple overlap
                output_words = set(output.lower().split())
                ref_words = set(ref_output.lower().split())
                if ref_words:
                    overlap = len(output_words.intersection(ref_words)) / len(ref_words)
                    similarities.append(overlap)
        
        if not similarities:
            return 0.5
        
        # Use median similarity to reduce outlier impact
        median_similarity = np.median(similarities)
        
        # Apply consistency penalty for high variance
        if len(similarities) > 1:
            variance_penalty = np.var(similarities) * 0.5
            consistency_score = max(0.0, median_similarity - variance_penalty)
        else:
            consistency_score = median_similarity
        
        return max(0.0, min(1.0, consistency_score))

    def score_novelty(self, output: str, query_id: str, persona_id: str) -> float:
        """
        Score the novelty of an output compared to existing outputs.

        Args:
            output: The generated output text.
            query_id: ID of the query being evaluated.
            persona_id: ID of the persona that generated the output.

        Returns:
            Novelty score between 0 and 1.
        """
        # Get existing outputs for this query
        existing_outputs = self._get_existing_outputs(query_id, persona_id)
        
        if not existing_outputs:
            return 1.0  # Maximum novelty if no existing outputs
        
        # Calculate dissimilarity with existing outputs
        dissimilarities = []
        for existing_output in existing_outputs:
            try:
                documents = [output, existing_output]
                tfidf_matrix = self.vectorizer.fit_transform(documents)
                similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
                dissimilarity = 1.0 - similarity
                dissimilarities.append(dissimilarity)
            except Exception:
                # Fallback to simple difference
                output_words = set(output.lower().split())
                existing_words = set(existing_output.lower().split())
                unique_words = output_words - existing_words
                novelty_ratio = len(unique_words) / len(output_words) if output_words else 0.0
                dissimilarities.append(novelty_ratio)
        
        if not dissimilarities:
            return 0.5
        
        # Use maximum dissimilarity to reward truly novel content
        novelty_score = max(dissimilarities)
        
        # Apply novelty bonus for creative elements
        novelty_bonus = self._calculate_creative_bonus(output)
        novelty_score = min(1.0, novelty_score + novelty_bonus * 0.2)
        
        return max(0.0, min(1.0, novelty_score))

    def score_entity_grounding(self, output: str, query_id: str) -> float:
        """
        Score how well the output is grounded in the provided entities.

        Args:
            output: The generated output text.
            query_id: ID of the query being evaluated.

        Returns:
            Grounding score between 0 and 1.
        """
        # Extract entities from query context
        entities = self._extract_entities_from_query(query_id)
        
        if not entities:
            return 0.5  # Neutral score if no entities
        
        # Count entity mentions in output
        entity_mentions = 0
        total_mentions = 0
        
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                # Count mentions (case insensitive)
                mentions = len(re.findall(r'\b' + re.escape(entity.lower()) + r'\b', output.lower()))
                if mentions > 0:
                    entity_mentions += 1
                total_mentions += mentions
        
        # Calculate grounding score
        if len(entities) == 0:
            return 0.5
        
        entity_coverage = entity_mentions / len(entities)
        mention_density = total_mentions / max(1, len(output.split()))
        
        # Combine coverage and density
        grounding_score = (entity_coverage * 0.7) + (mention_density * 0.3)
        
        # Apply grounding penalty for hallucinations
        hallucination_penalty = self._detect_hallucinations(output, entities)
        grounding_score = max(0.0, grounding_score - hallucination_penalty)
        
        return max(0.0, min(1.0, grounding_score))

    def _extract_query_text(self, query_id: str) -> str:
        """Extract query text from query ID (placeholder implementation)."""
        # This would typically fetch from a query store
        # For now, return a simplified version
        return query_id.replace('query_', '').replace('_', ' ')

    def _get_reference_outputs(self, query_id: str, persona_id: str) -> List[str]:
        """Get reference outputs for consistency scoring (placeholder)."""
        # This would typically fetch from a database or cache
        return []

    def _get_existing_outputs(self, query_id: str, persona_id: str) -> List[str]:
        """Get existing outputs for novelty scoring (placeholder)."""
        # This would typically fetch from a database or cache
        return []

    def _extract_entities_from_query(self, query_id: str) -> Dict[str, List[str]]:
        """Extract entities from query context (placeholder)."""
        # This would typically fetch from a query store
        return {}

    def _calculate_creative_bonus(self, output: str) -> float:
        """Calculate bonus for creative elements in the output."""
        creative_indicators = [
            r'\b(imagine|consider|picture)\b',
            r'\b(alternative|different|unique)\b',
            r'\b(innovative|creative|novel)\b',
            r'\b(how about|what if|suppose)\b'
        ]
        
        bonus = 0.0
        for pattern in creative_indicators:
            matches = len(re.findall(pattern, output.lower(), re.IGNORECASE))
            bonus += matches * 0.1
        
        return min(bonus, 1.0)

    def _detect_hallucinations(self, output: str, entities: Dict[str, List[str]]) -> float:
        """Detect potential hallucinations in the output."""
        hallucination_score = 0.0
        
        # Check for unsupported claims
        unsupported_patterns = [
            r'\b(according to|as stated by|in the words of)\s+\w+',
            r'\b(research shows|studies indicate)\b',
            r'\b(experts agree|scientists believe)\b'
        ]
        
        for pattern in unsupported_patterns:
            matches = re.findall(pattern, output.lower())
            hallucination_score += len(matches) * 0.1
        
        # Check for overly specific details without source
        specific_patterns = [
            r'\b(\d{4}|\d{1,3},\d{3}|\$\d+|\d+%)',
            r'\b(Chapter \d+|Page \d+|Section \d+\.\d+)',
            r'\b(Professor|Dr\.|PhD)\s+\w+'
        ]
        
        for pattern in specific_patterns:
            matches = re.findall(pattern, output)
            hallucination_score += len(matches) * 0.05
        
        return min(hallucination_score, 0.5)

    def calculate_average_score(self, scores: List[Dict[str, float]]) -> Dict[str, float]:
        """
        Calculate the average of multiple score dictionaries.

        Args:
            scores: List of score dictionaries.

        Returns:
            Average scores dictionary.
        """
        if not scores:
            return {}
        
        # Initialize with zeros
        avg_scores = {key: 0.0 for key in scores[0].keys()}
        
        # Sum all scores
        for score_dict in scores:
            for key, value in score_dict.items():
                avg_scores[key] += value
        
        # Calculate averages
        num_scores = len(scores)
        for key in avg_scores:
            avg_scores[key] /= num_scores
        
        return avg_scores

    def calculate_weighted_score(self, scores: List[Dict[str, float]], 
                               weights: List[float]) -> Dict[str, float]:
        """
        Calculate a weighted average of scores.

        Args:
            scores: List of score dictionaries.
            weights: List of weights for each score.

        Returns:
            Weighted average scores dictionary.
        """
        if not scores or not weights or len(scores) != len(weights):
            return {}
        
        # Initialize with zeros
        weighted_scores = {key: 0.0 for key in scores[0].keys()}
        
        # Calculate weighted sum
        total_weight = sum(weights)
        for i, score_dict in enumerate(scores):
            weight = weights[i] / total_weight
            for key, value in score_dict.items():
                weighted_scores[key] += value * weight
        
        return weighted_scores