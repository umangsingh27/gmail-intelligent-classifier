import json
from typing import Dict, Any
from openai import OpenAI
from .config import settings, EmailCategory
from .logger import logger

class LLMEngine:
    def __init__(self):
        if settings.LLM_API_KEY:
            self.client = OpenAI(
                base_url=settings.LLM_BASE_URL,
                api_key=settings.LLM_API_KEY,
            )
            self.model = settings.LLM_MODEL_NAME
        else:
            self.client = None
            logger.warning("LLM_API_KEY not found. Classification will fail or return errors.")

    def _construct_prompt(self, email_data: Dict[str, Any]) -> str:
        categories = [e.value for e in EmailCategory]
        
        return f"""
        You are an intelligent email classification assistant.
        Your task is to classify the following email into exactly one of these categories:
        {json.dumps(categories, indent=2)}
        
        EMAIL CONTENT:
        Subject: {email_data.get('subject')}
        Sender: {email_data.get('sender')}
        Body Snippet: {email_data.get('body')[:2000]}... [truncated]
        
        INSTRUCTIONS:
        1. Analyze the intent, tone, and content.
        2. Identify if it is Spam, Phishing, or Scam first.
        3. Assign the most appropriate category.
        4. Return the result in STRICT JSON format:
        {{
            "category": "String (must be one of the enums)",
            "confidence": Float (0.0 to 1.0),
            "reasoning": "Short explanation"
        }}
        """

    def classify_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Classifies the email using the LLM via OpenRouter.
        """
        msg_id = email_data.get('id', 'unknown')
        if not self.client:
            logger.warning(f"LLM Client not configured for message {msg_id}. Skipping real classification.")
            return {
                "category": EmailCategory.SYSTEM_NOTIFICATIONS.value,
                "confidence": 0.0,
                "reasoning": "Mock classification - API Key missing"
            }

        logger.info(f"Initiating classification for message {msg_id} using {self.model}...")
        prompt = self._construct_prompt(email_data)
        
        try:
            logger.debug(f"Sending prompt to OpenRouter API (approx {len(prompt)} characters)...")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that outputs strict JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            logger.info(f"Received response from LLM for {msg_id}. Content length: {len(content) if content else 0}")
            logger.debug(f"Raw LLM Response: {content}")
            
            try:
                result = json.loads(content)
                category = result.get('category')
                confidence = result.get('confidence', 0.0)
                reasoning = result.get('reasoning', 'No reasoning provided')
                
                logger.info(f"Classification result for {msg_id}: Category='{category}', Confidence={confidence}")
                logger.info(f"LLM Reasoning: {reasoning}")

                if category not in [e.value for e in EmailCategory]:
                    logger.error(f"LLM returned an UNKNOWN category: '{category}'. Validating against taxonomy failed.")
                
                return result
            except json.JSONDecodeError as je:
                logger.error(f"Critical: Failed to decode JSON from LLM response for {msg_id}. Error: {je}")
                return {
                    "category": EmailCategory.SYSTEM_NOTIFICATIONS.value,
                    "confidence": 0.0,
                    "reasoning": f"JSON Parsing Error: {je}"
                }

        except Exception as e:
            logger.error(f"Unexpected API error during classification of {msg_id}: {e}")
            return None
