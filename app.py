import streamlit as st
from PIL import Image
import utils
import os

st.set_page_config(layout="centered")

def main():
    st.image(os.path.join(os.path.dirname(__file__), "logo.png"), width=200)
    st.title("Chef AI 🍳")
    st.subheader("Sube una foto de tus ingredientes y descubre una receta increíble.")

    st.divider()

    uploaded_file = st.file_uploader(
        "Arrastra y suelta una imagen aquí o haz clic para seleccionar",
        type=["jpg", "png", "jpeg"]
    )

    meal_type = st.selectbox(
        "¿Para qué comida buscas una receta?",
        ("Desayuno", "Almuerzo", "Cena", "Postre", "Snack")
    )

    voice_style = st.selectbox(
        "Elige el estilo de voz para la lectura:",
        ("Adulto", "Niño", "Bebé", "Borracho")
    )
    st.session_state.voice_style = voice_style

    submit_button = st.button("Generar Receta")

    if submit_button and uploaded_file is not None:
        image = Image.open(uploaded_file)

        with st.spinner("Creando una receta única para ti... 👨‍🍳"):
            recipe_data = utils.get_structured_recipe(image, meal_type)

            if recipe_data:
                st.session_state.recipe_data = recipe_data
                recipe_image_url = utils.get_recipe_image(recipe_data["recipe_name"])
                st.session_state.recipe_image_url = recipe_image_url

    elif submit_button and uploaded_file is None:
        st.warning("Por favor, sube una imagen primero.")

    # Mostrar la receta si existe en session_state
    if 'recipe_data' in st.session_state:
        recipe_data = st.session_state.recipe_data
        recipe_image_url = st.session_state.get('recipe_image_url')

        if recipe_image_url:
            st.image(recipe_image_url, caption=recipe_data["recipe_name"], use_container_width=True)

        st.header(recipe_data["recipe_name"])
        st.write(recipe_data["description"])

        meta_cols = st.columns(5)
        with meta_cols[0]:
            st.info(f"**Prep:**\n{recipe_data['prep_time']}")
        with meta_cols[1]:
            st.info(f"**Cook:**\n{recipe_data['cook_time']}")
        with meta_cols[2]:
            st.info(f"**Servings:**\n{recipe_data['servings']}")
        with meta_cols[3]:
            st.info(f"**Category:**\n{recipe_data['category']}")
        with meta_cols[4]:
            st.success(f"**{recipe_data['difficulty']}**")

        st.divider()

        st.subheader("🛒 Ingredientes")
        for ing in recipe_data["recipe_ingredients"]:
            st.checkbox(f"**{ing['quantity']}** {ing['name']}")

        st.divider()

        st.subheader("👨‍🍳 Instrucciones")
        for i, step in enumerate(recipe_data["instructions"]):
            st.markdown(f"**Paso {i+1}:** {step}")

        st.divider()

        # Preparar texto para TTS
        ingredients_text = "Ingredientes: " + ", ".join([f"{ing['quantity']} {ing['name']}" for ing in recipe_data["recipe_ingredients"]])
        instructions_text = "Instrucciones: " + " ".join([f"Paso {i+1}: {step}" for i, step in enumerate(recipe_data["instructions"])])
        tts_text = ingredients_text + ". " + instructions_text

        # Botón Hablar
        if st.button("Hablar"):
            with st.spinner("Generando audio..."):
                audio_bytes = utils.text_to_speech(tts_text, st.session_state.get('voice_style', 'Adulto'))
                if audio_bytes:
                    st.session_state.audio_bytes = audio_bytes

        # Mostrar audio si existe
        if 'audio_bytes' in st.session_state:
            st.audio(st.session_state.audio_bytes, format="audio/mp3")

if __name__ == "__main__":
    main()