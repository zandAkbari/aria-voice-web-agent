"""Google Cloud Text-to-Speech wrapper for Aria voice output."""

import logging
import os

logger = logging.getLogger("aria.tts")


class AriaTTS:
    """Converts text to high-quality speech audio using Google Cloud TTS.

    Uses the Neural2 voice family for clear, natural-sounding speech
    optimized for accessibility. Speaking rate is slightly reduced
    for better comprehension.
    """

    def __init__(self):
        self._client = None
        self._voice = None
        self._audio_config = None
        self._available = False
        self._init_client()

    def _init_client(self):
        try:
            from google.cloud import texttospeech

            creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
            if creds_path and not os.path.exists(creds_path):
                logger.warning(
                    f"TTS credentials file not found: {creds_path}. "
                    "Falling back to browser SpeechSynthesis."
                )
                return

            self._client = texttospeech.TextToSpeechClient()
            self._voice = texttospeech.VoiceSelectionParams(
                language_code="en-US",
                name="en-US-Neural2-C",
            )
            self._audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=0.95,
                pitch=0.0,
            )
            self._available = True
            logger.info("Google Cloud TTS initialized successfully.")
        except ImportError:
            logger.warning(
                "google-cloud-texttospeech not installed. "
                "Using browser SpeechSynthesis fallback."
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Google Cloud TTS: {e}")

    @property
    def is_available(self) -> bool:
        return self._available

    async def synthesize(self, text: str) -> bytes | None:
        """Convert text to MP3 audio bytes.

        Returns None if TTS is not available (frontend will fall back
        to browser SpeechSynthesis).
        """
        if not self._available:
            return None

        try:
            from google.cloud import texttospeech

            # Truncate very long text to prevent API limits
            if len(text) > 4500:
                text = text[:4500] + "... I've shortened this for brevity."

            synthesis_input = texttospeech.SynthesisInput(text=text)
            response = self._client.synthesize_speech(
                input=synthesis_input,
                voice=self._voice,
                audio_config=self._audio_config,
            )
            return response.audio_content
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            return None
