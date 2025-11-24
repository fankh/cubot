"""
Token Counter Utility - Simple Version for Python 3.6
"""

class TokenCounter:
    def __init__(self, model="gemini-pro"):
        self.model_name = model
    
    def count_tokens(self, text):
        """
        Estimate token count (1.2 tokens per word average for Gemini)
        """
        if not text:
            return 0
        # Gemini uses approximately 1.2 tokens per word
        return int(len(text.split()) * 1.2)
