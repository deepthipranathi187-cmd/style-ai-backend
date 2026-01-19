from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import openai
import requests
import base64
import os

# ===== API KEYS FROM ENVIRONMENT =====
openai.api_key = os.environ.get("OPENAI_API_KEY")
PINTEREST_TOKEN = os.environ.get("PINTEREST_TOKEN")
SERPAPI_KEY = os.environ.get("SERPAPI_KEY")
# ====================================

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def image_to_base64(file):
    return base64.b64encode(file).decode("utf-8")

@app.post("/analyze")
async def analyze_clothing(image: UploadFile = File(...)):
    img_bytes = await image.read()
    img_b64 = image_to_base64(img_bytes)

    response = openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Identify the clothing item and generate concise styling search keywords."
                    },
                    {
                        "type": "image_url",
                        "image_url": f"data:image/jpeg;base64,{img_b64}"
                    }
                ]
            }
        ]
    )

    query = response.choices[0].message.content
    return {"query": query}


def pinterest_search(query):
    url = "https://api.pinterest.com/v5/search/pins"
    headers = {
        "Authorization": f"Bearer {PINTEREST_TOKEN}"
    }
    params = {
        "query": query,
        "page_size": 6
    }

    res = requests.get(url, headers=headers, params=params)
    data = res.json()

    results = []
    for pin in data.get("items", []):
        results.append({
            "image": pin["media"]["images"]["original"]["url"],
            "source_url": pin.get("link") or pin.get("url"),
            "source": "Pinterest"
        })
    return results


def instagram_search(query):
    params = {
        "engine": "google_images",
        "q": f"{query} outfit styling site:instagram.com",
        "api_key": SERPAPI_KEY
    }

    res = requests.get("https://serpapi.com/search", params=params)
    data = res.json()

    results = []
    for img in data.get("images_results", [])[:6]:
        results.append({
            "image": img["thumbnail"],
            "source_url": img["link"],
            "source": "Instagram"
        })
    return results


@app.get("/styles")
def get_styles(query: str):
    pinterest = pinterest_search(query)
    instagram = instagram_search(query)
    return pinterest + instagram
