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
    def test_motion_recipe_keeps_cut_times_and_blends_both_shots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "materials"
            for name in ("audio", "assets"):
                (root / name).mkdir(parents=True)
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=110:d=3",
                 str(root / "audio/tone.wav")], check=True
            )
            for name, rgb in (("red", b"\xe0\x20\x20"), ("blue", b"\x20\x20\xe0"),
                              ("green", b"\x20\xe0\x20")):
                (root / f"assets/{name}.ppm").write_bytes(b"P6\n32 32\n255\n" + rgb * 1024)
            (root / "lyrics.txt").write_text("Один два три\n", encoding="utf-8")
            recipe = {
                "version": 1, "audio": "audio/tone.wav", "start": 0, "style": "impact",
                "shots": [
                    {"file": "assets/red.ppm", "frames": 14, "still": True,
                     "transition_out": {"effect": "smear", "frames": 6}},
                    {"file": "assets/blue.ppm", "frames": 14, "still": True},
                    {"file": "assets/green.ppm", "frames": 14, "still": True},
                ],
                "lyrics": [{"in": 30, "out": 41, "line": 1, "words": [2, 3], "emphasis": True}],
            }
            plan = root / "plan.json"
            plan.write_text(json.dumps(recipe))
            out = root.parent / "output.mp4"
            result = subprocess.run(
                [sys.executable, str(ROOT / "tools/render.py"), str(root), str(plan), str(out),
                 "--height", "320"], capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            raw = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(out), "-an",
                "-vf", "crop=16:16:0:0,scale=1:1,format=rgb24", "-f", "rawvideo", "-"
            ])
            self.assertEqual(len(raw), 42 * 3)
            self.assertGreater(raw[13 * 3], 180)
            self.assertGreater(raw[17 * 3], 65)
            self.assertGreater(raw[17 * 3 + 2], 65)
            self.assertGreater(raw[27 * 3 + 2], 180)
            self.assertGreater(raw[28 * 3 + 1], 180)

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
