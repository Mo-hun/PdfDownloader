import json
import os
import re
import glob
import sys
from playwright.sync_api import sync_playwright

OUTPUT_DIR = "pdf"


def get_latest_json_file(folder="."):
    files = glob.glob(os.path.join(folder, "건설이슈언론모니터링_선별결과_*.json"))

    if not files:
        raise FileNotFoundError("JSON 파일을 찾을 수 없습니다.")

    return sorted(files)[-1]


def safe_filename(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    return name[:120]


def load_targets(json_path: str):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return [row for row in data if row.get("선별결과") == "대상"]


def main():
    json_folder = sys.argv[1] if len(sys.argv) > 1 else "."
    input_json = get_latest_json_file(json_folder)

    print("사용할 JSON:", os.path.abspath(input_json))

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    targets = load_targets(input_json)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()

        for i, row in enumerate(targets, start=1):
            title = row.get("제목", f"article_{i}")
            url = row.get("언론사링크") or row.get("네이버링크")

            if not url:
                print(f"[SKIP] 링크 없음: {title}")
                continue

            try:
                page = context.new_page()
                page.goto(url, wait_until="networkidle", timeout=30000)

                file_name = f"{i:03d}_{safe_filename(title)}.pdf"
                output_path = os.path.join(OUTPUT_DIR, file_name)

                page.pdf(
                    path=output_path,
                    format="A4",
                    print_background=True,
                    margin={
                        "top": "15mm",
                        "bottom": "15mm",
                        "left": "12mm",
                        "right": "12mm",
                    },
                )

                print(f"[OK] 저장 완료: {output_path}")
                page.close()

            except Exception as e:
                print(f"[ERROR] {title}: {e}")

        browser.close()


if __name__ == "__main__":
    main()