import calendar
import codecs
import datetime
import math
import os

import pandas as pd
import requests

WEEK_NAME = ["一", "二", "三", "四", "五", "六", "日"]
FETCH_DAYS = 8


class Calendar:
    def fetch_wallpapers(self):
        url = f"https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n={FETCH_DAYS}&mkt=zh-CN"
        images = requests.get(url).json()["images"]

        self.entries = []
        for response in images:
            real_date = datetime.datetime.strptime(response["startdate"], "%Y%m%d") + datetime.timedelta(days=1)
            self.entries.append(
                {
                    "day": real_date.strftime("%Y%m%d"),
                    "date": real_date,
                    "thumbnail": f"https://www.bing.com{response['urlbase']}_320x240.jpg",
                    "uhd": f"https://www.bing.com{response['urlbase']}_UHD.jpg",
                    "title": response["title"],
                    "place": response["copyright"].split(" (")[0],
                }
            )

        self.entries.sort(key=lambda entry: entry["day"])
        return self

    @staticmethod
    def load_month(month, date):
        storage = os.path.join(month, "data.json")

        if os.path.isfile(storage):
            return pd.read_json(storage), storage

        first_day, total_days = calendar.monthrange(date.year, date.month)
        total_weeks = math.ceil((first_day + total_days) / 7)
        data = pd.DataFrame(data="", columns=WEEK_NAME, index=range(total_weeks))
        return data, storage

    def fill_content(self):
        months = {}

        for entry in self.entries:
            month = entry["day"][:6]

            if month not in months:
                os.makedirs(month, exist_ok=True)
                data, storage = self.load_month(month, entry["date"])
                months[month] = {"data": data, "storage": storage, "changed": False}

            data = months[month]["data"]
            current_day = entry["date"]
            column = current_day.weekday()  # Monday = 0 ... Sunday = 6
            first_day = calendar.monthrange(current_day.year, current_day.month)[0]
            row = (first_day + current_day.day - 1) // 7

            if row >= len(data):
                data = data.reindex(range(row + 1), fill_value="")
                months[month]["data"] = data

            if data.iloc[row, column] == "":
                content = f'[![]({entry["thumbnail"]} "{entry["place"]}")]({entry["uhd"]})<br>{entry["day"][4:]}<br>{entry["title"]}'
                data.iloc[row, column] = content
                months[month]["changed"] = True

        for month, state in months.items():
            if not state["changed"]:
                continue
            state["data"].to_json(state["storage"])
            state["data"].to_markdown(os.path.join(month, "README.md"), index=False)

        latest = self.entries[-1]

        file_list = [
            os.path.join(parent, file)
            for parent, _, files in os.walk(".")
            for file in files
            if os.path.splitext(file)[0] == "README" and parent != "."
        ]

        with codecs.open("README.md", "w", "utf-8") as f:
            f.write("# 每日壁纸\n\n")
            f.write(f"## {latest['day']} - {latest['title']}\n\n")
            f.write(f"###### {latest['place']}\n\n")
            f.write(f"![]({latest['uhd']})\n\n")
            f.write("## 归档\n\n")
            for file in sorted(file_list, reverse=True):
                file = file[1:].replace("\\", "/")
                f.write(f"| [{file[1:7]}]({file})\n")
            f.write("|")


Calendar().fetch_wallpapers().fill_content()
