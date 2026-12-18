"""Export selected Garmin training summaries locally, never to the public checkout."""
import argparse
import asyncio
import datetime as dt
import json
import os
from pathlib import Path
import tempfile

FIELDS = ("activityId", "startTimeLocal", "distance", "duration",
          "movingDuration", "averageHR", "maxHR", "averageSpeed",
          "averageRunningCadenceInStepsPerMinute", "aerobicTrainingEffect",
          "anaerobicTrainingEffect", "activityTrainingLoad", "vO2MaxValue",
          "elevationGain")
ROOT = Path(__file__).resolve().parents[1]

def output_path(value):
    path = Path(value).expanduser().resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("Output must be outside the public repository")
    if not path.parent.is_dir():
        raise ValueError("Create a private output directory first")
    return path

def normalize(activity):
    result = {key: activity.get(key) for key in FIELDS}
    result["activity_type"] = (activity.get("activityType") or {}).get("typeKey")
    return result

async def collect(client, days, today):
    cutoff = today - dt.timedelta(days=days - 1)
    records = {}
    start = 0
    while True:
        batch = await client.get_activities(start, 100)
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected Garmin activity response")
        if not batch:
            break
        older = False
        for activity in batch:
            date = dt.date.fromisoformat(activity["startTimeLocal"][:10])
            if date < cutoff:
                older = True
                continue
            if date > today:
                continue
            record = normalize(activity)
            if record["activityId"] is None:
                raise ValueError("Missing activity ID")
            records[str(record["activityId"])] = record
        if older or len(batch) < 100:
            break
        start += len(batch)
    return sorted(records.values(), key=lambda x: x["startTimeLocal"])

def write_private(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".training-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

async def main():
    from zoneinfo import ZoneInfo
    from garmin_sync import Garmin
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--days", type=int, default=90)
    args = parser.parse_args()
    if not 1 <= args.days <= 365:
        parser.error("--days must be between 1 and 365")
    path = output_path(args.output)
    secret = os.environ.get("GARMIN_SECRET_STRING")
    if not secret:
        parser.error("Set GARMIN_SECRET_STRING in the environment")
    today = dt.datetime.now(ZoneInfo("Asia/Tokyo")).date()
    client = Garmin(secret, None, False)
    try:
        records = await collect(client, args.days, today)
        write_private(path, {"schema_version": 1, "date": today.isoformat(),
                             "window_days": args.days, "activities": records})
    finally:
        await client.req.aclose()
    print(f"Exported {len(records)} activities (private local file)")

if __name__ == "__main__":
    asyncio.run(main())
