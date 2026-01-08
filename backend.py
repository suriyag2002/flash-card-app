from flask import Flask, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv
import json
import re
from groq import Groq

load_dotenv()

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "https://vishnupriya-flash-card-app.netlify.app"
        ]
    }
})

# ---- Health check route (IMPORTANT for Render) ----
@app.route("/")
def health():
    return "Flashcards API is running", 200


# ---- Groq setup ----
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in environment variables")

client = Groq(api_key=groq_api_key)

generated_words = set()


@app.route("/api/flashcards", methods=["GET"])
def get_flashcards():
    try:
        excluded_words = [
            "however", "moreover", "therefore", "meanwhile", "nevertheless",
            "furthermore", "additionally", "conversely", "hence", "thus",
            "consequently", "subsequently", "alternatively", "instead",
            "otherwise", "similarly", "likewise", "as a result",
            "in conclusion", "in summary"
        ]

        all_excluded = excluded_words + list(generated_words)

        prompt = f"""
Generate exactly 5 English linking words (conjunctions, transitional words, connectives)
that are ABSOLUTELY NOT in this list:
{', '.join(all_excluded)}

CRITICAL:
- Do NOT repeat any excluded word
- Make them diverse (contrast, addition, result, time, conclusion)
- Return ONLY valid JSON
- No markdown, no backticks, no explanation

Format:
[
  {{"word":"although","meaning":"introduces contrast","example":"Although it was raining, we went out."}},
  {{"word":"also","meaning":"adds information","example":"She is smart; also, she is kind."}},
  {{"word":"so","meaning":"shows result","example":"It was late, so we left."}},
  {{"word":"afterward","meaning":"refers to later time","example":"We ate dinner; afterward, we watched a movie."}},
  {{"word":"to sum up","meaning":"gives a conclusion","example":"To sum up, the plan worked."}}
]
"""

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[{"role": "user", "content": prompt}],
            max_completion_tokens=1500
        )

        raw = response.choices[0].message.content.strip()
        print("RAW AI OUTPUT:\n", raw)

        # Clean possible markdown
        raw = re.sub(r"```json\s*", "", raw)
        raw = re.sub(r"```\s*", "", raw).strip()

        flashcards = json.loads(raw)

        if not isinstance(flashcards, list) or len(flashcards) != 5:
            return jsonify({"error": "Invalid response format"}), 500

        for card in flashcards:
            if not all(k in card for k in ("word", "meaning", "example")):
                return jsonify({"error": "Missing required fields"}), 500
            generated_words.add(card["word"].lower())

        return jsonify(flashcards)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ---- Render-compatible run block ----
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
