import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import os

# Local faster-whisper integration (no OpenAI API key needed)
# Dependencies: pip install faster-whisper
# Optionally: pip install ffmpeg-python (if needed) and ensure ffmpeg is installed on the system.

# Import is done lazily inside init_local_model so app can start even if user hasn't installed faster-whisper yet.
_local_whisper_model = None
_local_model_size = None


def init_local_model(size="small", device="cpu"):
    """Initialize (or reuse) the faster-whisper model.

    This downloads/caches model files on first run. Keep the model global to avoid re-loading on every transcription.
    """
    global _local_whisper_model, _local_model_size
    if _local_whisper_model is not None and _local_model_size == size:
        return _local_whisper_model

    try:
        from faster_whisper import WhisperModel
    except Exception as e:
        raise RuntimeError(
            "faster-whisper is not installed. Run: pip install faster-whisper\nOriginal error: " + str(e)
        )

    # compute_type int8_float32 is a good CPU tradeoff; adjust if you have a GPU (e.g., device='cuda')
    model = WhisperModel(size, device=device, compute_type="int8_float32")
    _local_whisper_model = model
    _local_model_size = size
    return _local_whisper_model


def transcribe_file_local(filepath: str, model_size: str = "small", device: str = "cpu") -> str:
    """Transcribe a local audio file using faster-whisper and return the combined transcript."""
    model = init_local_model(size=model_size, device=device)
    # transcribe returns segments (iterable) and info
    segments, info = model.transcribe(filepath, beam_size=5)
    text = "".join([seg.text for seg in segments])
    return text


# === Tkinter GUI ===
class WhisperApp:
    def __init__(self, root):
        self.root = root
        root.title("Whisper Transcriber — Local (faster-whisper)")
        root.geometry("820x540")

        # Top frame for controls
        frm = tk.Frame(root, pady=8)
        frm.pack(fill="x")

        # Model size dropdown
        tk.Label(frm, text="Model size:").pack(side="left", padx=(8, 4))
        self.model_var = tk.StringVar(value="small")
        self.model_menu = tk.OptionMenu(frm, self.model_var, "tiny", "base", "small", "medium", "large")
        self.model_menu.pack(side="left", padx=(0, 8))

        # Device selection (cpu or cuda)
        tk.Label(frm, text="Device:").pack(side="left", padx=(8, 4))
        self.device_var = tk.StringVar(value="cpu")
        self.device_menu = tk.OptionMenu(frm, self.device_var, "cpu", "cuda")
        self.device_menu.pack(side="left", padx=(0, 8))

        self.select_btn = tk.Button(frm, text="Select Audio...", command=self.select_file)
        self.select_btn.pack(side="left", padx=6)

        self.transcribe_btn = tk.Button(frm, text="Transcribe", command=self.start_transcription, state="disabled")
        self.transcribe_btn.pack(side="left", padx=6)

        self.save_btn = tk.Button(frm, text="Save Transcript", command=self.save_transcript, state="disabled")
        self.save_btn.pack(side="left", padx=6)

        # Label showing selected file
        self.file_label = tk.Label(root, text="No file selected", anchor="w")
        self.file_label.pack(fill="x", padx=10)

        # Progress / status
        self.status_var = tk.StringVar(value="Idle")
        self.status_label = tk.Label(root, textvariable=self.status_var, anchor="w")
        self.status_label.pack(fill="x", padx=10, pady=(0, 6))

        # Transcript display
        self.text_area = scrolledtext.ScrolledText(root, wrap="word", font=("Consolas", 11))
        self.text_area.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.text_area.configure(state="disabled")

        self.filepath = None
        self.transcript_text = None

    def select_file(self):
        filetypes = [
            ("Audio files", "*.mp3 *.wav *.m4a *.flac *.aac *.ogg *.mp4 *.opus"),
            ("All files", "*.*"),
        ]
        path = filedialog.askopenfilename(title="Select audio file", filetypes=filetypes)
        if path:
            self.filepath = path
            self.file_label.config(text=f"Selected: {path}")
            self.transcribe_btn.config(state="normal")
            self.status_var.set("Ready to transcribe")

    def start_transcription(self):
        if not self.filepath:
            messagebox.showwarning("No file", "Please select an audio file first.")
            return

        model_size = self.model_var.get()
        device = self.device_var.get()

        # Disable buttons while running
        self.select_btn.config(state="disabled")
        self.transcribe_btn.config(state="disabled")
        self.save_btn.config(state="disabled")
        self.status_var.set("Loading model / Transcribing... (first run may download model files)")

        # Run transcription in background thread
        thread = threading.Thread(
            target=self._run_transcription_thread, args=(self.filepath, model_size, device), daemon=True
        )
        thread.start()

    def _run_transcription_thread(self, filepath, model_size, device):
        try:
            text = transcribe_file_local(filepath, model_size=model_size, device=device)
            if not text:
                raise RuntimeError("Empty transcript returned.")
            # Update UI in main thread
            self.root.after(0, self._on_transcription_success, text)
        except Exception as e:
            self.root.after(0, self._on_transcription_error, e)

    def _on_transcription_success(self, text):
        self.transcript_text = text
        self.text_area.configure(state="normal")
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert(tk.END, text)
        # keep editable so user can correct it
        self.text_area.configure(state="normal")
        self.status_var.set("Transcription complete")
        self.save_btn.config(state="normal")
        self.select_btn.config(state="normal")
        self.transcribe_btn.config(state="normal")

    def _on_transcription_error(self, err):
        messagebox.showerror("Transcription failed", f"Error: {err}")
        self.status_var.set("Idle")
        self.select_btn.config(state="normal")
        self.transcribe_btn.config(state="normal")

    def save_transcript(self):
        if not self.transcript_text:
            messagebox.showinfo("No transcript", "There is no transcript to save.")
            return
        save_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Save transcript as...",
        )
        if save_path:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(self.text_area.get("1.0", tk.END).strip())
            messagebox.showinfo("Saved", f"Transcript saved to:\n{save_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = WhisperApp(root)
    root.mainloop()
