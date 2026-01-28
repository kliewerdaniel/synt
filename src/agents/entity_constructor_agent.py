"""
Entity Constructor Agent

This module implements an agent for extracting entities and relationships
from input text to build the knowledge graph.
"""

import re
import spacy
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict
import logging


class EntityConstructorAgent:
    """
    Agent for extracting entities and relationships from input text.
    """

    def __init__(self, model_name: str = "en_core_web_sm"):
        """
        Initialize the entity constructor agent.

        Args:
            model_name: Name of the spaCy model to use.
        """
        self.logger = logging.getLogger(__name__)
        
        try:
            # Try to load the spaCy model
            self.nlp = spacy.load(model_name)
            self.logger.info(f"Loaded spaCy model: {model_name}")
        except OSError:
            self.logger.warning(f"SpaCy model {model_name} not found. Using basic regex-based extraction.")
            self.nlp = None

    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extract entities from input text.

        Args:
            text: Input text to extract entities from.

        Returns:
            Dictionary mapping entity types to lists of entities.
        """
        if not text:
            return {}

        entities = defaultdict(list)

        # Use spaCy if available
        if self.nlp:
            doc = self.nlp(text)
            
            # Extract named entities
            for ent in doc.ents:
                entity_type = ent.label_.lower()
                entity_text = ent.text.strip()
                
                if entity_text and len(entity_text) > 1:  # Filter out very short entities
                    entities[entity_type].append(entity_text)

        # Fallback to regex-based extraction
        entities.update(self._extract_with_regex(text))

        # Deduplicate and sort
        for entity_type in entities:
            entities[entity_type] = list(set(entities[entity_type]))
            entities[entity_type].sort()

        self.logger.info(f"Extracted {sum(len(v) for v in entities.values())} entities from {len(entities)} types")
        return dict(entities)

    def _extract_with_regex(self, text: str) -> Dict[str, List[str]]:
        """
        Extract entities using regex patterns as fallback.

        Args:
            text: Input text to extract entities from.

        Returns:
            Dictionary mapping entity types to lists of entities.
        """
        entities = defaultdict(list)

        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            entities['email'].extend(emails)

        # URLs
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        if urls:
            entities['url'].extend(urls)

        # Phone numbers (simple pattern)
        phone_pattern = r'\b(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b'
        phones = re.findall(phone_pattern, text)
        if phones:
            entities['phone'].extend(phones)

        # Dates
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',  # MM/DD/YYYY or similar
            r'\b\d{4}-\d{1,2}-\d{1,2}\b',           # YYYY-MM-DD
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b',  # Month DD, YYYY
        ]
        
        for pattern in date_patterns:
            dates = re.findall(pattern, text, re.IGNORECASE)
            if dates:
                entities['date'].extend(dates)

        # Numbers and percentages
        number_pattern = r'\b\d+(?:\.\d+)?%?\b'
        numbers = re.findall(number_pattern, text)
        if numbers:
            # Separate percentages from regular numbers
            percentages = [n for n in numbers if n.endswith('%')]
            regular_numbers = [n for n in numbers if not n.endswith('%')]
            
            if percentages:
                entities['percentage'].extend(percentages)
            if regular_numbers:
                entities['number'].extend(regular_numbers)

        # Proper nouns (capitalized words)
        proper_noun_pattern = r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b'
        proper_nouns = re.findall(proper_noun_pattern, text)
        
        # Filter out common words and very short ones
        common_words = {'The', 'And', 'But', 'Or', 'For', 'Nor', 'Yet', 'So', 'A', 'An', 'The', 'Is', 'Are', 'Was', 'Were', 'Be', 'Been', 'Being', 'Have', 'Has', 'Had', 'Do', 'Does', 'Did', 'Will', 'Would', 'Should', 'Could', 'Can', 'May', 'Might', 'Must', 'Shall'}
        
        filtered_nouns = [noun for noun in proper_nouns if len(noun) > 2 and noun not in common_words]
        if filtered_nouns:
            entities['proper_noun'].extend(filtered_nouns)

        return entities

    def extract_relationships(self, text: str, entities: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        """
        Extract relationships between entities.

        Args:
            text: Input text.
            entities: Dictionary of extracted entities.

        Returns:
            List of relationship dictionaries.
        """
        relationships = []

        if not entities:
            return relationships

        # Simple relationship extraction based on co-occurrence
        entity_list = []
        for entity_type, entity_names in entities.items():
            for entity_name in entity_names:
                entity_list.append({
                    'name': entity_name,
                    'type': entity_type
                })

        # Find sentences containing multiple entities
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence_entities = []
            for entity in entity_list:
                if entity['name'] in sentence:
                    sentence_entities.append(entity)
            
            # If multiple entities in same sentence, create relationships
            if len(sentence_entities) > 1:
                for i, entity1 in enumerate(sentence_entities):
                    for j, entity2 in enumerate(sentence_entities[i+1:], i+1):
                        relationship = {
                            'source': entity1['name'],
                            'source_type': entity1['type'],
                            'target': entity2['name'],
                            'target_type': entity2['type'],
                            'relationship_type': 'co_occurrence',
                            'context': sentence.strip(),
                            'strength': 1.0
                        }
                        relationships.append(relationship)

        self.logger.info(f"Extracted {len(relationships)} relationships")
        return relationships

    def extract_key_phrases(self, text: str, top_k: int = 10) -> List[str]:
        """
        Extract key phrases from text.

        Args:
            text: Input text.
            top_k: Number of top phrases to return.

        Returns:
            List of key phrases.
        """
        if self.nlp:
            doc = self.nlp(text)
            
            # Extract noun phrases
            phrases = []
            for chunk in doc.noun_chunks:
                phrase = chunk.text.strip()
                if len(phrase) > 2:  # Filter out very short phrases
                    phrases.append(phrase)
            
            # Remove duplicates and sort by frequency
            phrase_counts = {}
            for phrase in phrases:
                phrase_counts[phrase] = phrase_counts.get(phrase, 0) + 1
            
            # Sort by frequency and return top k
            sorted_phrases = sorted(phrase_counts.items(), key=lambda x: x[1], reverse=True)
            return [phrase for phrase, count in sorted_phrases[:top_k]]
        
        else:
            # Fallback: extract phrases based on capitalization and length
            words = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
            return list(set(words))[:top_k]

    def extract_metadata(self, text: str) -> Dict[str, Any]:
        """
        Extract metadata about the text.

        Args:
            text: Input text.

        Returns:
            Dictionary containing metadata.
        """
        metadata = {
            'text_length': len(text),
            'word_count': len(text.split()),
            'sentence_count': len(re.split(r'[.!?]+', text)),
            'language_indicators': self._detect_language_indicators(text),
            'complexity_score': self._calculate_complexity_score(text)
        }
        
        return metadata

    def _detect_language_indicators(self, text: str) -> Dict[str, bool]:
        """
        Detect language and domain indicators.

        Args:
            text: Input text.

        Returns:
            Dictionary of language indicators.
        """
        indicators = {}
        
        # Technical indicators
        tech_words = ['algorithm', 'data', 'model', 'system', 'code', 'programming', 'software', 'hardware']
        indicators['technical'] = any(word in text.lower() for word in tech_words)
        
        # Business indicators
        business_words = ['market', 'company', 'business', 'strategy', 'management', 'finance', 'economy']
        indicators['business'] = any(word in text.lower() for word in business_words)
        
        # Scientific indicators
        scientific_words = ['research', 'study', 'experiment', 'hypothesis', 'theory', 'analysis', 'method']
        indicators['scientific'] = any(word in text.lower() for word in scientific_words)
        
        # Creative indicators
        creative_words = ['design', 'creative', 'innovation', 'idea', 'inspiration', 'art', 'imagination']
        indicators['creative'] = any(word in text.lower() for word in creative_words)
        
        return indicators

    def _calculate_complexity_score(self, text: str) -> float:
        """
        Calculate text complexity score.

        Args:
            text: Input text.

        Returns:
            Complexity score between 0 and 1.
        """
        words = text.split()
        if not words:
            return 0.0
        
        # Average word length
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        # Sentence complexity (average words per sentence)
        sentences = re.split(r'[.!?]+', text)
        sentence_lengths = [len(sentence.split()) for sentence in sentences if sentence.strip()]
        avg_sentence_length = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
        
        # Vocabulary diversity (type-token ratio)
        unique_words = set(words)
        ttr = len(unique_words) / len(words)
        
        # Normalize and combine scores
        word_length_score = min(avg_word_length / 10.0, 1.0)  # Normalize to 0-1
        sentence_length_score = min(avg_sentence_length / 20.0, 1.0)  # Normalize to 0-1
        diversity_score = ttr
        
        # Weighted combination
        complexity = (word_length_score * 0.3) + (sentence_length_score * 0.4) + (diversity_score * 0.3)
        
        return complexity

    def process_text(self, text: str) -> Dict[str, Any]:
        """
        Process text and extract all information.

        Args:
            text: Input text.

        Returns:
            Dictionary containing all extracted information.
        """
        if not text:
            return {}

        self.logger.info("Processing text with entity constructor agent")

        # Extract entities
        entities = self.extract_entities(text)

        # Extract relationships
        relationships = self.extract_relationships(text, entities)

        # Extract key phrases
        key_phrases = self.extract_key_phrases(text)

        # Extract metadata
        metadata = self.extract_metadata(text)

        result = {
            'entities': entities,
            'relationships': relationships,
            'key_phrases': key_phrases,
            'metadata': metadata,
            'processing_timestamp': self._get_timestamp()
        }

        self.logger.info(f"Processed text: {len(entities)} entity types, {len(relationships)} relationships, {len(key_phrases)} key phrases")
        return result

    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + 'Z'