# Private training export

Opt-in local export only. No changes to the public sync workflow. Never commit the generated JSON or credentials to a public repository. Use a private directory outside the checkout; do not run this script in public CI. Provide the existing Garmin token via the environment (not command-line arguments or logs).

```sh
mkdir -m 700 -p "$HOME/.private-training"
python run_page/private_training_export.py --days 90 --output "$HOME/.private-training/activities.json"
python -m unittest discover -p test_private_training_export.py
```

The export includes all activity types, with a whitelist of summary fields, no GPS or activity names. Garmin list responses may omit some fields; null means unavailable, not zero. A rolling 90-day snapshot is overwritten atomically, not a permanent archive. Units follow Garmin's source fields (distance metres, duration seconds, speed m/s). The date window uses Asia/Tokyo. Verify live response fields and pagination before automated use. HRV, sleep, recovery time, splits and daily suggested workouts are not implemented. Private repository delivery and scheduled sync are deferred until a private destination is configured. Do not publish the output as a GitHub Actions artifact.
