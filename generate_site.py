#!/usr/bin/env python3

import datetime as dt
import html
import json
from zoneinfo import ZoneInfo

import requests

API_BASE = "https://api.hfs.purdue.edu/menus/v2"
TZ = ZoneInfo("America/Indiana/Indianapolis")


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def get_json(url):
    r = requests.get(
        url,
        timeout=30,
        headers={
            "User-Agent": "purdue-menu-agent/1.0"
        },
    )
    r.raise_for_status()
    return r.json()


def get_locations():
    data = get_json(f"{API_BASE}/locations/")
    return [
        l
        for l in data["Location"]
        if l.get("Type") == "Dining Courts"
    ]


def get_menu(location_name, date_str):
    url = (
        f"{API_BASE}/locations/"
        f"{requests.utils.quote(location_name)}/"
        f"{date_str}"
    )

    print(url)

    r = requests.get(url, timeout=30)

    if r.status_code != 200:
        return None

    return r.json()


def build_data():
    date_str = dt.datetime.now(TZ).strftime("%Y-%m-%d")

    menus = {}

    for location in get_locations():

        location_name = location["Name"]

        menu = get_menu(
            location_name,
            date_str,
        )

        if menu:
            menus[location_name] = menu

    return menus


def generate_report(menus):
    lines = []

    lines.append("# Purdue Dining Report")
    lines.append("")

    generated = dt.datetime.now(TZ).strftime(
        "%Y-%m-%d %H:%M:%S %Z"
    )

    lines.append(f"Generated: {generated}")
    lines.append("")

    total_items = 0
    total_vegetarian = 0

    for location, menu in menus.items():

        lines.append(f"## {location}")
        lines.append("")

        for meal in menu.get("Meals", []):

            lines.append(
                f"### {meal['Name']}"
            )
            lines.append("")

            for station in meal.get(
                "Stations",
                []
            ):

                lines.append(
                    f"#### {station['Name']}"
                )

                for item in station.get(
                    "Items",
                    []
                ):
                    veg = (
                        " (Vegetarian)"
                        if item.get(
                            "IsVegetarian"
                        )
                        else ""
                    )

                    lines.append(
                        f"- {item['Name']}{veg}"
                    )

                    total_items += 1

                    if item.get(
                        "IsVegetarian"
                    ):
                        total_vegetarian += 1

                lines.append("")

    lines.append("# Summary")
    lines.append("")
    lines.append(
        f"Total items: {total_items}"
    )
    lines.append(
        f"Vegetarian items: {total_vegetarian}"
    )

    return "\n".join(lines)


def generate_html(menus):
    generated = dt.datetime.now(TZ).strftime(
        "%Y-%m-%d %H:%M:%S %Z"
    )

    body = []

    body.append(
        "<h1>Purdue Residential Dining Menus</h1>"
    )

    body.append(
        f"<p>Last Updated: {esc(generated)}</p>"
    )

    for location, menu in menus.items():

        body.append(
            f"<section><h2>{esc(location)}</h2>"
        )

        body.append(
            f"<p><strong>Date:</strong> {esc(menu['Date'])}</p>"
        )

        for meal in menu.get(
            "Meals",
            []
        ):

            body.append(
                f"<h3>{esc(meal['Name'])}</h3>"
            )

            for station in meal.get(
                "Stations",
                []
            ):

                body.append(
                    f"<h4>{esc(station['Name'])}</h4>"
                )

                body.append("<ul>")

                for item in station.get(
                    "Items",
                    []
                ):

                    veggie = (
                        " 🌱"
                        if item.get(
                            "IsVegetarian"
                        )
                        else ""
                    )

                    body.append(
                        f"<li>{esc(item['Name'])}{veggie}</li>"
                    )

                body.append("</ul>")

        body.append("</section><hr>")

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Purdue Dining Menus</title>
<meta name="viewport"
      content="width=device-width,initial-scale=1">
<style>
body {{
    max-width: 1200px;
    margin: auto;
    padding: 1rem;
    font-family: system-ui, sans-serif;
}}
</style>
</head>
<body>
{''.join(body)}
</body>
</html>
"""


def main():
    menus = build_data()

    with open(
        "menus.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(
            menus,
            f,
            indent=2,
            ensure_ascii=False,
        )

    with open(
        "report.md",
        "w",
        encoding="utf-8",
    ) as f:
        f.write(
            generate_report(menus)
        )

    with open(
        "index.html",
        "w",
        encoding="utf-8",
    ) as f:
        f.write(
            generate_html(menus)
        )

    print("Generated:")
    print("  menus.json")
    print("  report.md")
    print("  index.html")


if __name__ == "__main__":
    main()