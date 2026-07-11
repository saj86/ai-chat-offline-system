# ================================================================
#  ۲. Voice Query — پرسش صوتی فارسی
#
#  کاربر به جای تایپ، سوال را می‌گوید
#  Whisper (آفلاین) تبدیل به متن می‌کند
#  سیستم پاسخ متنی + صوتی می‌دهد
# ================================================================

from fastapi import APIRouter, UploadFile, File
import tempfile, os, subprocess
from dotenv import load_dotenv

load_dotenv()
router = APIRouter(prefix="/api/voice", tags=["Voice"])

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "medium")  # small/medium/large

# ── نصب: pip install openai-whisper ──
# ── دانلود مدل: whisper --model medium --language fa ──

@router.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    """
    فایل صوتی → متن فارسی
    فرمت‌های قابل قبول: wav, mp3, webm, ogg
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(await audio.read())
        tmp_path = tmp.name

    try:
        import whisper
        model = whisper.load_model(WHISPER_MODEL)
        result = model.transcribe(tmp_path, language="fa", task="transcribe")
        return {
            "text": result["text"].strip(),
            "language": result.get("language", "fa"),
            "confidence": result.get("avg_logprob", 0)
        }
    except ImportError:
        # Fallback: استفاده از CLI
        result = subprocess.run(
            ["whisper", tmp_path, "--model", WHISPER_MODEL,
             "--language", "fa", "--output_format", "txt"],
            capture_output=True, text=True
        )
        txt_path = tmp_path.replace(".wav", ".txt")
        text = open(txt_path).read() if os.path.exists(txt_path) else ""
        return {"text": text.strip()}
    finally:
        os.unlink(tmp_path)


@router.post("/speak")
async def text_to_speech(text: str):
    """
    متن → فایل صوتی فارسی (با piper-tts آفلاین)
    نصب: pip install piper-tts
    دانلود مدل: piper --download-dir ./tts-models fa_IR-amir-medium
    """
    from fastapi.responses import FileResponse
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as out:
        out_path = out.name

    try:
        subprocess.run([
            "piper",
            "--model", "./tts-models/fa_IR-amir-medium.onnx",
            "--output_file", out_path
        ], input=text.encode(), check=True)
        return FileResponse(out_path, media_type="audio/wav")
    except:
        return {"error": "TTS در دسترس نیست — piper-tts نصب کنید"}
