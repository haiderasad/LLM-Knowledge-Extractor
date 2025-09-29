import openai
import json
import os
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class LLMService:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        self.client = openai.OpenAI(api_key=self.api_key)
    
    def analyze_text(self, text: str) -> Dict:
        """
        Use OpenAI to generate summary and extract metadata.
        Returns dict with summary, title, topics, and sentiment.
        """
        if not text or not text.strip():
            raise ValueError("Empty text provided")
        
        try:
            system_prompt = """You are a text analysis assistant. Analyze the given text and provide:
1. A 1-2 sentence summary
2. An appropriate title (if not obvious, create one)
3. Three key topics
4. Overall sentiment (positive, neutral, or negative)

Return your response as valid JSON with this exact structure:
{
    "summary": "your 1-2 sentence summary here",
    "title": "extracted or generated title",
    "topics": ["topic1", "topic2", "topic3"],
    "sentiment": "positive|neutral|negative"
}"""

            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Analyze this text:\n\n{text[:3000]}"}
                ],
                temperature=0.3,
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            
            if "topics" not in result:
                result["topics"] = []
            result["topics"] = result["topics"][:3]
            
            if "sentiment" not in result or result["sentiment"] not in ["positive", "neutral", "negative"]:
                result["sentiment"] = "neutral"
            
            return result
            
        except openai.APIError as e:
            raise Exception(f"OpenAI API error: {str(e)}")
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse LLM response as JSON: {str(e)}")
        except Exception as e:
            raise Exception(f"Unexpected error during LLM analysis: {str(e)}")
    
    def mock_analyze(self, text: str) -> Dict:
        """Fallback mock analysis for testing without API calls."""
        words = text.split()
        return {
            "summary": f"This text discusses various topics in approximately {len(words)} words.",
            "title": "Analysis of Provided Text",
            "topics": ["general", "content", "analysis"],
            "sentiment": "neutral"
        }