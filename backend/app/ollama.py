
import requests

from .config import (
    OLLAMA_BASE_URL,
    CHAT_MODEL,
    EMBED_MODEL
)


def generate(messages, temperature=0.1):

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",

        json={
            "model": CHAT_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        },

        timeout=180
    )

    response.raise_for_status()

    return response.json()["message"]["content"]


def generate_embedding(texts):

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",

        json={
            "model": EMBED_MODEL,
            "input": texts
        },

        timeout=180
    )

    response.raise_for_status()

    return response.json()["embeddings"]


def check_ollama():

    response = requests.get(
        f"{OLLAMA_BASE_URL}/api/tags",
        timeout=5
    )

    response.raise_for_status()

    return response.json()
