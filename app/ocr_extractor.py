import pytesseract
from PIL import Image
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os, io, json

load_dotenv()
pytesseract.pytesseract.tesseract_cmd = r"C:/Program Files/Tesseract-OCR/tesseract.exe"

openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file!")

llm = ChatOpenAI(model="gpt-4o-mini",temperature=0,api_key=openai_api_key)

TEMPLATE = """
You are an intelligent assistant. Only output JSON and nothing else.
Do **not** include triple backticks (```), no "json" label, no markdown formatting.
Extract the following from the receipt text below:
- amount (float)
- date ("YYYY-MM-DD")
- category (string: Food, Travel, Grocery, Electronics, etc)

Output only raw JSON in this format:
{{"amount": 0.0, "date": "YYYY-MM-DD", "category": "string"}}

Receipt Text:
{text}
"""

def process_bill(file):
    image = Image.open(io.BytesIO(file.read()))
    text = pytesseract.image_to_string(image)

    prompt = ChatPromptTemplate.from_template(TEMPLATE)
    messages = prompt.format_messages(text=text)

    response = llm.invoke(messages)

    # Log the raw response
    if not hasattr(response, "content") or not response.content:
        print("❌ No content returned from OpenAI response!")
        return {"error": "No response from OpenAI", "raw_response": str(response)}

    print("🔍 GPT Response Content:", response.content)

    try:
        result = json.loads(response.content)
        return {
            "amount": result.get("amount", None),
            "date": result.get("date", None),
            "category": result.get("category", None)
        }
    except json.JSONDecodeError as e:
        print("❌ JSON Decode Error:", e)
        return {"error": "Invalid JSON from OpenAI", "raw_response": response.content}
