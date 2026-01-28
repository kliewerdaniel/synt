"""
Evaluation Scorers

This module contains scoring functions for evaluating persona outputs and performance.
Based on the comprehensive metrics implementation in metrics.py.
"""

import re
import math
from typing import Dict, List, Any, Optional, Tuple
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class EvaluationScorers:
    """
    Comprehensive evaluation scoring functions for persona outputs.
    """

    def __init__(self):
        """
        Initialize the evaluation scorers.
        """
        # Initialize TF-IDF for text similarity
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            max_features=1000
        )

    def score_relevance(self, output: str, query: str) -> float:
        """
        Score the relevance of an output to the input query.

        Uses TF-IDF cosine similarity with non-linear transformation to emphasize
        high similarity scores while maintaining a 0-1 range.

        Args:
            output: The generated output text.
            query: The original input query text.

        Returns:
            float: Relevance score between 0 and 1.
        """
        if not query or not output:
            return 0.0
        
        try:
            # Use TF-IDF cosine similarity
            documents = [query, output]
            tfidf_matrix = self.vectorizer.fit_transform(documents)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            # Apply non-linear transformation to emphasize high similarity
            # tanh function maps to [-1, 1], so we scale and shift to [0, 1]
            relevance_score = (math.tanh(similarity * 3.0) + 1) / 2.0
            
            return max(0.0, min(1.0, relevance_score))
            
        except Exception:
            # Fallback to keyword matching
            query_words = set(query.lower().split())
            output_words = set(output.lower().split())
            
            if not query_words:
                return 0.0
            
            overlap = len(query_words.intersection(output_words))
            relevance_score = overlap / len(query_words)
            
            return max(0.0, min(1.0, relevance_score))

    def score_consistency(self, output: str, reference_outputs: List[str]) -> float:
        """
        Score the consistency of an output with reference outputs.

        Calculates similarity with each reference and applies variance penalty
        to reduce impact of outliers, using median similarity for robustness.

        Args:
            output: The generated output text.
            reference_outputs: List of reference outputs for comparison.

        Returns:
            float: Consistency score between 0 and 1.
        """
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

    def score_novelty(self, output: str, existing_outputs: List[str]) -> float:
        """
        Score the novelty of an output compared to existing outputs.

        Calculates dissimilarity with existing outputs and applies novelty bonus
        for creative elements while using maximum dissimilarity to reward truly
        novel content.

        Args:
            output: The generated output text.
            existing_outputs: List of existing outputs for comparison.

        Returns:
            float: Novelty score between 0 and 1.
        """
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

    def score_entity_grounding(self, output: str, entities: List[str]) -> float:
        """
        Score how well the output is grounded in the provided entities.

        Counts entity mentions and applies hallucination detection to penalize
        unsupported claims and overly specific details without proper grounding.

        Args:
            output: The generated output text.
            entities: List of entities that should be grounded in the output.

        Returns:
            float: Entity grounding score between 0 and 1.
        """
        if not entities:
            return 0.5  # Neutral score if no entities
        
        # Count entity mentions in output
        entity_mentions = 0
        total_mentions = 0
        
        for entity in entities:
            # Count mentions (case insensitive, word boundaries)
            mentions = len(re.findall(r'\b' + re.escape(entity.lower()) + r'\b', output.lower()))
            if mentions > 0:
                entity_mentions += 1
            total_mentions += mentions
        
        # Calculate grounding score
        entity_coverage = entity_mentions / len(entities)
        mention_density = total_mentions / max(1, len(output.split()))
        
        # Combine coverage and density
        grounding_score = (entity_coverage * 0.7) + (mention_density * 0.3)
        
        # Apply grounding penalty for hallucinations
        hallucination_penalty = self._detect_hallucinations(output, entities)
        grounding_score = max(0.0, grounding_score - hallucination_penalty)
        
        return max(0.0, min(1.0, grounding_score))

    def _calculate_creative_bonus(self, output: str) -> float:
        """
        Calculate bonus for creative elements in the output.

        Args:
            output: The output text to analyze.

        Returns:
            float: Creative bonus between 0 and 1.
        """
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

    def _detect_hallucinations(self, output: str, entities: List[str]) -> float:
        """
        Detect potential hallucinations in the output.

        Args:
            output: The output text to analyze.
            entities: List of valid entities for grounding.

        Returns:
            float: Hallucination penalty between 0 and 0.5.
        """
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

    def evaluate_comprehensive(self, output: str, query: str, 
                             reference_outputs: List[str] = None,
                             existing_outputs: List[str] = None,
                             entities: List[str] = None) -> Dict[str, float]:
        """
        Perform comprehensive evaluation with all scoring functions.

        Args:
            output: The generated output text.
            query: The original input query.
            reference_outputs: List of reference outputs for consistency scoring.
            existing_outputs: List of existing outputs for novelty scoring.
            entities: List of entities for grounding scoring.

        Returns:
            Dict: Dictionary containing all metric scores.
        """
        reference_outputs = reference_outputs or []
        existing_outputs = existing_outputs or []
        entities = entities or []

        # Calculate individual metrics
        relevance_score = self.score_relevance(output, query)
        consistency_score = self.score_consistency(output, reference_outputs)
        novelty_score = self.score_novelty(output, existing_outputs)
        grounding_score = self.score_entity_grounding(output, entities)
        
        # Calculate weighted overall score
        weights = {
            'relevance': 0.4,
            'consistency': 0.3,
            'novelty': 0.2,
            'grounding': 0.1
        }
        
        overall_score = (
            relevance_score * weights['relevance'] +
            consistency_score * weights['consistency'] +
            novelty_score * weights['novelty'] +
            grounding_score * weights['grounding']
        )
        
        return {
            'relevance': relevance_score,
            'consistency': consistency_score,
            'novelty': novelty_score,
            'grounding': grounding_score,
            'overall_score': overall_score,
            'weights': weights
        }


# Backward compatibility functions
def score_relevance(output: str, query: str) -> float:
    """Backward compatibility function for relevance scoring."""
    scorer = EvaluationScorers()
    return scorer.score_relevance(output, query)

def score_consistency(output: str, reference_outputs: List[str]) -> float:
    """Backward compatibility function for consistency scoring."""
    scorer = EvaluationScorers()
    return scorer.score_consistency(output, reference_outputs)

def score_novelty(output: str, existing_outputs: List[str]) -> float:
    """Backward compatibility function for novelty scoring."""
    scorer = EvaluationScorers()
    return scorer.score_novelty(output, existing_outputs)

def score_entity_grounding(output: str, entities: List[str]) -> float:
    """Backward compatibility function for entity grounding scoring."""
    scorer = EvaluationScorers()
    return scorer.score_entity_grounding(output, entities)
