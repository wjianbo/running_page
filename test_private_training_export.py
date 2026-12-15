import datetime as dt
import tempfile
import unittest
from pathlib import Path
from run_page.private_training_export import collect, normalize, output_path, ROOT, write_private

class FakeClient:
    async def get_activities(self, start, limit):
        return [
            {"activityId": 1, "startTimeLocal": "2026-12-15 18:00:00", "activityType": {"typeKey": "running"}, "averageHR": 141, "latitude": 35},
            {"activityId": 2, "startTimeLocal": "2026-12-14 18:00:00", "activityType": {"typeKey": "tennis"}},
            {"activityId": 1, "startTimeLocal": "2026-12-15 18:00:00", "activityType": {"typeKey": "running"}, "averageHR": 141},
            {"activityId": 3, "startTimeLocal": "2026-10-01 18:00:00"},
        ]

class ExportTests(unittest.IsolatedAsyncioTestCase):
    async def test_window_and_dedup(self):
        result = await collect(FakeClient(), 7, dt.date(2026, 12, 15))
        self.assertEqual([x["activityId"] for x in result], [2, 1])
        self.assertEqual(result[0]["activity_type"], "tennis")
        self.assertEqual(result[1]["averageHR"], 141)
        self.assertNotIn("latitude", result[1])

    def test_missing_values_and_allowlist(self):
        result = normalize({"activityId": 4, "activityName": "private", "locationName": "private"})
        self.assertIsNone(result["maxHR"])
        self.assertNotIn("activityName", result)
        self.assertNotIn("locationName", result)

    def test_reject_checkout(self):
        with self.assertRaises(ValueError):
            output_path(str(ROOT / "training.json"))

    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "training.json"
            write_private(path, {"activities": []})
            self.assertIn('"activities": []', path.read_text())

if __name__ == "__main__":
    unittest.main()
