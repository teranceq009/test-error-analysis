"""Image preparation entry point for the upcoming batch; transcription stays manual."""
from .cli import main

if __name__ == "__main__":
    import sys
    raise SystemExit(main(["prep-images", *sys.argv[1:]]))
