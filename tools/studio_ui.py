"""Compact offline desktop workflow for building and reusing lyric presets."""

import base64
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from argparse import Namespace
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from tools.render import FPS, TEXT_ANIMATIONS, TRANSITIONS, integer, number, render
from tools.studio_core import (
    NO_WINDOW,
    PHOTOS,
    SUBTITLE_FORMATS,
    Background,
    Template,
    audio_accents,
    batch_recipes,
    build_recipe,
    import_beat_grid,
    import_subtitles,
    load_template,
    probe_duration,
    save_template,
)


BACKGROUND = "#17191e"
PANEL = "#20232a"
FIELD = "#292d36"
INK = "#edf0f5"
MUTED = "#a9b0bf"
ACCENT = "#b93043"

PRESETS = {
    "Dusk Impact": Template(),
    "Steel Pulse": Template(
        name="Steel Pulse", shot_seconds=0.76, transition_frames=7,
        transitions=("shutter", "smear", "squeeze", "whip_right"),
        animations=("slide", "settle", "pop"), emphasis_every=4,
        contrast=1.10, brightness=-0.018, saturation=0.70, cool_shadows=0.063, sharpen=0.20,
    ),
}


def media_tool(name):
    executable = name + (".exe" if os.name == "nt" else "")
    locations = [Path(sys.executable).parent] if getattr(sys, "frozen", False) else [Path(__file__).parents[1]]
    for location in locations:
        for path in (location / executable, location / "bin" / executable):
            if path.is_file():
                return str(path)
    system = shutil.which(name)
    if not system:
        raise ValueError(f"{name} не найден. Положите {executable} рядом с LyricForge или добавьте его в PATH.")
    return system


class Studio:
    def __init__(self, root, args):
        self.root = root
        self.root.title("LyricForge")
        self.root.geometry("1170x748")
        self.root.minsize(1000, 695)
        self.bg_paths = [path.resolve() for path in args.background]
        self.last_output = None
        self.preview = None
        self.busy = False
        self.events = queue.Queue()
        self.accent_cache = None
        self.status = tk.StringVar(value="Выберите музыку, текст и фон или откройте шаблон.")
        self.subtitle = tk.StringVar(value="Ожидает материалов")
        self.audio = tk.StringVar(value=str(args.audio or ""))
        self.lyrics = tk.StringVar(value=str(args.lyrics or ""))
        self.beats = tk.StringVar(value=str(args.beats or ""))
        self.start = tk.StringVar(value="0")
        self.duration = tk.StringVar(value="16")
        self.lyric_delay = tk.StringVar(value="0")
        self.batch_count = tk.StringVar(value="40")
        self.preset_name = tk.StringVar(value="Dusk Impact")
        self.values = {}
        self.configure_style()
        self.build()
        self.apply_template(replace(Template(), font=str(args.font or ""), family=args.family))
        self.fill_media()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def configure_style(self):
        self.root.configure(bg=BACKGROUND)
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BACKGROUND, foreground=INK, font=("TkDefaultFont", 10))
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Panel.TLabel", background=PANEL)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Title.TLabel", font=("TkDefaultFont", 17, "bold"))
        style.configure("Section.TLabel", background=PANEL, font=("TkDefaultFont", 11, "bold"))
        style.configure("TButton", background=FIELD, bordercolor="#424751", lightcolor=FIELD, darkcolor=FIELD,
                        padding=(9, 6))
        style.configure("Primary.TButton", background=ACCENT, bordercolor=ACCENT,
                        lightcolor=ACCENT, darkcolor=ACCENT)
        style.map("TButton", background=[("active", "#373e4a"), ("disabled", FIELD)])
        style.map("Primary.TButton", background=[("active", "#d03c51"), ("disabled", FIELD)])
        for field in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(field, fieldbackground=FIELD, bordercolor="#424751", lightcolor=FIELD,
                            darkcolor=FIELD, arrowcolor=INK, insertcolor=INK, foreground=INK)
            style.map(field, fieldbackground=[("readonly", FIELD)], foreground=[("readonly", INK)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=INK, rowheight=23)
        style.configure("Treeview.Heading", foreground=INK, background=FIELD, relief="flat",
                        bordercolor=FIELD, lightcolor=FIELD, darkcolor=FIELD)
        style.map("Treeview", background=[("selected", "#4b3441")])
        style.configure("TProgressbar", background=ACCENT, troughcolor=FIELD, bordercolor=FIELD)

    def build(self):
        header = ttk.Frame(self.root, padding=(16, 10))
        header.pack(fill="x")
        ttk.Label(header, text="LyricForge", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="  Монтаж по шаблону · 9:16", style="Muted.TLabel").pack(side="left")
        self.buttons = [
            ttk.Button(header, text="Экспорт 1080p", style="Primary.TButton", command=lambda: self.run("export")),
            ttk.Button(header, text="Пакет…", command=lambda: self.run("batch")),
            ttk.Button(header, text="Черновик 720p", command=lambda: self.run("preview")),
            ttk.Button(header, text="Перестроить", command=lambda: self.run("plan")),
        ]
        for button in self.buttons:
            button.pack(side="right", padx=(7, 0))

        body = ttk.Frame(self.root, padding=(12, 0, 12, 6))
        body.pack(fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        left, middle, right = [
            ttk.Frame(body, style="Panel.TFrame", padding=(12, 10)) for _ in range(3)
        ]
        for column, panel in enumerate((left, middle, right)):
            panel.grid(row=0, column=column, padx=(0 if column == 0 else 6, 0), sticky="nsew")
        self.source_panel(left)
        self.preview_panel(middle)
        self.template_panel(right)

        footer = ttk.Frame(self.root, padding=(14, 5, 14, 9))
        footer.pack(fill="x")
        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=95)
        self.progress.pack(side="left", padx=(0, 10))
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        self.root.bind("<Control-Return>", lambda _: self.run("plan"))

    def source_panel(self, panel):
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(10, weight=1)
        ttk.Label(panel, text="Материалы", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.path_row(panel, 1, "Музыка", self.audio, (("Аудио", "*.mp3 *.wav *.flac *.m4a"), ("Все файлы", "*")))
        self.path_row(panel, 3, "Текст: LRC, SRT, TXT", self.lyrics,
                      (("Текст", "*.lrc *.srt *.ass *.vtt *.txt"), ("Все файлы", "*")))
        self.path_row(panel, 5, "Ритм: muvid JSON (необязательно)", self.beats, (("JSON", "*.json"),))
        metrics = ttk.Frame(panel, style="Panel.TFrame")
        metrics.grid(row=7, column=0, sticky="ew", pady=(5, 8))
        for column, (label, variable) in enumerate((
            ("Старт, с", self.start), ("Длина, с", self.duration), ("Сдвиг текста", self.lyric_delay),
        )):
            ttk.Label(metrics, text=label, style="Panel.TLabel").grid(row=0, column=column, padx=(0, 5), sticky="w")
            ttk.Entry(metrics, textvariable=variable, width=8).grid(row=1, column=column, padx=(0, 5), sticky="ew")
        ttk.Label(panel, text="Фон · в порядке добавления", style="Section.TLabel").grid(row=9, column=0, sticky="w")
        self.media_list = tk.Listbox(panel, bg=FIELD, fg=INK, selectbackground="#673c48", borderwidth=0,
                                     highlightthickness=0, height=8, width=29, exportselection=False)
        self.media_list.grid(row=10, column=0, sticky="nsew", pady=6)
        controls = ttk.Frame(panel, style="Panel.TFrame")
        controls.grid(row=11, column=0, sticky="w")
        ttk.Button(controls, text="Добавить…", command=self.add_media).pack(side="left")
        ttk.Button(controls, text="Удалить", command=self.remove_media).pack(side="left", padx=5)
        batch = ttk.Frame(panel, style="Panel.TFrame")
        batch.grid(row=12, column=0, sticky="w", pady=(8, 0))
        ttk.Label(batch, text="Роликов в пакете", style="Panel.TLabel").pack(side="left", padx=(0, 7))
        ttk.Spinbox(batch, from_=1, to=100, textvariable=self.batch_count, width=5).pack(side="left")

    def path_row(self, panel, row, label, variable, filetypes):
        ttk.Label(panel, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w", pady=(9, 2))
        line = ttk.Frame(panel, style="Panel.TFrame")
        line.grid(row=row + 1, column=0, sticky="ew")
        ttk.Entry(line, textvariable=variable, width=24).pack(side="left", fill="x", expand=True)
        ttk.Button(line, text="…", width=3, command=lambda: self.pick(variable, filetypes)).pack(side="right")

    def preview_panel(self, panel):
        top = ttk.Frame(panel, style="Panel.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Монтаж", style="Section.TLabel").pack(side="left")
        ttk.Label(top, textvariable=self.subtitle, style="Panel.TLabel").pack(side="right")
        self.canvas = tk.Canvas(panel, width=180, height=320, bg="#101116", highlightthickness=0)
        self.canvas.pack(pady=(10, 6))
        self.canvas.create_rectangle(1, 1, 179, 319, outline=FIELD)
        self.canvas.create_text(90, 156, text="9:16", fill=MUTED, font=("TkDefaultFont", 17))
        self.open_button = ttk.Button(panel, text="Открыть последнее видео", command=self.open_output, state="disabled")
        self.open_button.pack()
        view = ttk.Frame(panel, style="Panel.TFrame")
        view.pack(fill="both", expand=True, pady=(9, 0))
        self.table = ttk.Treeview(view, columns=("time", "shot", "transition"), show="headings", height=7)
        for key, label, width in (("time", "Время", 75), ("shot", "Кадр", 150), ("transition", "Переход", 100)):
            self.table.heading(key, text=label)
            self.table.column(key, width=width, minwidth=55, stretch=(key == "shot"))
        bar = ttk.Scrollbar(view, command=self.table.yview)
        bar.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=bar.set)
        self.table.pack(side="left", fill="both", expand=True)

    def template_panel(self, panel):
        header = ttk.Frame(panel, style="Panel.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="Шаблон", style="Section.TLabel").pack(side="left")
        menu = ttk.Combobox(header, textvariable=self.preset_name, values=tuple(PRESETS), width=15, state="readonly")
        menu.pack(side="right")
        menu.bind("<<ComboboxSelected>>", self.select_preset)
        body = ttk.Frame(panel, style="Panel.TFrame")
        body.pack(fill="both", pady=7)
        for row, (key, label) in enumerate((
            ("name", "Название"), ("shot_seconds", "Шаг монтажа, с"), ("transition_frames", "Переход, кадров"),
            ("transitions", "Цикл переходов"), ("animations", "Цикл текста"), ("emphasis_every", "Красный акцент"),
            ("contrast", "Контраст"), ("brightness", "Экспозиция"), ("saturation", "Насыщенность"),
            ("cool_shadows", "Холодные тени"), ("sharpen", "Резкость"), ("seed", "Seed"), ("family", "Имя шрифта"),
        )):
            ttk.Label(body, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w", padx=(0, 7), pady=2)
            self.values[key] = tk.StringVar()
            ttk.Entry(body, textvariable=self.values[key], width=19).grid(row=row, column=1, sticky="ew")
        self.values["font"] = tk.StringVar()
        font_line = ttk.Frame(panel, style="Panel.TFrame")
        font_line.pack(fill="x")
        ttk.Entry(font_line, textvariable=self.values["font"], width=19).pack(side="left", fill="x", expand=True)
        ttk.Button(font_line, text="Шрифт…", command=lambda: self.pick(self.values["font"], (("Шрифт", "*.ttf *.otf"),))
                   ).pack(side="right", padx=(3, 0))
        for field, names in (("transitions", TRANSITIONS), ("animations", TEXT_ANIMATIONS)):
            line = ttk.Frame(panel, style="Panel.TFrame")
            line.pack(fill="x", pady=(6, 0))
            choice = ttk.Combobox(line, values=tuple(names), state="readonly", width=18)
            choice.set(next(iter(names)))
            choice.pack(side="left")
            ttk.Button(line, text="+", width=3,
                       command=lambda f=field, c=choice: self.append_option(f, c.get())).pack(side="right")
        files = ttk.Frame(panel, style="Panel.TFrame")
        files.pack(fill="x", pady=(10, 0))
        ttk.Button(files, text="Открыть…", command=self.open_template).pack(side="left")
        ttk.Button(files, text="Сохранить…", command=self.write_template).pack(side="right")

    def fill_media(self):
        self.media_list.delete(0, "end")
        for path in self.bg_paths:
            self.media_list.insert("end", path.name)

    def add_media(self):
        paths = filedialog.askopenfilenames(
            filetypes=(("Фото и видео", "*.mp4 *.mov *.webm *.jpg *.jpeg *.png *.webp"), ("Все файлы", "*"))
        )
        for name in paths:
            path = Path(name).resolve()
            if path not in self.bg_paths:
                self.bg_paths.append(path)
        self.fill_media()

    def remove_media(self):
        for index in reversed(self.media_list.curselection()):
            del self.bg_paths[index]
        self.fill_media()

    @staticmethod
    def pick(variable, filetypes):
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            variable.set(path)

    def append_option(self, field, option):
        current = self.values[field].get().rstrip(" ,")
        self.values[field].set(f"{current}, {option}" if current else option)

    def apply_template(self, template):
        for key, variable in self.values.items():
            value = getattr(template, key)
            variable.set(", ".join(value) if isinstance(value, tuple) else str(value))

    def select_preset(self, _event):
        chosen = PRESETS[self.preset_name.get()]
        self.apply_template(replace(chosen, font=self.values["font"].get(), family=self.values["family"].get()))

    def template(self):
        fields = {key: value.get().strip() for key, value in self.values.items()}
        for key in ("shot_seconds", "contrast", "brightness", "saturation", "cool_shadows", "sharpen"):
            fields[key] = float(fields[key].replace(",", "."))
        for key in ("transition_frames", "emphasis_every", "seed"):
            fields[key] = int(fields[key])
        for key in ("transitions", "animations"):
            fields[key] = tuple(part.strip() for part in fields[key].split(",") if part.strip())
        return Template(**fields)

    def open_template(self):
        path = filedialog.askopenfilename(filetypes=(("LyricForge JSON", "*.json"),))
        if path:
            try:
                self.apply_template(load_template(Path(path)))
                self.status.set(f"Шаблон открыт: {Path(path).name}")
            except (OSError, ValueError, TypeError, KeyError) as error:
                messagebox.showerror("Шаблон не открыт", str(error))

    def write_template(self):
        try:
            template = self.template()
            path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=(("LyricForge JSON", "*.json"),))
            if path:
                save_template(Path(path), template)
                self.status.set(f"Шаблон сохранён: {Path(path).name}")
        except (OSError, ValueError) as error:
            messagebox.showerror("Шаблон не сохранён", str(error))

    def open_output(self):
        if not self.last_output:
            return
        if os.name == "nt":
            os.startfile(str(self.last_output))
        elif sys.platform == "darwin" or shutil.which("xdg-open"):
            launcher = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([launcher, str(self.last_output)])
        else:
            messagebox.showinfo("Готовый MP4", str(self.last_output))

    def run(self, action):
        if self.busy:
            return
        try:
            template = self.template()
            audio, lyrics = Path(self.audio.get()), Path(self.lyrics.get())
            beat_map = Path(self.beats.get()) if self.beats.get() else None
            if not audio.is_file() or not lyrics.is_file() or not self.bg_paths:
                raise ValueError("Укажите музыкальный файл, текст и хотя бы один фон.")
            start = number(float(self.start.get().replace(",", ".")), 0, 86400)
            duration = number(float(self.duration.get().replace(",", ".")), 10, 20)
            delay = number(float(self.lyric_delay.get().replace(",", ".")), -10, max(0, duration - 0.5))
            if template.font and not Path(template.font).is_file():
                raise ValueError("Файл шрифта не найден; выберите его заново.")
            outputs = []
            if action == "batch":
                count = integer(int(self.batch_count.get()), 1, 100)
                directory = filedialog.askdirectory(mustexist=True)
                if not directory:
                    return
                outputs = [Path(directory) / f"lyric-{number:03d}.mp4" for number in range(1, count + 1)]
                if any(output.exists() for output in outputs):
                    raise ValueError("В этой папке уже есть файлы пакета. Выберите другую папку.")
            elif action != "plan":
                default_name = "lyric-preview.mp4" if action == "preview" else "lyric-video.mp4"
                name = filedialog.asksaveasfilename(
                    initialfile=default_name, defaultextension=".mp4", filetypes=(("MP4", "*.mp4"),)
                )
                if not name:
                    return
                outputs = [Path(name)]
        except (ValueError, OSError) as error:
            messagebox.showerror("Проверьте параметры", str(error))
            return
        self.busy = True
        for button in self.buttons:
            button.configure(state="disabled")
        self.status.set("Анализ музыки и сборка таймлайна…")
        self.progress.start(12)
        threading.Thread(
            target=self.process,
            args=(action, template, audio, lyrics, beat_map, tuple(self.bg_paths), start, duration, delay, outputs),
            daemon=True,
        ).start()
        self.root.after(70, self.read_events)

    def process(self, action, template, audio, lyrics, beat_map, paths, start, duration, delay, outputs):
        try:
            ffmpeg, ffprobe = media_tool("ffmpeg"), media_tool("ffprobe")
            if start + duration > probe_duration(ffprobe, audio, "a:0") + 0.004:
                raise ValueError("Выбранный фрагмент выходит за конец музыкального файла.")
            backgrounds = [Background(path, None if path.suffix.lower() in PHOTOS
                                      else probe_duration(ffprobe, path, "v:0")) for path in paths]
            audio_stat = audio.stat()
            key = audio.resolve(), audio_stat.st_mtime_ns, audio_stat.st_size, start, duration
            if beat_map:
                accents = import_beat_grid(beat_map, start, duration)
            else:
                if not self.accent_cache or self.accent_cache[0] != key:
                    self.accent_cache = key, audio_accents(ffmpeg, audio, start, duration)
                accents = self.accent_cache[1]
            timed = import_subtitles(lyrics) if lyrics.suffix.lower() in SUBTITLE_FORMATS else None
            text = lyrics.read_text(encoding="utf-8-sig") if timed is None else ""
            recipe, lines = build_recipe(
                template, backgrounds, text,
                start, duration, accents, delay, timed_lyrics=timed,
            )
            self.events.put(("plan", (recipe, paths, len(accents), timed is None and lyrics.suffix.lower() != ".lrc")))
            if outputs:
                font = Path(template.font).resolve() if template.font else None
                if not font and getattr(sys, "frozen", False):
                    bundled = Path(sys.executable).parent / "fonts" / "DejaVuSans.ttf"
                    if bundled.is_file() and template.family == "DejaVu Sans":
                        font = bundled
                jobs = batch_recipes(template, backgrounds, text, start, duration, accents, delay,
                                     len(outputs), timed_lyrics=timed) if action == "batch" else [(recipe, lines)]
                for index, (output, (recipe, lines)) in enumerate(zip(outputs, jobs, strict=True), start=1):
                    if action == "batch" and output.exists():
                        raise ValueError(f"Файл уже существует: {output.name}")
                    self.events.put(("working", f"Рендеринг MP4 · {index}/{len(outputs)}"))
                    render(Namespace(output=output, height=1280 if action == "preview" else 1920,
                                     ffmpeg=ffmpeg, font=font, family=template.family), recipe,
                           explicit=(audio.resolve(), paths, lines))
                first_cue = recipe["lyrics"][0]["in"] / FPS
                poster = subprocess.run(
                    [ffmpeg, "-v", "error", "-ss", str(min(first_cue + 0.18, duration - 0.1)), "-i", str(output),
                     "-frames:v", "1", "-vf", "scale=180:320", "-f", "image2pipe", "-vcodec", "png", "-"],
                    check=False, capture_output=True, creationflags=NO_WINDOW,
                )
                self.events.put(("result", (output.resolve(), poster.stdout, len(outputs))))
            self.events.put(("done", None))
        except subprocess.CalledProcessError as error:
            message = (error.stderr or b"").decode(errors="replace").strip()
            self.events.put(("error", message[-3000:] or str(error)))
        except (ValueError, OSError, KeyError, TypeError) as error:
            self.events.put(("error", str(error)))

    def read_events(self):
        while True:
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "plan":
                recipe, paths, accents, approximate = data
                self.table.delete(*self.table.get_children())
                frame = 0
                for shot in recipe["shots"]:
                    transition = shot.get("transition_out")
                    self.table.insert("", "end", values=(
                        f"{frame / FPS:05.2f}", paths[shot["file"]].name, transition["effect"] if transition else "—"
                    ))
                    frame += shot["frames"]
                self.subtitle.set(f"{len(recipe['shots'])} кадров · {accents} акцентов")
                self.status.set("TXT: тайминг черновой. Для синхронизации используйте LRC или SRT."
                                if approximate else "Тайминг текста взят из файла.")
            elif kind == "working":
                self.status.set(data)
            elif kind == "result":
                self.last_output, png, count = data
                if png:
                    self.preview = tk.PhotoImage(data=base64.b64encode(png))
                    self.canvas.delete("all")
                    self.canvas.create_image(90, 160, image=self.preview)
                self.open_button.configure(state="normal")
                self.status.set(f"Готово: {count} MP4" if count > 1 else f"Готово: {self.last_output.name}")
            elif kind in ("done", "error"):
                self.busy = False
                self.progress.stop()
                for button in self.buttons:
                    button.configure(state="normal")
                if kind == "error":
                    self.status.set("Не удалось выполнить операцию.")
                    messagebox.showerror("LyricForge", data)
        if self.busy:
            self.root.after(70, self.read_events)

    def close(self):
        if self.busy:
            messagebox.showinfo("LyricForge", "Дождитесь завершения текущей задачи.")
        else:
            self.root.destroy()
