import streamlit as st
from openai import OpenAI
from PIL import Image
import io
import base64
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import tempfile
import os

# =========================
# CONFIG
# =========================
client = OpenAI()

st.set_page_config(
    page_title="🎨 KolorLove",
    layout="wide"
)

st.title("KolorLove")
st.caption("image-to-image • styl książkowy • PDF A4")

# =========================
# AGE PRESETS
# =========================
AGE_PROMPTS = {
    "3–4": "extremely simple kids coloring book page, very thick black outlines, very big shapes, minimal details",
    "5–6": "simple kids coloring book page, thick black outlines, few big closed shapes",
    "7–8": "kids coloring book illustration, clean thick outlines, more details"
}

# =========================
# STYLE PRESETS
# =========================
STYLE_PRESETS = {
    "Realistyczny": (
        "highly realistic coloring book line art based on a real photograph, "
        "natural and well-balanced proportions, anatomically correct facial features and hands, "
        "accurate perspective, clean thin continuous outlines, refined precise contour lines, "
        "subtle realistic detail without shading or cross-hatching, "
        "no cartoon style, no exaggeration, no stylization, "
        "professional pencil or ink drawing suitable for adult coloring book"
    ),
    "Manga": "pure manga style, huge expressive eyes, exaggerated proportions, bold dynamic outlines",
    "Komiks": "american comic book style, very bold thick outlines, dramatic shapes",
    "Cartoon": "classic cartoon style, rounded exaggerated shapes, thick smooth outlines",
    "Semi-realistic": "semi-realistic coloring book illustration, clean outlines, natural proportions"
}

# =========================
# PDF EXPORT (A4, bez rozciągania)
# =========================
def image_to_pdf(img: Image.Image):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    c = canvas.Canvas(tmp.name, pagesize=A4)

    page_w, page_h = A4
    img_w, img_h = img.size

    # skala – tylko obliczenie, bez resize w PIL
    scale = min(page_w / img_w, page_h / img_h)
    draw_w = img_w * scale
    draw_h = img_h * scale

    # zapisz oryginalny PNG (bez zmiany rozmiaru)
    img_path = tmp.name.replace(".pdf", ".png")
    img.save(img_path)

    # wyśrodkuj
    x = (page_w - draw_w) / 2
    y = (page_h - draw_h) / 2

    # RYSUJEMY RAZ – bez drugiego skalowania
    c.drawImage(
        img_path,
        x,
        y,
        width=draw_w,
        height=draw_h,
        preserveAspectRatio=True,
        mask='auto'
    )

    c.showPage()
    c.save()

    os.remove(img_path)
    return tmp.name


# =========================
# UI
# =========================
uploaded = st.file_uploader("📷 Wgraj zdjęcie", type=["jpg", "jpeg", "png"])
age = st.selectbox("🎂 Wiek dziecka", list(AGE_PROMPTS.keys()))
style = st.selectbox("🎨 Styl kolorowanki", list(STYLE_PRESETS.keys()))

if uploaded:
    original = Image.open(uploaded).convert("RGB")

    col1, col2 = st.columns(2)
    with col1:
        st.image(original, caption="Oryginał", use_container_width=True)

    with st.spinner("🎨 Generuję kolorowankę ..."):
        image_bytes = uploaded.getvalue()
        mime = uploaded.type
        filename = uploaded.name

        # =========================
        # FINAL PROMPT (ANTI-CROP / ANTI-DISTORTION)
        # =========================
        prompt = (
            AGE_PROMPTS[age]
            + ", "
            + STYLE_PRESETS[style]
            + ", black and white line art, no shading, no texture, white background, "
            + "full head fully visible, no cropped head, no cut off forehead or hair, "
            + "correct proportions, preserve original photo proportions, "
            + "same framing as reference photo, no stretching, no distortion, "
            + "avoid cartoon style, avoid anime, avoid chibi, avoid exaggerated eyes, "
            + "avoid thick outlines, avoid stylized illustration, avoid distorted anatomy"
        )

        response = client.images.edit(
            model="gpt-image-1",
            image=(filename, image_bytes, mime),
            prompt=prompt,
            size="1024x1024"
        )

        image_base64 = response.data[0].b64_json
        coloring = Image.open(
            io.BytesIO(base64.b64decode(image_base64))
        ).convert("RGB")

    with col2:
        st.image(coloring, caption="Kolorowanka", use_container_width=True)

    # =========================
    # DOWNLOADS
    # =========================
    png_bytes = io.BytesIO()
    coloring.save(png_bytes, format="PNG")

    st.download_button(
        "⬇️ Pobierz PNG",
        png_bytes.getvalue(),
        "kolorowanka.png",
        "image/png"
    )

    pdf_path = image_to_pdf(coloring)
    with open(pdf_path, "rb") as f:
        st.download_button(
            "⬇️ Pobierz PDF A4",
            f,
            "kolorowanka_A4.pdf",
            "application/pdf"
        )

    os.remove(pdf_path)

else:
    st.info("👆 Wgraj zdjęcie, aby rozpocząć")
