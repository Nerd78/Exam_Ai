"""JSON extraction and repair utilities."""

import json
import re
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class JSONRepair:
    """Utilities for repairing and extracting JSON from LLM responses."""
    
    @staticmethod
    def repair_json(text: str) -> str:
        """Repair common JSON formatting issues from LLM responses."""
        # Fix triple-quoted strings (from phi model) -> regular escaped strings
        # Replace """ ... """ with " ... " and escape internal newlines
        text = re.sub(r'"""([^"]*)"""', lambda m: '"' + m.group(1).replace('\n', ' ').replace('"', '\\"') + '"', text)
        
        # Fix missing commas between "value"\n"key"
        text = re.sub(r'"\s*\n\s*"', '",\n"', text)
        
        # Fix trailing commas before } or ]
        text = re.sub(r',\s*([}\]])', r'\1', text)
        
        # Fix single-quoted strings -> double quotes
        text = re.sub(r"'([^']*)'", r'"\1"', text)
        
        # Fix duplicate double quotes
        text = re.sub(r'""([^"]*)""', r'"\1"', text)
        
        # Fix unquoted keys (common in LLM output)
        text = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', text)
        
        # Fix newlines inside quoted strings (convert to space)
        text = re.sub(r'"([^"]*\n[^"]*)"', lambda m: '"' + m.group(1).replace('\n', ' ') + '"', text)
        
        return text
    
    @staticmethod
    def try_parse(text: str) -> Optional[Dict[str, Any]]:
        """Try to parse JSON, return None if fails."""
        try:
            return json.loads(text)
        except (json.JSONDecodeError, ValueError) as e:
            logger.debug(f"JSON parse error: {e}")
            return None
    
    @staticmethod
    def extract_json(response: str) -> Dict[str, Any]:
        """Extract and parse JSON from LLM response with progressive strategies."""
        
        text = response.strip()
        
        # Strategy 1: Direct parse
        result = JSONRepair.try_parse(text)
        if result:
            logger.debug("JSON parsed directly")
            return result
        
        # Strategy 2: Repair then parse
        repaired = JSONRepair.repair_json(text)
        result = JSONRepair.try_parse(repaired)
        if result:
            logger.debug("JSON parsed after repair")
            return result
        
        # Strategy 3: Extract JSON block, then parse
        match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if match:
            raw = match.group()
            result = JSONRepair.try_parse(raw)
            if result:
                logger.debug("JSON extracted and parsed from block")
                return result
            
            repaired = JSONRepair.repair_json(raw)
            result = JSONRepair.try_parse(repaired)
            if result:
                logger.debug("JSON extracted, repaired, and parsed from block")
                return result
        
        logger.warning(f"Could not extract JSON from response: {text[:200]}")
        return {}
