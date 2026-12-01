
import time

from google import genai
from google.genai import types
from .config import API_KEY, MODEL, EMBED_MODEL


class GeminiService:
    def __init__(self):
        if not API_KEY or API_KEY == "PEGA_AQUI_TU_API_KEY":
            raise RuntimeError(
                "Falta GEMINI_API_KEY. Configura tu archivo .env."
            )

        self.client = genai.Client(api_key=API_KEY)

    def generate_stream(self, system_prompt, user_prompt):
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.2,
            max_output_tokens=900
        )

        max_attempts = 4

        for attempt in range(max_attempts):
            received_text = False

            try:
                stream = self.client.models.generate_content_stream(
                    model=MODEL,
                    contents=user_prompt,
                    config=config
                )

                for chunk in stream:
                    text = getattr(chunk, "text", None)

                    if text:
                        received_text = True
                        yield text

                if not received_text:
                    raise RuntimeError(
                        "Gemini terminó sin devolver texto."
                    )

                return

            except Exception as error:
                # Si ya se envió texto, no repetimos la solicitud:
                # evitaríamos duplicar parte de la respuesta.
                if received_text:
                    raise RuntimeError(
                        f"La generación se interrumpió: {error}"
                    ) from error

                message = str(error).lower()

                temporary = any(code in message for code in [
                    "503", "unavailable", "429",
                    "resource_exhausted", "500",
                    "internal", "504", "deadline"
                ])

                if not temporary or attempt == max_attempts - 1:
                    raise RuntimeError(
                        f"No se pudo generar la respuesta: {error}"
                    ) from error

                wait = 2 ** (attempt + 1)
                print(
                    f"Gemini no disponible. "
                    f"Reintento {attempt + 1}/{max_attempts - 1} "
                    f"en {wait} segundos."
                )
                time.sleep(wait)

    def generate(self, system_prompt, user_prompt):
        return "".join(
            self.generate_stream(system_prompt, user_prompt)
        )

    def embed(self, texts):
        response = self.client.models.embed_content(
            model=EMBED_MODEL,
            contents=texts
        )

        return [item.values for item in response.embeddings]
