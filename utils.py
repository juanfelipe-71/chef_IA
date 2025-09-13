import os
import json
import logging
import google.generativeai as genai
from tavily import TavilyClient
from dotenv import load_dotenv
from gtts import gTTS
import io

# Configurar logging
logging.basicConfig(
    filename='chef_ai.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Cargar variables de entorno
load_dotenv()

# Configurar APIs
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def get_structured_recipe(image, meal_type):
    """
    Genera una receta estructurada en formato JSON utilizando Gemini.
    """
    logging.info(f"Generando receta para tipo de comida: {meal_type}")
    model = genai.GenerativeModel('gemini-1.5-flash')

    prompt = f"""
    Eres un chef experto en IA. Analiza la imagen de los ingredientes proporcionada.
    Tu tarea es crear una receta creativa y deliciosa que sea específicamente un "{meal_type}". Esta es una restricción estricta y obligatoria. La receta DEBE ser un "{meal_type}".

    Sigue estas instrucciones estrictamente:
    1.  **Identifica Ingredientes:** Primero, lista TODOS los ingredientes que puedas identificar en la imagen.
    2.  **Crea una Receta:** Basándote en una selección de esos ingredientes, crea una receta completa.
    3.  **Instrucciones Detalladas:** Para la sección 'instructions', escribe cada paso de la manera más descriptiva y clara posible, como si se lo estuvieras explicando a un principiante. Incluye detalles sobre temperaturas, texturas, tiempos y consejos de preparación en cada paso.
    4.  **Formato de Salida:** Responde ÚNICAMENTE con un objeto JSON. No incluyas texto antes o después del JSON.
        El JSON debe tener la siguiente estructura exacta:
        {{
          "recipe_name": "Nombre del Plato",
          "description": "Una descripción breve y apetitosa del plato.",
          "prep_time": "X minutes",
          "cook_time": "Y minutes",
          "servings": "Z",
          "category": "Saludable",
          "difficulty": "Fácil",
          "detected_ingredients": [
            {{ "name": "Ingrediente 1 detectado", "quantity": "Descripción de la cantidad vista" }},
            {{ "name": "Ingrediente 2 detectado", "quantity": "Descripción de la cantidad vista" }}
          ],
          "recipe_ingredients": [
            {{ "name": "Ingrediente A para la receta", "quantity": "Cantidad necesaria" }},
            {{ "name": "Ingrediente B para la receta", "quantity": "Cantidad necesaria" }}
          ],
          "instructions": [
            "Paso 1 de la preparación, muy detallado.",
            "Paso 2 de la preparación, muy detallado.",
            "Paso 3 de la preparación, muy detallado."
          ],
          "pro_tips": [
            "Un consejo profesional.",
            "Otro consejo profesional."
          ],
          "nutritional_benefits": [
            "Beneficio nutricional 1.",
            "Beneficio nutricional 2."
          ]
        }}
    """

    try:
        response = model.generate_content([prompt, image])
        logging.info("Respuesta de Gemini obtenida exitosamente")

        def sanitize_recipe_data(recipe_data):
            """Sanitiza los datos de la receta para asegurar tipos correctos."""
            if not isinstance(recipe_data, dict):
                return None

            # Asegurar que campos de texto sean strings
            text_fields = ['recipe_name', 'description', 'prep_time', 'cook_time', 'category', 'difficulty']
            for field in text_fields:
                if field in recipe_data and not isinstance(recipe_data[field], str):
                    recipe_data[field] = str(recipe_data[field])

            # Asegurar que servings sea int o str
            if 'servings' in recipe_data:
                if isinstance(recipe_data['servings'], str):
                    try:
                        recipe_data['servings'] = int(recipe_data['servings'])
                    except ValueError:
                        recipe_data['servings'] = 1
                elif not isinstance(recipe_data['servings'], int):
                    recipe_data['servings'] = 1

            # Asegurar que listas sean listas
            list_fields = ['detected_ingredients', 'recipe_ingredients', 'instructions', 'pro_tips', 'nutritional_benefits']
            for field in list_fields:
                if field in recipe_data and not isinstance(recipe_data[field], list):
                    recipe_data[field] = []

            return recipe_data

        # Limpiar la respuesta para asegurar que sea un JSON válido
        json_text = response.text.strip().replace("```json", "").replace("```", "")
        recipe_data = json.loads(json_text)
        recipe_data = sanitize_recipe_data(recipe_data)
        logging.info(f"Receta generada: {recipe_data['recipe_name']}")
        return recipe_data
    except (json.JSONDecodeError, IndexError, KeyError, TypeError, ValueError) as e:
        logging.error(f"Error al procesar respuesta: {e}")
        logging.error(f"Respuesta recibida: {response.text}")
        return None
    except Exception as e:
        logging.error(f"Error inesperado en get_structured_recipe: {e}")
        return None

def get_recipe_image(recipe_name):
    """
    Busca una imagen para la receta usando Tavily.
    """
    logging.info(f"Buscando imagen para receta: {recipe_name}")
    try:
        response = tavily.search(query=f"Foto de un plato de {recipe_name}", search_depth="advanced", include_images=True, max_results=1)
        if response.get('images'):
            image_url = response['images'][0]
            logging.info(f"Imagen encontrada: {image_url}")
            return image_url
        else:
            logging.warning(f"No se encontraron imágenes para: {recipe_name}")
            return None
    except Exception as e:
        logging.error(f"Error al buscar imagen: {e}")
        return None

def text_to_speech(text, voice_style='Adulto'):
    """
    Convierte texto a voz usando gTTS con estilos personalizables.
    """
    logging.info(f"Generando audio TTS con estilo: {voice_style}, longitud del texto: {len(text)}")
    try:
        # Configurar slow según el estilo para simular voces más reales
        if voice_style == 'Borracho':
            slow = True  # Más lento, arrastrando
        elif voice_style == 'Bebé':
            slow = True  # Más lento, tierno
        elif voice_style == 'Niño':
            slow = False  # Normal, pero con tono más alto en percepción
        else:  # Adulto
            slow = False  # Normal

        # gTTS tiene límite de ~5000 caracteres
        max_chars = 4000
        if len(text) > max_chars:
            chunks = [text[i:i+max_chars] for i in range(0, len(text), max_chars)]
            audio_buffers = []
            for i, chunk in enumerate(chunks):
                logging.info(f"Procesando chunk {i+1}/{len(chunks)}")
                tts = gTTS(text=chunk, lang='es', slow=slow)
                buffer = io.BytesIO()
                tts.write_to_fp(buffer)
                audio_buffers.append(buffer.getvalue())
            # Combinar audios
            combined = b''.join(audio_buffers)
            logging.info("Audio TTS generado exitosamente con chunks")
            return combined
        else:
            tts = gTTS(text=text, lang='es', slow=slow)
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            logging.info("Audio TTS generado exitosamente")
            return audio_buffer.getvalue()
    except Exception as e:
        logging.error(f"Error en TTS: {e}")
        return None