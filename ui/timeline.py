import flet as ft
from core.summarizer import get_context_window

def build_timeline(
    transcript: list[dict],
    visual_changes: list[dict],
    search_hits: list[dict],
    on_seek
) -> ft.Column:
    if not transcript:
        return ft.Column([ft.Text("No transcript loaded.", size=13)])

    change_times = {c["timestamp"] for c in visual_changes}
    hit_times = {h["start"] for h in search_hits}

    # Shared HUD popup — one instance, repositioned on hover
    hud_visual = ft.Text("", size=11, color=ft.Colors.ORANGE_200, weight=ft.FontWeight.W_500)
    hud_speech = ft.Text("", size=11, color=ft.Colors.ON_SURFACE)

    hud = ft.Container(
        content=ft.Column([hud_visual, hud_speech], spacing=4, tight=True),
        visible=False,
        bgcolor=ft.Colors.with_opacity(0.96, ft.Colors.GREY_900),
        border=ft.Border(
            top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT),
            bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT),
            left=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT),
            right=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT),
        ),
        border_radius=6,
        padding=ft.Padding(left=10, right=10, top=8, bottom=8),
        width=280,
        top=28,
        left=0,
    )

    markers = []
    step = max(1, int(len(transcript) // 60))
    marker_data = []

    for seg in transcript[::step]:
        ts = seg["start"]
        is_change = any(abs(ts - ct) < 6 for ct in change_times)
        is_hit = any(abs(ts - ht) < 6 for ht in hit_times)

        speech_ctx = get_context_window(transcript, ts, window=5.0)

        visual_ctx = ""
        if is_change:
            nearest = min(visual_changes, key=lambda c: abs(c["timestamp"] - ts))
            raw = nearest.get("change_type", "visual shift").replace("_", " ").title()
            visual_ctx = f"[{raw}]"

        if is_hit:
            color = ft.Colors.YELLOW
            size = 14
        elif is_change:
            color = ft.Colors.ORANGE
            size = 12
        else:
            color = ft.Colors.BLUE
            size = 8

        marker_data.append((ts, color, size, visual_ctx, speech_ctx))

    for idx, (ts, color, size, visual_ctx, speech_ctx) in enumerate(marker_data):
        speech_preview = ""
        if speech_ctx:
            words = speech_ctx.split()
            speech_preview = " ".join(words[:18]) + ("..." if len(words) > 18 else "")

        def make_hover(v_ctx, s_ctx, dot_idx):
            def on_hover(e):
                if e.data == "true":
                    hud_visual.value = v_ctx if v_ctx else ""
                    hud_visual.visible = bool(v_ctx)
                    hud_speech.value = s_ctx if s_ctx else ""
                    # Offset HUD so it doesn't overflow right edge for late dots
                    offset = min(dot_idx * (size + 3), 200)
                    hud.left = max(0, offset - 20)
                    hud.visible = True
                else:
                    hud.visible = False
                hud.update()
            return on_hover

        async def make_click(t):
            async def click(e):
                await on_seek(t)
            return click

        async def dot_click(e, t=ts):
            await on_seek(t)

        dot = ft.Container(
            width=size,
            height=size,
            border_radius=size // 2,
            bgcolor=color,
            on_hover=make_hover(visual_ctx, speech_preview, idx),
            on_click=dot_click,
        )
        markers.append(dot)

    markers_row = ft.Row(markers, wrap=False, spacing=3)

    timeline_stack = ft.Stack(
        controls=[
            ft.Container(content=markers_row, padding=ft.Padding(left=0, right=0, top=0, bottom=0)),
            hud,
        ],
        height=80,
    )

    legend = ft.Row([
        ft.Container(width=10, height=10, border_radius=5, bgcolor=ft.Colors.YELLOW_400),
        ft.Text("Search match", size=11, color=ft.Colors.ON_SURFACE),
        ft.Container(width=10, height=10, border_radius=5, bgcolor=ft.Colors.ORANGE_400),
        ft.Text("Visual change", size=11, color=ft.Colors.ON_SURFACE),
        ft.Container(width=8, height=8, border_radius=4, bgcolor=ft.Colors.BLUE_300),
        ft.Text("Speech", size=11, color=ft.Colors.ON_SURFACE),
    ], spacing=6)

    return ft.Column([
        ft.Text("Timeline", size=13, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE),
        timeline_stack,
        legend,
    ], spacing=8)
