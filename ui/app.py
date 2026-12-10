import flet as ft
import flet_video as fv
import json
import os
import threading
from ui.timeline import build_timeline
from ui.player import build_search_panel
from ui.chapters_panel import build_chapters_panel

def load_data():
    transcript, visual_changes = [], []
    if os.path.exists("data/transcript.json"):
        with open("data/transcript.json") as f:
            transcript = json.load(f)
    if os.path.exists("data/visual_changes.json"):
        with open("data/visual_changes.json") as f:
            visual_changes = json.load(f)
    return transcript, visual_changes

def run():
    async def main(page: ft.Page):
        page.title = "ChronoStream"
        page.theme_mode = ft.ThemeMode.DARK
        page.padding = 0
        page.spacing = 0
        page.scroll = None  # page itself doesn't scroll; inner Column does

        state = {
            "transcript": [],
            "visual_changes": [],
            "search_hits": [],
            "video_path": None,
        }

        file_picker = ft.FilePicker()

        current_ts = ft.Text("00:00", size=16, weight=ft.FontWeight.W_600)
        status_bar = ft.Text(
            "Ready — open a file or paste a URL",
            size=11,
            color=ft.Colors.ON_SURFACE,
        )
        privacy_icon = ft.Icon(ft.Icons.LOCK, color=ft.Colors.GREEN, size=16)
        privacy_label = ft.Text("Offline", size=11, color=ft.Colors.GREEN)

        progress = ft.ProgressBar(
            value=None,
            visible=False,
            color=ft.Colors.ORANGE,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )

        async def on_video_load(e):
            await video.play()

        async def on_video_error(e):
            _status(f"Player error: {e.data}")

        video = fv.Video(
            playlist=[],
            autoplay=False,
            expand=True,
            fill_color=ft.Colors.BLACK,
            on_load=on_video_load,
            on_error=on_video_error,
        )

        no_video_overlay = ft.Container(
            content=ft.Column([
                ft.Icon(ft.Icons.UPLOAD_FILE, size=48, color=ft.Colors.ON_SURFACE),
                ft.Text("Click to open a video file", size=14, color=ft.Colors.ON_SURFACE),
                ft.Text(".mp4  .mkv  .avi  .mov  .webm", size=11, color=ft.Colors.ON_SURFACE),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
            alignment=ft.Alignment(x=0, y=0),
            expand=True,
            ink=True,
        )

        # Fixed height video area — does not expand, always 300px
        video_stack = ft.Stack(
            controls=[video, no_video_overlay],
            height=300,
        )

        timeline_container = ft.Container(content=ft.Text(""))
        chapters_col = ft.Container(content=build_chapters_panel(lambda ts: None))

        # Search panel with fixed height so it's always visible and scrollable
        search_panel = ft.Container(
            content=build_search_panel(None, lambda hits: None),
            height=320,
        )

        # ── helpers ──────────────────────────────────────────────────────────

        def _status(msg: str, progress_visible=None):
            status_bar.value = msg
            if progress_visible is not None:
                progress.visible = progress_visible
            page.update()

        def _refresh_timeline():
            timeline_container.content = build_timeline(
                state["transcript"], state["visual_changes"],
                state["search_hits"], on_seek,
            )
            page.update()

        async def on_seek(ts: float):
            mins, secs = int(ts // 60), int(ts % 60)
            current_ts.value = f"{mins:02d}:{secs:02d}"
            status_bar.value = f"Jumped to {mins:02d}:{secs:02d}"
            if state["video_path"]:
                await video.seek(ft.Duration(seconds=int(ts)))
            page.update()

        def on_search_results(hits: list):
            state["search_hits"] = hits
            _refresh_timeline()

        # Rebuild search panel with real callbacks after on_seek is defined
        search_panel.content = build_search_panel(on_seek, on_search_results)

        # ── pipeline ─────────────────────────────────────────────────────────

        def _run_pipeline(video_path: str):
            from core.transcriber import transcribe
            from core.frame_sampler import sample_frames
            from core.change_detector import detect_changes
            from core.indexer import build_index
            from core.chapters import generate_chapters

            def _log(msg):
                _status(msg, progress_visible=True)

            try:
                transcript = transcribe(video_path, on_progress=_log)
                state["transcript"] = transcript
                chapters_col.content = build_chapters_panel(on_seek)
                _refresh_timeline()

                frames = sample_frames(video_path, on_progress=_log)

                _log("Detecting visual changes...")
                changes = detect_changes(frames)
                state["visual_changes"] = changes
                _refresh_timeline()

                _log("Building semantic index...")
                build_index(transcript, changes)

                _log("Generating chapters...")
                chapters = generate_chapters(transcript)
                chapters_col.content = build_chapters_panel(on_seek)
                page.update()

                _status(
                    f"Done — {len(transcript)} segments · "
                    f"{len(changes)} visual changes · "
                    f"{len(chapters)} chapters",
                    progress_visible=False,
                )
            except Exception as ex:
                _status(f"Pipeline error: {ex}", progress_visible=False)

        # ── player ───────────────────────────────────────────────────────────

        async def _load_player(path: str):
            state["video_path"] = path
            no_video_overlay.visible = False
            video.playlist.clear()
            video.playlist.append(fv.VideoMedia(resource=path))
            page.update()

        async def open_file_click(e):
            files = await file_picker.pick_files(
                allowed_extensions=["mp4", "mkv", "avi", "mov", "webm"]
            )
            if not files or not files[0].path:
                return
            path = files[0].path
            _status(f"Opening: {os.path.basename(path)}...", progress_visible=True)
            await _load_player(path)
            threading.Thread(target=_run_pipeline, args=(path,), daemon=True).start()

        no_video_overlay.on_click = open_file_click

        # ── URL paste ─────────────────────────────────────────────────────────

        url_field = ft.TextField(
            hint_text="Paste YouTube or Twitch URL...",
            border_radius=8,
            expand=True,
            text_size=13,
            height=40,
        )

        async def submit_url(e):
            url = url_field.value.strip()
            if not url or not (url.startswith("http://") or url.startswith("https://")):
                _status("Invalid URL")
                return
            url_field.value = ""
            page.update()

            def _download_then_run():
                import asyncio
                from core.ingestion import download_url

                def _log(msg):
                    _status(msg, progress_visible=True)

                try:
                    path = download_url(url, on_progress=_log)
                except Exception as ex:
                    _status(f"Download error: {ex}", progress_visible=False)
                    return

                asyncio.run_coroutine_threadsafe(_load_player(path), page.loop).result()
                _run_pipeline(path)

            threading.Thread(target=_download_then_run, daemon=True).start()

        # ── privacy toggle ────────────────────────────────────────────────────

        def toggle_privacy(e):
            on = privacy_label.value == "Offline"
            privacy_icon.color = ft.Colors.ORANGE if on else ft.Colors.GREEN
            privacy_label.value = "Network enabled" if on else "Offline"
            privacy_label.color = privacy_icon.color
            page.update()

        # ── layout ────────────────────────────────────────────────────────────

        header = ft.Container(
            content=ft.Row([
                ft.Text("ChronoStream", size=20, weight=ft.FontWeight.W_600),
                ft.Container(expand=True),
                ft.Row([privacy_icon, privacy_label], spacing=4),
                ft.Switch(value=True, on_change=toggle_privacy, active_color=ft.Colors.GREEN),
                ft.Container(width=12),
                ft.ElevatedButton(
                    "Open File", icon=ft.Icons.FOLDER_OPEN, on_click=open_file_click
                ),
                ft.Container(width=8),
                current_ts,
            ], spacing=8),
            padding=ft.Padding(left=20, right=20, top=14, bottom=14),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )

        url_row = ft.Row([
            ft.Icon(ft.Icons.LINK, size=18, color=ft.Colors.ON_SURFACE),
            url_field,
            ft.IconButton(
                ft.Icons.DOWNLOAD, on_click=submit_url, tooltip="Download & process"
            ),
        ], spacing=8)

        # Chapters sidebar — fixed width column on the left, scrolls independently
        chapters_sidebar = ft.Container(
            content=ft.Column(
                [chapters_col],
                scroll=ft.ScrollMode.AUTO,
            ),
            width=220,
            padding=ft.Padding(left=16, right=16, top=16, bottom=16),
            border=ft.Border(right=ft.BorderSide(0.5, ft.Colors.OUTLINE_VARIANT)),
        )

        # Main content column — scrollable, natural heights, no expand conflicts
        main_content = ft.Column(
            controls=[
                video_stack,
                progress,
                ft.Container(
                    content=url_row,
                    padding=ft.Padding(left=16, right=16, top=8, bottom=8),
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                ),
                ft.Container(
                    content=timeline_container,
                    padding=ft.Padding(left=16, right=16, top=12, bottom=12),
                    border=ft.Border(
                        bottom=ft.BorderSide(0.5, ft.Colors.OUTLINE_VARIANT)
                    ),
                ),
                ft.Container(
                    content=search_panel,
                    padding=ft.Padding(left=16, right=16, top=12, bottom=16),
                ),
            ],
            spacing=0,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )

        body = ft.Row(
            controls=[chapters_sidebar, main_content],
            spacing=0,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        footer = ft.Container(
            content=status_bar,
            padding=ft.Padding(left=20, right=20, top=6, bottom=6),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )

        page.add(header, ft.Container(content=body, expand=True), footer)

        t, v = load_data()
        if t:
            state["transcript"] = t
            state["visual_changes"] = v
            chapters_col.content = build_chapters_panel(on_seek)
            _refresh_timeline()

    ft.app(target=main)