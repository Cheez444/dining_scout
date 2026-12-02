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
        location
        for location in data["Location"]
        if location.get("Type") in {
            "Dining Courts",
            "Quick Bites",
        }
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
            menu["_location_type"] = location.get(
                "Type",
                "Unknown"
            )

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
    generated = dt.datetime.now(TZ)

    timestamp = generated.strftime(
        "%Y-%m-%d %H:%M:%S %Z"
    )

    body = []

    body.append("<main>")

    body.append(
        "<h1>Purdue Residential Dining Menus</h1>"
    )

    body.append(
        f"<p>"
        f"<strong>Last Updated:</strong> "
        f"<time datetime='{generated.isoformat()}'>"
        f"{esc(timestamp)}"
        f"</time>"
        f"</p>"
    )

    body.append(
        "<p>"
        "Source: Purdue University Housing and Food Services"
        "</p>"
    )

    for location_name, menu in sorted(
        menus.items()
    ):

        body.append(
            f"<article "
            f"data-location='{esc(location_name)}'>"
        )

        body.append(
            f"<h2>{esc(location_name)}</h2>"
        )

        body.append(
            f"<p><strong>Type:</strong> "
            f"{esc(menu.get('_location_type', 'Unknown'))}"
            f"</p>"
        )

        body.append(
            f"<p>"
            f"<strong>Date:</strong> "
            f"<time>{esc(menu['Date'])}</time>"
            f"</p>"
        )

        meals = menu.get("Meals", [])

        if not meals:
            body.append(
                "<p>No meals available.</p>"
            )

        for meal in meals:

            meal_name = meal.get(
                "Name",
                "Unknown Meal",
            )

            body.append(
                f"<section "
                f"data-meal='{esc(meal_name)}'>"
            )

            body.append(
                f"<h3>{esc(meal_name)}</h3>"
            )

            hours = meal.get("Hours")

            if isinstance(hours, dict):
                start = hours.get("StartTime", "")
                end = hours.get("EndTime", "")
            else:
                start = ""
                end = ""

            if start and end:
                body.append(
                    f"<p>"
                    f"Hours: "
                    f"{esc(start)} - {esc(end)}"
                    f"</p>"
                )

            stations = meal.get(
                "Stations",
                []
            )

            if not stations:
                body.append(
                    "<p>No stations listed.</p>"
                )

            for station in stations:

                station_name = station.get(
                    "Name",
                    "Unnamed Station",
                )

                items = station.get(
                    "Items",
                    []
                )

                body.append(
                    f"<section "
                    f"data-station='{esc(station_name)}'>"
                )

                body.append(
                    f"<h4>{esc(station_name)}</h4>"
                )

                if items:

                    item_names = []

                    for item in items:
                        item_name = item.get(
                            "Name",
                            ""
                        )

                        if item_name:
                            item_names.append(
                                item_name
                            )

                    body.append(
                        "<p><strong>Menu Items:</strong> "
                        f"{esc(', '.join(item_names))}"
                        "</p>"
                    )

                    body.append("<ul>")

                    for item in items:

                        item_name = item.get(
                            "Name",
                            ""
                        )

                        vegetarian = item.get(
                            "IsVegetarian",
                            False,
                        )

                        body.append(
                            "<li "
                            f"data-item='{esc(item_name)}' "
                            f"data-vegetarian='{str(vegetarian).lower()}'>"
                            f"{esc(item_name)}"
                            f"{' 🌱' if vegetarian else ''}"
                            "</li>"
                        )

                    body.append("</ul>")

                else:
                    body.append(
                        "<p>No items listed.</p>"
                    )

                body.append(
                    "</section>"
                )

            body.append(
                "</section>"
            )

        body.append(
            "</article><hr>"
        )

    body.append("</main>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>Purdue Residential Dining Menus</title>

<meta name="generator"
      content="Purdue Dining Agent">

<style>
body {{
    font-family: system-ui, sans-serif;
    max-width: 1200px;
    margin: 0 auto;
    padding: 1rem;
    line-height: 1.5;
}}

main {{
    width: 100%;
}}

article {{
    margin-bottom: 2rem;
}}

ul {{
    margin-bottom: 1rem;
}}

time {{
    font-weight: 500;
}}

h2 {{
    margin-top: 2rem;
}}

h3 {{
    margin-top: 1rem;
}}

h4 {{
    margin-top: 0.75rem;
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