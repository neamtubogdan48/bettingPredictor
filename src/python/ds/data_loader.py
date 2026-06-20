import requests
import zipfile
import os
import io
import shutil
import glob


_EXCLUDE_SET = {"E2.csv", "E3.csv", "EC.csv", "SC0.csv", "SC1.csv", "SC2.csv", "SC3.csv"}


def download_latest_data(season_code: str, base_dir: str = "data"):
    target_folder = os.path.join(base_dir, "datasets", season_code)
    backup_folder = os.path.join(base_dir, "backup", season_code)
    temp_backup = os.path.join(base_dir, "backup", f"{season_code}_temp")

    fixtures_path = os.path.join(base_dir, "fixtures.csv")

    os.makedirs(target_folder, exist_ok=True)
    os.makedirs(os.path.join(base_dir, "backup"), exist_ok=True)

    if os.path.exists(temp_backup):
        shutil.rmtree(temp_backup)

    try:
        history_resp = requests.get(
            f"https://www.football-data.co.uk/mmz4281/{season_code}/data.zip"
        )
        history_resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(history_resp.content)) as z:
            for zip_info in z.infolist():
                fname = os.path.basename(zip_info.filename)
                if fname.endswith(".csv") and fname not in _EXCLUDE_SET:
                    z.extract(zip_info, target_folder)

        fixtures_resp = requests.get("https://www.football-data.co.uk/fixtures.csv")
        fixtures_resp.raise_for_status()
        os.makedirs(os.path.dirname(fixtures_path), exist_ok=True)
        with open(fixtures_path, "wb") as f:
            f.write(fixtures_resp.content)

        os.makedirs(temp_backup, exist_ok=True)
        for entry in os.listdir(target_folder):
            entry_path = os.path.join(target_folder, entry)
            if os.path.isfile(entry_path):
                shutil.copy2(entry_path, os.path.join(temp_backup, entry))

        if os.path.exists(backup_folder):
            shutil.rmtree(backup_folder)
        os.rename(temp_backup, backup_folder)

        print(f"Phase 0 Complete. History saved in {target_folder}. Fixtures saved in {fixtures_path}.")

    except Exception as e:
        for entry in os.listdir(target_folder):
            entry_path = os.path.join(target_folder, entry)
            if os.path.isfile(entry_path):
                os.remove(entry_path)
            elif os.path.isdir(entry_path):
                shutil.rmtree(entry_path)

        if os.path.exists(temp_backup):
            shutil.rmtree(temp_backup)

        if os.path.exists(backup_folder):
            for fname in os.listdir(backup_folder):
                src = os.path.join(backup_folder, fname)
                dst = os.path.join(target_folder, fname)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)

        print(f"\n[ERROR] An error occurred: {e}. Restored previous data state from backup if available.")
        raise


def get_all_historical_csvs(base_dir: str = "data") -> list:
    return glob.glob(os.path.join(base_dir, "datasets", "*", "*.csv"))
