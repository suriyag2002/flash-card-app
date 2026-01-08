from flask import Flask, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv
import json
import re
from groq import Groq

load_dotenv()

app = Flask(__name__)
CORS(app)

groq_api_key = os.getenv('GROQ_API_KEY')
if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=groq_api_key)

generated_words = set()


@app.route('/api/flashcards', methods=['GET'])
def get_flashcards():
    try:
        import random
        
        # Exclude both common words and previously generated words
        excluded_words = ["however", "moreover", "therefore", "meanwhile", "nevertheless", "furthermore", "additionally", "conversely", "hence", "thus", "consequently", "subsequently", "alternatively", "instead", "otherwise", "similarly", "likewise", "as a result", "in conclusion", "in summary"]
        all_excluded = excluded_words + list(generated_words)
        
        prompt = f"""Generate exactly 5 English linking words (conjunctions, transitional words, connectives) that are ABSOLUTELY NOT in this list: {', '.join(all_excluded)}

CRITICAL: Do NOT repeat any word from the excluded list above.

Make them diverse - include contrast words, addition words, result words, time-related words, and conclusion words mixed together.

Return ONLY valid JSON array with no markdown, no backticks, no explanation, no extra text. Example format:
[
  {{"word": "although", "meaning": "introduces a contrasting idea", "example": "Although it was raining, we decided to go hiking."}},
  {{"word": "also", "meaning": "adds additional information", "example": "She speaks French; also, she knows Spanish."}},
  {{"word": "so", "meaning": "indicates a result or consequence", "example": "The road was icy, so the driver slowed down."}},
  {{"word": "afterward", "meaning": "refers to a later time", "example": "We finished the meeting; afterward, we went for coffee."}},
  {{"word": "to sum up", "meaning": "provides a concluding statement", "example": "To sum up, the project was a success."}}
]

Generate 5 BRAND NEW linking words NOW. Return ONLY the JSON array."""

        message = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            max_tokens=1500,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.choices[0].message.content.strip()
        print(f"Raw response: {response_text}")
        
        # Remove markdown code blocks if present
        response_text = re.sub(r'```json\s*', '', response_text)
        response_text = re.sub(r'```\s*', '', response_text)
        response_text = response_text.strip()

        print(f"Cleaned response: {response_text}")

        flashcards = json.loads(response_text)

        if not isinstance(flashcards, list) or len(flashcards) != 5:
            print(f"Invalid format - got {len(flashcards)} items")
            return jsonify({"error": "Invalid response format"}), 500

        for card in flashcards:
            if not all(key in card for key in ['word', 'meaning', 'example']):
                print(f"Missing fields in card: {card}")
                return jsonify({"error": "Missing required fields"}), 500

        # Add these words to the generated set to avoid repetition
        for card in flashcards:
            generated_words.add(card['word'].lower())

        print(f"Success! Returning {len(flashcards)} cards")
        print(f"Total unique words generated so far: {len(generated_words)}")
        return jsonify(flashcards)

    except json.JSONDecodeError as e:
        print(f"JSON error: {str(e)}")
        return jsonify({"error": f"JSON parsing error: {str(e)}"}), 500
    except Exception as e:
        print(f"General error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)