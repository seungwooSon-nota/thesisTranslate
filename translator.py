import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Translator:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set.")
        self.client = OpenAI(api_key=self.api_key)

    def translate_text(self, text):
        """Translates text to Korean using OpenAI API."""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a professional translator. Translate the following academic text into natural, blog-style Korean. Maintain the original meaning but make it easy to read. Do not translate technical terms if they are commonly used in English in the field, or provide the Korean translation with the English term in parentheses."},
                    {"role": "user", "content": text}
                ],
                temperature=0.3
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Error translating text: {e}")
            return text  # Return original text on failure
