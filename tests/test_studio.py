import math
import shutil
import tempfile
import unittest
import wave
from pathlib import Path

from tools.render import subtitles
from tools.studio_core import (
    Background,
    Template,
    audio_accents,
    build_recipe,
    load_template,
    save_template,
)


class StudioTest(unittest.TestCase):
    def test_imports_muvid_grid_and_srt_as_independent_timing_sources(self):
        from tools.studio_core import import_beat_grid, import_subtitles

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            beats = root / "beats.json"
            beats.write_text('{"beat_source":"numpy","beats":[3.5,4.23,4.7,5.25,15.0]}')
            self.assertEqual(import_beat_grid(beats, start=4, duration=10), [7, 21, 38])
            captions = root / "lyrics.srt"
            captions.write_text("1\n00:00:04,250 --> 00:00:04,900\nНочь и ритм\n", encoding="utf-8")
            cues, text = build_recipe(
                Template(), [Background(Path("photo.png"), None)], "", 4, 10, [],
                timed_lyrics=import_subtitles(captions),
            )
            self.assertEqual(text, ["Ночь и ритм"])
            self.assertEqual((cues["lyrics"][0]["in"], cues["lyrics"][0]["out"]), (8, 27))

    def test_rebuilds_every_transition_and_keeps_lrc_time_with_new_background(self):
        template = Template(transitions=("snap_zoom", "rgb_slice"), shot_seconds=0.5)
        lyrics = "[00:04.25]на твоих руках\n[00:05.50]я могу дышать"
        photo = Background(Path("original.png"), None)
        other = Background(Path("replacement.mp4"), 7)
        before, _ = build_recipe(template, [photo], lyrics, 4, 10, [14, 30, 45, 59, 75])
        after, text = build_recipe(template, [other], lyrics, 4, 10, [12, 28, 43, 62, 77])
        self.assertEqual(sum(shot["frames"] for shot in after["shots"]), 300)
        self.assertTrue(all("transition_out" in shot for shot in after["shots"][:-1]))
        self.assertNotIn("transition_out", after["shots"][-1])
        cut = after["shots"][0]["frames"] + after["shots"][0]["transition_out"]["frames"] // 2
        self.assertEqual(cut, 12)
        self.assertNotEqual(before["shots"][0]["frames"], after["shots"][0]["frames"])
        self.assertEqual(after["lyrics"][0]["in"], 8)
        self.assertEqual(after["lyrics"][1]["in"], 45)
        self.assertEqual(text, ["на твоих руках", "я могу дышать"])
        ass = subtitles(after, text, "Sans", 300)
        self.assertIn(r"\t(", ass)
        self.assertIn("я могу дышать", ass)

    def test_template_round_trips_without_material_paths(self):
        template = Template(name="Vocal crunch", transitions=("snap_zoom",), sharpen=0.3)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "look.json"
            save_template(path, template)
            self.assertEqual(load_template(path), template)
            self.assertNotIn("background", path.read_text())

    def test_batch_creates_forty_repeatable_montages_with_different_media_orders(self):
        from tools.studio_core import batch_recipes

        backgrounds = [Background(Path(f"photo-{index}.png"), None) for index in range(5)]
        args = (Template(), backgrounds, "первая строка\nвторая строка", 0, 10, [15, 30, 45, 60], 0, 40)
        first = list(batch_recipes(*args))
        second = list(batch_recipes(*args))
        self.assertEqual(first, second)
        montage_orders = {tuple(shot["file"] for shot in recipe["shots"]) for recipe, _ in first}
        self.assertEqual(len(montage_orders), 40)
        self.assertTrue(all(sum(shot["frames"] for shot in recipe["shots"]) == 300 for recipe, _ in first))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg needed to decode the WAV")
    def test_finds_bass_attacks_in_recording(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "attacks.wav"
            rate = 8000
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                for sample in range(rate * 3):
                    position = sample % (rate // 2)
                    value = int(13000 * math.sin(2 * math.pi * 90 * sample / rate)) if position < 640 else 0
                    stream.writeframesraw(value.to_bytes(2, "little", signed=True))
            found = audio_accents("ffmpeg", path, 0, 3)
            for expected in [15, 30, 45, 60, 75]:
                self.assertTrue(any(abs(frame - expected) <= 1 for frame in found), found)
