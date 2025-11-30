This is a small desktop app I made to convert audio → text on your own machine using the faster-whisper library.
The nice thing is that it runs fully offline (after the model is downloaded once) and doesn’t require any API key at all.
Honestly, I created it mainly for my own use — but figured might as well share it here so others can use it too. It’s simple but works fine. 🙂


✔ Converts MP3, WAV, M4A, FLAC and few more formats into text

✔ Everything runs locally — no OpenAI server / no API charges

✔ Simple Tkinter-based UI

✔ Choose model size: tiny/base/small/medium/large

✔ CPU or CUDA support

✔ Save the generated transcript as a .txt file



Requirements
Python 3.9 or newer

faster-whisper Python package

ffmpeg installed on your system

Tkinter (comes with standard Python installations)

Install dependencies:
pip install faster-whisper
sudo apt install ffmpeg
brew install ffmpeg

****************************************************************

The model files can be big depending on size:

tiny → super fast but not very accurate

base → okay-ish

small → good balance (recommended)

medium → accurate but slower

large → best accuracy but slow on CPU (and heavy)




First run might be slow while the model downloads.

CUDA works only if you have an NVIDIA GPU with proper drivers, otherwise stick to CPU.

Please don’t commit model files to GitHub — they are big and unnecessary.

If something crashes, run the script inside terminal to see actual error logs.
(I haven't added every possible error handler yet.)
