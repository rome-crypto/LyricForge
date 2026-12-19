import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
class RenderTest(unittest.TestCase):
    def test_renders_vertical_mp4_and_rejects_reference_as_footage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "materials"
            root.mkdir()
            for name in ("audio", "assets", "references"):
                (root / name).mkdir()
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=110:d=2",
                 str(root / "audio/tone.wav")], check=True
            )
            (root / "assets/shot.ppm").write_bytes(b"P6\n32 32\n255\n" + b"\x54\x25\x2a" * 1024)
            shutil.copyfile(root / "assets/shot.ppm", root / "references/shot.ppm")
            (root / "lyrics.txt").write_text("Кириллица\n", encoding="utf-8")
            recipe = {
                "version": 1, "audio": "audio/tone.wav", "start": 0.1, "style": "full",
                "shots": [{"file": "assets/shot.ppm", "frames": 30, "still": True}],
                "lyrics": [{"in": 3, "out": 26, "line": 1}]
            }
            plan = root / "plan.json"
            out = root.parent / "output.mp4"
            command = [sys.executable, str(ROOT / "tools/render.py"), str(root), str(plan),
                       str(out), "--height", "320"]
            plan.write_text(json.dumps(recipe))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            probe = subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)]
            )
            video, audio = json.loads(probe)["streams"]
            self.assertEqual((video["codec_name"], video["width"], video["height"],
                              video["avg_frame_rate"], video["nb_frames"]),
                             ("h264", 180, 320, "30/1", "30"))
            self.assertEqual(audio["codec_name"], "aac")
            recipe["shots"][0]["file"] = "references/shot.ppm"
            plan.write_text(json.dumps(recipe))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("assets", result.stderr)
            self.assertEqual(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)]
            ), probe)
