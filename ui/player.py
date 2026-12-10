import flet as ft
from core.indexer import search as semantic_search

def build_search_panel(on_seek, on_results) -> ft.Column:
    results_list = ft.ListView(
        controls=[],
        spacing=4,
        expand=True,
        padding=ft.Padding(top=4, bottom=4, left=0, right=0),
    )

    query_field = ft.TextField(
        hint_text='Search: "where did they fix the bug?" or "F1 pit stop"',
        border_radius=8,
        expand=True,
        text_size=13,
    )

    async def on_search(e):
        q = query_field.value.strip()
        if not q:
            return

        hits = semantic_search(q, n_results=8)
        on_results(hits)
        results_list.controls.clear()

        if not hits:
            results_list.controls.append(
                ft.Text("No results found.", size=12, color=ft.Colors.ON_SURFACE)
            )
        else:
            for hit in hits:
                ts = hit["start"]
                mins = int(ts // 60)
                secs = int(ts % 60)
                time_label = f"{mins:02d}:{secs:02d}"
                speech = hit["text"][:70]
                visual = hit.get("visual_summary", "")

                async def card_click(e, t=ts):
                    await on_seek(t)

                rows = [
                    ft.Row([
                        ft.Text(time_label, size=12, weight=ft.FontWeight.W_600,
                                color=ft.Colors.ORANGE),
                        ft.Text(speech, size=12, color=ft.Colors.ON_SURFACE, expand=True),
                    ], spacing=8),
                ]
                if visual:
                    rows.append(
                        ft.Text(visual, size=11, color=ft.Colors.BLUE, italic=True)
                    )

                card = ft.Container(
                    content=ft.Column(rows, spacing=2, tight=True),
                    padding=ft.Padding(left=10, right=10, top=8, bottom=8),
                    border_radius=6,
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    on_click=card_click,
                    ink=True,
                )
                results_list.controls.append(card)

        page = results_list.page
        if page:
            page.update()
        else:
            results_list.update()

    search_row = ft.Row([
        query_field,
        ft.IconButton(ft.Icons.SEARCH, on_click=on_search, tooltip="Search"),
    ])

    return ft.Column(
        controls=[
            ft.Text("Search", size=13, weight=ft.FontWeight.W_500,
                    color=ft.Colors.ON_SURFACE),
            search_row,
            results_list,
        ],
        spacing=8,
        expand=True,
    )