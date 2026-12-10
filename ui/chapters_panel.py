import flet as ft
import json
import os

def load_chapters() -> list[dict]:
    if not os.path.exists("data/chapters.json"):
        return []
    with open("data/chapters.json") as f:
        return json.load(f)

def build_chapters_panel(on_seek) -> ft.Column:
    chapters = load_chapters()

    if not chapters:
        return ft.Column([
            ft.Text("Chapters", size=13, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE),
            ft.Text("No chapters yet.", size=12, color=ft.Colors.ON_SURFACE),
        ], spacing=8)

    items = []
    for ch in chapters:
        async def row_click(e, t=ch["timestamp"]):
            await on_seek(t)

        row = ft.Container(
            content=ft.Row([
                ft.Text(ch["timestamp_str"], size=12, weight=ft.FontWeight.W_600,
                        color=ft.Colors.ORANGE_300, width=48),
                ft.Text(ch["title"], size=13, expand=True),
            ], spacing=10),
            padding=ft.Padding(left=8, right=8, top=6, bottom=6),
            border_radius=6,
            on_click=row_click,
            ink=True,
        )
        items.append(row)

    return ft.Column([
        ft.Text("Chapters", size=13, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE),
        ft.Column(items, spacing=2, scroll=ft.ScrollMode.AUTO),
    ], spacing=8)
