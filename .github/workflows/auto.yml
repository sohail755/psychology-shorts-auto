name: Auto Psychology Shorts

on:
  workflow_dispatch: # Abhi manual button se test karne ke liye

jobs:
  make-video:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install FFmpeg
        run: sudo apt-get update && sudo apt-get install -y ffmpeg

      - name: Install Python Libraries
        run: pip install -r requirements.txt

      - name: Generate Short Video
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          PIXABAY_API_KEY: ${{ secrets.PIXABAY_API_KEY }}
        run: python main.py

      - name: Upload Video to Download
        uses: actions/upload-artifact@v4
        with:
          name: psychology-short
          path: |
            final_short.mp4
            script.txt
