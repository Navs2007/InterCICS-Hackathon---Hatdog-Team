"""
🌾 CropGuard AI — Crop Disease Identifier
==========================================
Powered by Groq AI (FREE + FAST — 2-3 seconds per analysis!)
Supports webcam capture, image upload, and detailed disease analysis.

Requirements:
    pip install groq opencv-python Pillow

Setup:
    1. Get a FREE API key at https://console.groq.com
    2. Sign up with Google → click API Keys → Create API Key
    3. Paste the key inside the app when it opens!

Usage:
    python cropidentifiergemini.py
"""

import base64
import json
import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from PIL import Image, ImageTk
import io
import threading
import datetime

# ─── Try importing OpenCV (optional for webcam) ───────────────────────────────
try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

# ─── Color Palette ────────────────────────────────────────────────────────────
COLORS = {
    "bg":        "#0D1F0E",
    "panel":     "#162A17",
    "card":      "#1E3320",
    "accent":    "#4CAF50",
    "accent2":   "#81C784",
    "accent3":   "#FFB74D",
    "danger":    "#EF5350",
    "text":      "#E8F5E9",
    "subtext":   "#A5D6A7",
    "border":    "#2E4A30",
    "highlight": "#33691E",
}

FONTS = {
    "title":   ("Georgia", 22, "bold"),
    "heading": ("Georgia", 14, "bold"),
    "body":    ("Consolas", 11),
    "small":   ("Consolas", 9),
    "btn":     ("Georgia", 11, "bold"),
    "mono":    ("Courier New", 10),
}

# ─── AI Prompt ────────────────────────────────────────────────────────────────

ANALYSIS_PROMPT = """You are CropGuard AI, an expert agricultural plant pathologist and agronomist
with deep knowledge of crop diseases, pests, and soil conditions worldwide.

Analyze this crop/plant image thoroughly and respond ONLY with a valid JSON object
(no markdown, no code fences, no preamble — raw JSON only) in exactly this structure:

{
  "crop_identified": "Name of the crop/plant (or 'Unknown' if unclear)",
  "health_status": "Healthy | Diseased | Stressed | Pest-Infested | Unknown",
  "severity": "None | Mild | Moderate | Severe | Critical",
  "confidence": 85,
  "diseases": [
    {
      "name": "Disease name",
      "probability": 90,
      "description": "Brief description of symptoms observed",
      "affected_parts": ["leaves", "stem", "roots"]
    }
  ],
  "symptoms_observed": ["symptom 1", "symptom 2", "symptom 3"],
  "immediate_actions": ["action 1", "action 2", "action 3"],
  "treatment_options": {
    "organic": ["organic treatment 1", "organic treatment 2"],
    "chemical": ["chemical treatment 1"],
    "cultural": ["cultural practice 1"]
  },
  "prevention_tips": ["tip 1", "tip 2"],
  "yield_impact": "Estimated yield impact if untreated",
  "urgency": "Low | Medium | High | Critical",
  "additional_notes": "Any other important observations"
}

Be precise, practical, and farmer-friendly. If the image is not a plant/crop,
set health_status to 'Unknown' and explain in additional_notes."""


# ─── Groq AI Engine ───────────────────────────────────────────────────────────

def encode_pil_to_base64(pil_image: Image.Image) -> str:
    """Convert PIL image to base64 string."""
    img = pil_image.copy()
    img.thumbnail((1024, 1024), Image.LANCZOS)
    # Convert to RGB if needed (removes alpha channel)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def analyze_crop_image(pil_image: Image.Image) -> dict:
    """Send image to Groq and get disease analysis."""
    try:
        from groq import Groq
    except ImportError:
        raise ImportError(
            "groq package not installed.\nRun: pip install groq"
        )

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not set!\n\n"
            "Get your FREE key at: https://console.groq.com\n"
            "Then enter it in the key field on the left panel."
        )

    client = Groq(api_key=api_key)
    image_b64 = encode_pil_to_base64(pil_image)

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_b64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": ANALYSIS_PROMPT
                    }
                ]
            }
        ],
        max_tokens=1500,
        temperature=0.1,
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown code fences if model adds them
    if "```" in raw:
        parts = raw.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            try:
                return json.loads(part)
            except json.JSONDecodeError:
                continue

    return json.loads(raw)


# ─── GUI Application ──────────────────────────────────────────────────────────

class CropGuardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🌾 CropGuard AI — Crop Disease Identifier")
        self.root.geometry("1100x800")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(True, True)

        self.current_image_path = None
        self.current_pil_image = None
        self.analysis_result = None
        self.is_analyzing = False
        self.api_key_var = tk.StringVar()

        self._build_ui()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=COLORS["bg"], pady=10)
        header.pack(fill="x", padx=20)

        tk.Label(
            header, text="🌾 CropGuard AI",
            font=FONTS["title"], bg=COLORS["bg"], fg=COLORS["accent"]
        ).pack(side="left")

        tk.Label(
            header, text="  Powered by Groq AI (Free & Fast)  |  Agricultural Disease Identifier",
            font=FONTS["small"], bg=COLORS["bg"], fg=COLORS["subtext"]
        ).pack(side="left", pady=4)

        self.status_label = tk.Label(
            header, text="● Ready", font=FONTS["small"],
            bg=COLORS["bg"], fg=COLORS["accent2"]
        )
        self.status_label.pack(side="right")

        tk.Frame(self.root, bg=COLORS["border"], height=1).pack(fill="x", padx=20)

        # Main content
        main = tk.Frame(self.root, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=20, pady=10)

        left = tk.Frame(main, bg=COLORS["panel"], bd=0,
                        highlightbackground=COLORS["border"], highlightthickness=1)
        left.pack(side="left", fill="both", expand=False, padx=(0, 8))
        left.configure(width=380)
        left.pack_propagate(False)
        self._build_left_panel(left)

        right = tk.Frame(main, bg=COLORS["panel"], bd=0,
                         highlightbackground=COLORS["border"], highlightthickness=1)
        right.pack(side="right", fill="both", expand=True)
        self._build_right_panel(right)

    def _build_left_panel(self, parent):
        tk.Label(
            parent, text="📷  Image Input",
            font=FONTS["heading"], bg=COLORS["panel"], fg=COLORS["accent"]
        ).pack(anchor="w", padx=14, pady=(12, 6))

        # Image preview
        preview_frame = tk.Frame(
            parent, bg=COLORS["card"], width=348, height=240,
            highlightbackground=COLORS["border"], highlightthickness=1
        )
        preview_frame.pack(padx=14, pady=4)
        preview_frame.pack_propagate(False)

        self.preview_label = tk.Label(
            preview_frame,
            text="No image loaded\n\nUpload a photo of your crop\nto begin analysis",
            font=FONTS["body"], bg=COLORS["card"], fg=COLORS["subtext"],
            justify="center"
        )
        self.preview_label.pack(fill="both", expand=True)

        self.img_info_label = tk.Label(
            parent, text="", font=FONTS["small"],
            bg=COLORS["panel"], fg=COLORS["subtext"]
        )
        self.img_info_label.pack(padx=14, pady=2, anchor="w")

        # Action buttons
        btn_frame = tk.Frame(parent, bg=COLORS["panel"])
        btn_frame.pack(fill="x", padx=14, pady=4)

        self._btn(btn_frame, "📁  Upload Image", self.upload_image,
                  COLORS["accent"], "#0D1F0E").pack(fill="x", pady=2)

        if OPENCV_AVAILABLE:
            self._btn(btn_frame, "📸  Capture from Webcam", self.capture_webcam,
                      COLORS["highlight"], COLORS["accent2"]).pack(fill="x", pady=2)
        else:
            tk.Label(
                btn_frame,
                text="⚠  Install opencv-python for webcam support",
                font=FONTS["small"], bg=COLORS["panel"], fg=COLORS["accent3"],
                wraplength=330
            ).pack(pady=2)

        self._btn(btn_frame, "🔬  Analyze Crop", self.start_analysis,
                  "#1B5E20", COLORS["accent2"]).pack(fill="x", pady=(6, 2))

        self._btn(btn_frame, "🗑  Clear", self.clear_all,
                  COLORS["card"], COLORS["subtext"]).pack(fill="x", pady=2)

        # Progress
        self.progress = ttk.Progressbar(parent, mode="indeterminate", length=348)
        self.progress.pack(padx=14, pady=4)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TProgressbar", troughcolor=COLORS["card"],
                        background=COLORS["accent"], thickness=6)

        self.progress_label = tk.Label(
            parent, text="", font=FONTS["small"],
            bg=COLORS["panel"], fg=COLORS["accent3"]
        )
        self.progress_label.pack(padx=14)

        # API Key Box
        key_frame = tk.Frame(
            parent, bg=COLORS["card"],
            highlightbackground=COLORS["border"], highlightthickness=1
        )
        key_frame.pack(fill="x", padx=14, pady=6)

        tk.Label(
            key_frame, text="🔑  Groq API Key (FREE + FAST)",
            font=("Georgia", 10, "bold"), bg=COLORS["card"], fg=COLORS["accent2"]
        ).pack(anchor="w", padx=10, pady=(8, 2))

        tk.Label(
            key_frame,
            text="Get free key → https://console.groq.com",
            font=FONTS["small"], bg=COLORS["card"], fg=COLORS["subtext"]
        ).pack(anchor="w", padx=10)

        row = tk.Frame(key_frame, bg=COLORS["card"])
        row.pack(fill="x", padx=10, pady=4)

        env_key = os.environ.get("GROQ_API_KEY", "")
        if env_key:
            self.api_key_var.set(env_key)

        self.key_entry = tk.Entry(
            row, textvariable=self.api_key_var,
            bg=COLORS["bg"], fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            font=FONTS["small"], relief="flat", show="*",
            highlightbackground=COLORS["border"], highlightthickness=1
        )
        self.key_entry.pack(side="left", fill="x", expand=True, ipady=5)

        self._btn(row, "Set", self._apply_api_key,
                  COLORS["accent"], COLORS["bg"]).pack(side="right", padx=(4, 0))

        self.key_status = tk.Label(
            key_frame,
            text="● Key loaded from environment ✓" if env_key else "● No key set — enter above",
            font=FONTS["small"], bg=COLORS["card"],
            fg=COLORS["accent"] if env_key else COLORS["danger"]
        )
        self.key_status.pack(anchor="w", padx=10, pady=(0, 8))

        # Tips
        tips_frame = tk.Frame(
            parent, bg=COLORS["card"],
            highlightbackground=COLORS["border"], highlightthickness=1
        )
        tips_frame.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(
            tips_frame, text="📌  Tips for Best Results",
            font=("Georgia", 10, "bold"), bg=COLORS["card"], fg=COLORS["accent2"]
        ).pack(anchor="w", padx=10, pady=(8, 4))

        for tip in ["• Use clear, well-lit photos",
                    "• Show affected areas up close",
                    "• Natural daylight works best",
                    "• Include stems, leaves & roots"]:
            tk.Label(tips_frame, text=tip, font=FONTS["small"],
                     bg=COLORS["card"], fg=COLORS["subtext"], anchor="w"
                     ).pack(anchor="w", padx=10, pady=1)
        tk.Label(tips_frame, text="", bg=COLORS["card"]).pack(pady=3)

    def _apply_api_key(self):
        key = self.api_key_var.get().strip()
        if key:
            os.environ["GROQ_API_KEY"] = key
            self.key_status.configure(text="● Key set ✓", fg=COLORS["accent"])
            self._set_status("● API key set — ready to analyze", COLORS["accent2"])
        else:
            messagebox.showwarning(
                "No Key",
                "Please paste your Groq API key first.\n\nGet it FREE at:\nhttps://console.groq.com"
            )

    def _build_right_panel(self, parent):
        header_row = tk.Frame(parent, bg=COLORS["panel"])
        header_row.pack(fill="x", padx=14, pady=(12, 6))

        tk.Label(
            header_row, text="🔬  Analysis Results",
            font=FONTS["heading"], bg=COLORS["panel"], fg=COLORS["accent"]
        ).pack(side="left")

        self._btn(header_row, "💾  Save Report", self.save_report,
                  COLORS["card"], COLORS["subtext"]).pack(side="right")

        text_frame = tk.Frame(parent, bg=COLORS["panel"])
        text_frame.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        scrollbar = tk.Scrollbar(text_frame, bg=COLORS["card"])
        scrollbar.pack(side="right", fill="y")

        self.result_text = tk.Text(
            text_frame,
            bg=COLORS["card"], fg=COLORS["text"],
            font=FONTS["body"], wrap="word",
            bd=0, padx=14, pady=12,
            yscrollcommand=scrollbar.set,
            state="disabled",
            insertbackground=COLORS["accent"],
            selectbackground=COLORS["highlight"],
            cursor="arrow",
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.result_text.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.result_text.yview)

        self._setup_text_tags()
        self._show_welcome_message()

    def _setup_text_tags(self):
        t = self.result_text
        t.tag_configure("title",    font=("Georgia", 16, "bold"), foreground=COLORS["accent"])
        t.tag_configure("heading",  font=("Georgia", 12, "bold"), foreground=COLORS["accent2"])
        t.tag_configure("subhead",  font=("Georgia", 10, "bold"), foreground=COLORS["accent3"])
        t.tag_configure("body",     font=FONTS["body"],           foreground=COLORS["text"])
        t.tag_configure("muted",    font=FONTS["small"],          foreground=COLORS["subtext"])
        t.tag_configure("healthy",  font=FONTS["btn"],            foreground="#66BB6A")
        t.tag_configure("diseased", font=FONTS["btn"],            foreground=COLORS["danger"])
        t.tag_configure("warning",  font=FONTS["btn"],            foreground=COLORS["accent3"])
        t.tag_configure("bullet",   font=FONTS["body"],           foreground=COLORS["subtext"])
        t.tag_configure("divider",  foreground=COLORS["border"])

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _btn(self, parent, text, cmd, bg, fg, **kwargs):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, font=FONTS["btn"],
            relief="flat", cursor="hand2",
            activebackground=COLORS["accent"],
            activeforeground=COLORS["bg"],
            padx=10, pady=7, **kwargs
        )

    def _write(self, text, tag="body"):
        self.result_text.configure(state="normal")
        self.result_text.insert("end", text, tag)
        self.result_text.configure(state="disabled")

    def _clear_results(self):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.configure(state="disabled")

    def _show_welcome_message(self):
        self._clear_results()
        self._write("Welcome to CropGuard AI\n\n", "title")
        self._write("━" * 52 + "\n\n", "divider")
        self._write("Powered by Groq AI  ·  Free  ·  2-3 sec analysis\n\n", "heading")
        self._write("How to get started:\n", "heading")
        for s in [
            "1.  Go to https://console.groq.com",
            "2.  Sign up with Google (free)",
            "3.  Click API Keys → Create API Key",
            "4.  Copy and paste the key in the 🔑 box",
            "5.  Upload or capture a photo of your crop",
            "6.  Click 🔬 Analyze Crop for instant diagnosis",
        ]:
            self._write(f"  {s}\n", "body")
        self._write("\n")
        self._write("Supported crops:\n", "heading")
        self._write(
            "  Rice, Corn/Maize, Tomato, Potato, Cassava, Banana,\n"
            "  Sugarcane, Wheat, Vegetables, Fruit Trees & more.\n\n",
            "muted"
        )
        self._write("━" * 52 + "\n\n", "divider")
        self._write("  No credit card needed · Completely free to use\n", "muted")

    # ── Image Actions ─────────────────────────────────────────────────────────

    def upload_image(self):
        path = filedialog.askopenfilename(
            title="Select Crop Image",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp *.gif *.bmp"),
                       ("All files", "*.*")]
        )
        if path:
            try:
                pil_img = Image.open(path)
                self.current_image_path = path
                self.current_pil_image = pil_img
                self._display_preview(pil_img)
                w, h = pil_img.size
                fname = os.path.basename(path)
                size_kb = os.path.getsize(path) // 1024
                self.img_info_label.configure(
                    text=f"📄 {fname}   |   {w}×{h}px   |   {size_kb} KB"
                )
                self._set_status("Image loaded — ready to analyze", COLORS["accent2"])
            except Exception as e:
                msg = str(e)
                messagebox.showerror("Image Error", f"Could not load image:\n{msg}")

    def _display_preview(self, pil_img: Image.Image):
        preview = pil_img.copy()
        preview.thumbnail((348, 236), Image.LANCZOS)
        photo = ImageTk.PhotoImage(preview)
        self.preview_label.configure(image=photo, text="")
        self.preview_label.image = photo

    def capture_webcam(self):
        if not OPENCV_AVAILABLE:
            messagebox.showinfo("OpenCV Required",
                                "Install opencv-python to use webcam.\n\nRun: pip install opencv-python")
            return

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Webcam Error",
                                 "Could not open webcam.\nMake sure it is connected and not in use.")
            return

        win = tk.Toplevel(self.root)
        win.title("📸 Webcam Capture — Position your crop")
        win.configure(bg=COLORS["bg"])
        win.geometry("680x530")
        win.resizable(False, False)

        tk.Label(
            win, text="📸  Live Preview  —  Position your crop and click Capture",
            font=FONTS["heading"], bg=COLORS["bg"], fg=COLORS["accent"]
        ).pack(pady=8)

        canvas = tk.Label(win, bg=COLORS["card"])
        canvas.pack(padx=20)

        captured = {"frame": None, "done": False}

        def update_frame():
            if captured["done"]:
                return
            ret, frame = cap.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(rgb)
                pil.thumbnail((640, 430), Image.LANCZOS)
                photo = ImageTk.PhotoImage(pil)
                canvas.configure(image=photo)
                canvas.image = photo
                captured["frame"] = frame
            win.after(30, update_frame)

        def do_capture():
            if captured["frame"] is not None:
                frame = captured["frame"]
                captured["done"] = True
                cap.release()
                win.destroy()
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(rgb)
                self.current_pil_image = pil
                self.current_image_path = None
                self._display_preview(pil)
                w, h = pil.size
                self.img_info_label.configure(text=f"📷 Webcam capture   |   {w}×{h}px")
                self._set_status("Webcam image captured — ready to analyze", COLORS["accent2"])

        def on_close():
            captured["done"] = True
            cap.release()
            win.destroy()

        btn_row = tk.Frame(win, bg=COLORS["bg"])
        btn_row.pack(pady=10)
        self._btn(btn_row, "📸  Capture Photo", do_capture,
                  COLORS["accent"], COLORS["bg"]).pack(side="left", padx=6)
        self._btn(btn_row, "✕  Cancel", on_close,
                  COLORS["card"], COLORS["subtext"]).pack(side="left", padx=6)

        win.protocol("WM_DELETE_WINDOW", on_close)
        update_frame()

    # ── Analysis ──────────────────────────────────────────────────────────────

    def start_analysis(self):
        if self.is_analyzing:
            return
        if self.current_pil_image is None:
            messagebox.showwarning("No Image", "Please upload or capture an image first.")
            return

        key = self.api_key_var.get().strip()
        if key:
            os.environ["GROQ_API_KEY"] = key

        if not os.environ.get("GROQ_API_KEY"):
            messagebox.showwarning(
                "No API Key",
                "Please enter your Groq API key first.\n\n"
                "Get it FREE at:\nhttps://console.groq.com"
            )
            return

        self.is_analyzing = True
        self._set_status("● Analyzing...", COLORS["accent3"])
        self.progress.start(12)
        self.progress_label.configure(text="Sending to Groq AI...")

        def run():
            try:
                self.root.after(0, lambda: self.progress_label.configure(
                    text="Groq AI is diagnosing your crop..."
                ))
                result = analyze_crop_image(self.current_pil_image)
                self.analysis_result = result
                self.root.after(0, lambda: self._display_results(result))
            except json.JSONDecodeError as e:
                msg = f"Could not parse AI response.\nJSON error: {e}"
                self.root.after(0, lambda m=msg: self._show_error(m))
            except Exception as e:
                msg = str(e)
                self.root.after(0, lambda m=msg: self._show_error(m))
            finally:
                self.root.after(0, self._stop_progress)

        threading.Thread(target=run, daemon=True).start()

    def _stop_progress(self):
        self.progress.stop()
        self.progress_label.configure(text="")
        self.is_analyzing = False

    def _set_status(self, text, color=None):
        self.status_label.configure(text=text, fg=color or COLORS["accent2"])

    # ── Results Display ───────────────────────────────────────────────────────

    def _display_results(self, r: dict):
        self._clear_results()
        ts = datetime.datetime.now().strftime("%B %d, %Y  %H:%M")

        crop = r.get("crop_identified", "Unknown Crop")
        self._write(f"🌱  {crop}\n", "title")
        self._write(f"   Analysis Report  ·  {ts}\n\n", "muted")
        self._write("━" * 52 + "\n\n", "divider")

        status     = r.get("health_status", "Unknown")
        severity   = r.get("severity", "None")
        confidence = r.get("confidence", 0)
        urgency    = r.get("urgency", "Low")

        badge_tag = "healthy" if status == "Healthy" else (
            "diseased" if status in ("Diseased", "Pest-Infested") else "warning"
        )
        sev_tag = "healthy" if severity == "None" else (
            "diseased" if severity in ("Severe", "Critical") else "warning"
        )

        self._write("  STATUS: ", "heading")
        self._write(f" {status.upper()} ", badge_tag)
        self._write("    SEVERITY: ", "heading")
        self._write(f" {severity.upper()} ", sev_tag)
        self._write(f"\n  Confidence: {confidence}%    Urgency: {urgency}\n\n", "muted")

        diseases = r.get("diseases", [])
        if diseases:
            self._write("🔬  Detected Diseases / Issues\n", "heading")
            for d in diseases:
                name  = d.get("name", "Unknown")
                prob  = d.get("probability", 0)
                desc  = d.get("description", "")
                parts = ", ".join(d.get("affected_parts", []))
                self._write(f"  ▸ {name}  [{prob}% probability]\n", "subhead")
                self._write(f"    {desc}\n", "body")
                if parts:
                    self._write(f"    Affected: {parts}\n", "muted")
            self._write("\n")

        symptoms = r.get("symptoms_observed", [])
        if symptoms:
            self._write("👁  Observed Symptoms\n", "heading")
            for s in symptoms:
                self._write(f"  • {s}\n", "bullet")
            self._write("\n")

        actions = r.get("immediate_actions", [])
        if actions:
            self._write("⚡  Immediate Actions Required\n", "heading")
            for i, a in enumerate(actions, 1):
                self._write(f"  {i}. {a}\n", "body")
            self._write("\n")

        tx = r.get("treatment_options", {})
        if any(tx.values()):
            self._write("💊  Treatment Options\n", "heading")
            for label, key in [("🌿 Organic", "organic"),
                                ("🧪 Chemical", "chemical"),
                                ("🌾 Cultural", "cultural")]:
                items = tx.get(key, [])
                if items:
                    self._write(f"  {label}:\n", "subhead")
                    for item in items:
                        self._write(f"    ◦ {item}\n", "body")
            self._write("\n")

        prev = r.get("prevention_tips", [])
        if prev:
            self._write("🛡  Prevention Tips\n", "heading")
            for p in prev:
                self._write(f"  • {p}\n", "bullet")
            self._write("\n")

        yi = r.get("yield_impact", "")
        if yi:
            self._write("📉  Yield Impact\n", "heading")
            self._write(f"  {yi}\n\n", "body")

        notes = r.get("additional_notes", "")
        if notes:
            self._write("📝  Additional Notes\n", "heading")
            self._write(f"  {notes}\n\n", "body")

        self._write("━" * 52 + "\n", "divider")
        self._write("  Generated by CropGuard AI using Groq (Free)\n", "muted")

        self._set_status("● Analysis complete", COLORS["accent"])
        self.result_text.see("1.0")

    def _show_error(self, msg: str):
        self._clear_results()
        self._write("⚠  Analysis Error\n\n", "title")
        self._write(f"{msg}\n\n", "body")
        self._write("Please check:\n", "heading")
        self._write(
            "  • Your Groq API key is correctly entered and Set\n"
            "  • You have an active internet connection\n"
            "  • The image file is valid and not corrupted\n\n"
            "  Get a free key at: https://console.groq.com\n",
            "bullet"
        )
        self._set_status("● Error occurred", COLORS["danger"])

    # ── Save / Clear ──────────────────────────────────────────────────────────

    def save_report(self):
        if not self.analysis_result:
            messagebox.showinfo("No Report", "Run an analysis first.")
            return
        ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        crop = self.analysis_result.get("crop_identified", "crop").replace(" ", "_")
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"CropGuard_{crop}_{ts}.json",
            filetypes=[("JSON Report", "*.json"), ("Text File", "*.txt")]
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.analysis_result, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Saved", f"Report saved to:\n{path}")

    def clear_all(self):
        self.current_image_path = None
        self.current_pil_image = None
        self.analysis_result = None
        self.preview_label.configure(
            image="",
            text="No image loaded\n\nUpload a photo of your crop\nto begin analysis"
        )
        self.img_info_label.configure(text="")
        self._show_welcome_message()
        self._set_status("● Ready")


# ─── Entry Point ──────────────────────────────────────────────────────────────

def main():
    try:
        import groq
    except ImportError:
        print("=" * 55)
        print("  ❌  Missing package: groq")
        print("  Run this first:")
        print("      pip install groq Pillow")
        print("=" * 55)
        input("\nPress Enter to exit...")
        return

    root = tk.Tk()
    CropGuardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()


# Note from Navs: 1. Bago nyo irun, humingi muna kayo API keys galing sakin
#                 2. command nyo sa terminal is pip install groq Pillow opencv-python
#                 3. Chaka nyo irun through "python cropidentifiergemini.py" in terminal then put nyo below left yung api keys sa api tab
#                 4. Galawin nyo yung UI if trip nyo pero ilagay as main repo sa github