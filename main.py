from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
import easyocr
from googletrans import Translator
import io
from PIL import Image
import numpy as np

app = FastAPI(title="Manga Translation API")

# Autoriser les connexions depuis l'extérieur (votre future application mobile)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("⏳ Chargement des modèles OCR...")
reader = easyocr.Reader(['en', 'ja']) # Prêt pour l'anglais et le japonais
translator = Translator()
print("✅ Modèles prêts !")

@app.get("/")
def read_root():
    return {"status": "L'API de traduction de manga est en ligne et fonctionnelle !"}

@app.post("/api/v1/translate")
async def translate_manga_page(
    file: UploadFile = File(...), 
    target_lang: str = Form("fr")
):
    """
    Reçoit une image de manga, détecte le texte, le traduit et renvoie les coordonnées.
    """
    # 1. Lire l'image envoyée par le téléphone
    contents = await file.read()
    image = Image.open(io.BytesIO(contents)).convert("RGB")
    image_np = np.array(image)

    # 2. Détection du texte (OCR)
    results = reader.readtext(image_np)

    translations = []
    for bbox, text, confidence in results:
        # On ne garde que les textes détectés avec une confiance supérieure à 30%
        if confidence > 0.3:
            try:
                translated_text = translator.translate(text, dest=target_lang).text
            except Exception:
                translated_text = text # En cas d'erreur de réseau de traduction

            # Convertir les coordonnées pour le JSON
            box_coords = [[int(pt[0]), int(pt[1])] for pt in bbox]

            translations.append({
                "original_text": text,
                "translated_text": translated_text,
                "confidence": round(float(confidence), 2),
                "bounding_box": box_coords
            })

    return {
        "status": "success",
        "total_bubbles_found": len(translations),
        "target_language": target_lang,
        "data": translations
    }