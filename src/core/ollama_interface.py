"""
Ollama Integration Layer

This module provides the interface to the local Ollama model for inference.
It handles prompt construction, model calls, and response processing.
"""

import requests
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class OllamaResponse:
    """Response from Ollama API."""
    content: str
    model: str
    prompt_eval_count: int
    eval_count: int
    eval_duration: int
    load_duration: int
    total_duration: int


class OllamaInterface:
    """
    Interface to the local Ollama model.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Ollama interface.

        Args:
            config: Configuration dictionary with model settings.
        """
        self.config = config
        self.api_endpoint = config.get('api_endpoint', 'http://localhost:11434')
        self.model_name = config.get('model_name', 'llama3.2')
        self.temperature = config.get('temperature', 0.1)
        self.max_tokens = config.get('max_tokens', 2000)
        self.seed = config.get('seed', 42)
        self.top_p = config.get('top_p', 0.9)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Ollama interface initialized with model: {self.model_name}")

    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Generate a response from the Ollama model.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system prompt to guide the model.

        Returns:
            Generated response string.
        """
        try:
            # Build the request payload
            payload = self._build_payload(prompt, system_prompt)
            
            # Make the API call
            response = self._make_api_call(payload)
            
            # Process the response
            result = self._process_response(response)
            
            self.logger.info(f"Generated response with {result.eval_count} tokens")
            return result.content
            
        except Exception as e:
            self.logger.error(f"Failed to generate response: {e}")
            return f"Error generating response: {str(e)}"

    def _build_payload(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Build the payload for the Ollama API call.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system prompt.

        Returns:
            Dictionary containing the API payload.
        """
        messages = []
        
        # Add system prompt if provided
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Add user prompt
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        payload = {
            "model": self.model_name,
            "messages": messages,
            "options": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "seed": self.seed,
                "num_predict": self.max_tokens
            },
            "stream": False
        }
        
        return payload

    def _make_api_call(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make the API call to Ollama.

        Args:
            payload: The request payload.

        Returns:
            Dictionary containing the API response.
        """
        url = f"{self.api_endpoint}/api/chat"
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=120  # 2 minute timeout
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed: {e}")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON response: {e}")
            raise

    def _process_response(self, response: Dict[str, Any]) -> OllamaResponse:
        """
        Process the Ollama API response.

        Args:
            response: The raw API response.

        Returns:
            OllamaResponse object.
        """
        try:
            message = response.get('message', {})
            content = message.get('content', '')
            
            # Extract timing and token information
            prompt_eval_count = response.get('prompt_eval_count', 0)
            eval_count = response.get('eval_count', 0)
            eval_duration = response.get('eval_duration', 0)
            load_duration = response.get('load_duration', 0)
            total_duration = response.get('total_duration', 0)
            
            return OllamaResponse(
                content=content,
                model=response.get('model', self.model_name),
                prompt_eval_count=prompt_eval_count,
                eval_count=eval_count,
                eval_duration=eval_duration,
                load_duration=load_duration,
                total_duration=total_duration
            )
            
        except Exception as e:
            self.logger.error(f"Failed to process response: {e}")
            raise

    def check_model_availability(self) -> bool:
        """
        Check if the specified model is available.

        Returns:
            True if model is available, False otherwise.
        """
        try:
            url = f"{self.api_endpoint}/api/tags"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            models = response.json().get('models', [])
            available_models = [model['name'] for model in models]
            
            if self.model_name in available_models:
                self.logger.info(f"Model {self.model_name} is available")
                return True
            else:
                self.logger.warning(f"Model {self.model_name} not found. Available models: {available_models}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to check model availability: {e}")
            return False

    def list_available_models(self) -> List[str]:
        """
        List all available models.

        Returns:
            List of available model names.
        """
        try:
            url = f"{self.api_endpoint}/api/tags"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            models = response.json().get('models', [])
            return [model['name'] for model in models]
            
        except Exception as e:
            self.logger.error(f"Failed to list available models: {e}")
            return []

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the current model.

        Returns:
            Dictionary containing model information.
        """
        try:
            url = f"{self.api_endpoint}/api/show"
            payload = {"name": self.model_name}
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            self.logger.error(f"Failed to get model info: {e}")
            return {}

    def generate_with_constraints(self, prompt: str, max_tokens: Optional[int] = None, 
                                temperature: Optional[float] = None) -> str:
        """
        Generate response with specific constraints.

        Args:
            prompt: The user prompt.
            max_tokens: Maximum tokens to generate (overrides config).
            temperature: Temperature for generation (overrides config).

        Returns:
            Generated response string.
        """
        original_max_tokens = self.max_tokens
        original_temperature = self.temperature
        
        try:
            if max_tokens is not None:
                self.max_tokens = max_tokens
            if temperature is not None:
                self.temperature = temperature
            
            return self.generate_response(prompt)
            
        finally:
            # Restore original values
            self.max_tokens = original_max_tokens
            self.temperature = original_temperature

    def batch_generate(self, prompts: List[str], system_prompt: Optional[str] = None) -> List[str]:
        """
        Generate responses for multiple prompts.

        Args:
            prompts: List of prompts to generate responses for.
            system_prompt: Optional system prompt for all prompts.

        Returns:
            List of generated responses.
        """
        responses = []
        
        for i, prompt in enumerate(prompts):
            self.logger.info(f"Processing prompt {i+1}/{len(prompts)}")
            try:
                response = self.generate_response(prompt, system_prompt)
                responses.append(response)
            except Exception as e:
                self.logger.error(f"Failed to generate response for prompt {i+1}: {e}")
                responses.append(f"Error generating response: {str(e)}")
        
        return responses

    def validate_configuration(self) -> bool:
        """
        Validate the Ollama configuration.

        Returns:
            True if configuration is valid, False otherwise.
        """
        try:
            # Check if Ollama server is reachable
            response = requests.get(f"{self.api_endpoint}/api/tags", timeout=5)
            response.raise_for_status()
            
            # Check if model exists
            return self.check_model_availability()
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False