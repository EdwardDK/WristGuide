"""Record manually labeled wrist repetitions from the dual-IMU serial stream."""

import argparse
import csv
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


LABELS = {
    "1": ("flexion", "correct"),
    "2": ("flexion", "wrong"),
    "3": ("extension", "correct"),
    "4": ("extension", "wrong"),
}
SENSOR_FIELDS = [
    f"{sensor}_{kind}_{axis}_{unit}"
    for sensor in ("forearm", "hand")
    for kind, unit in (("accel", "g"), ("gyro", "dps"))
    for axis in ("x", "y", "z")
]
FIELDS = [
    "elapsed_s", "device_us", *SENSOR_FIELDS,
    "participant", "session", "trial", "movement", "quality", "started_utc",
]


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise argparse.ArgumentTypeError("Use 1-64 letters, digits, underscores or hyphens.")
    return value


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Use a positive finite number.")
    return number


def positive_int(value):
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use a positive whole number.") from error
    if number <= 0:
        raise argparse.ArgumentTypeError("Use a positive whole number.")
    return number


def parse_sample(line):
    parts = line.strip().split(",")
    if len(parts) != 14 or parts[0] != "DATA":
        return None
    try:
        timestamp = int(parts[1])
        values = [float(value) for value in parts[2:]]
    except ValueError:
        return None
    if not 0 <= timestamp < 2**32 or not all(map(math.isfinite, values)):
        return None
    return timestamp, values


def read_sample(connection):
    line = connection.readline().decode("ascii", errors="replace").strip()
    if line.startswith("ERROR:"):
        raise RuntimeError(line)
    return parse_sample(line)


def wait_for_sensor(connection, timeout=15, clock=time.monotonic):
    deadline = clock() + timeout
    while clock() < deadline:
        if read_sample(connection) is not None:
            return
    raise RuntimeError("No sensor data. Upload data_collection/data_collection.ino and check the port.")


def record(connection, duration, clock=time.monotonic):
    """Capture one trial; clock injection permits deterministic serial tests."""
    connection.reset_input_buffer()
    start = clock()
    last_valid = start
    previous = None
    elapsed_us = 0
    rows = []
    while clock() - start < duration:
        sample = read_sample(connection)
        now = clock()
        if sample is None:
            if now - last_valid > 1:
                raise RuntimeError("Sensor stream stopped. Trial discarded.")
            continue
        timestamp, values = sample
        if previous is not None:
            delta = (timestamp - previous) % 2**32
            if delta == 0 or delta > 1_000_000:
                raise RuntimeError("Sensor clock reset or stream gap. Trial discarded.")
            elapsed_us += delta
        previous = timestamp
        last_valid = now
        rows.append([round(elapsed_us / 1_000_000, 6), timestamp, *values])
    if len(rows) < 2 or clock() - last_valid > 0.5:
        raise RuntimeError("Insufficient sensor data. Trial discarded.")
    if rows[-1][0] < duration - min(0.5, duration * 0.2):
        raise RuntimeError("Sensor data does not cover the recording window. Trial discarded.")
    return rows


def save_trial(output, rows, participant, session, movement, quality, started):
    """Publish a complete CSV atomically so interrupted writes cannot count."""
    trial = uuid4().hex
    folder = output / movement / quality
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{participant}_{session}_{trial}.csv"
    temporary = path.with_suffix(".tmp")
    try:
        with temporary.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(FIELDS)
            for row in rows:
                writer.writerow([*row, participant, session, trial, movement, quality, started])
        temporary.rename(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def valid_trial(path, participant, session, movement, quality):
    """Return the trial ID only if every row has valid, consistent metadata/data."""
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != FIELDS:
                return None
            count = 0
            trial = started = None
            previous_us = None
            elapsed_us = 0
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    return None
                if (row["participant"], row["session"], row["movement"], row["quality"]) != (
                    participant, session, movement, quality
                ):
                    return None
                if trial is None:
                    trial, started = row["trial"], row["started_utc"]
                    if not re.fullmatch(r"[0-9a-f]{32}", trial):
                        return None
                    if datetime.fromisoformat(started).utcoffset() is None:
                        return None
                if row["trial"] != trial or row["started_utc"] != started:
                    return None
                sample = parse_sample(
                    "DATA," + row["device_us"] + "," + ",".join(row[field] for field in SENSOR_FIELDS)
                )
                if sample is None:
                    return None
                timestamp, _ = sample
                if previous_us is not None:
                    delta = (timestamp - previous_us) % 2**32
                    if not 0 < delta <= 1_000_000:
                        return None
                    elapsed_us += delta
                elapsed = float(row["elapsed_s"])
                if not math.isfinite(elapsed) or abs(elapsed - elapsed_us / 1_000_000) > 0.000001:
                    return None
                previous_us = timestamp
                count += 1
            return trial if count >= 2 else None
    except (OSError, ValueError, csv.Error, UnicodeError):
        return None


def count_trials(output, participant, session):
    counts = {}
    for movement, quality in LABELS.values():
        trials = {
            trial
            for path in (output / movement / quality).glob("*.csv")
            if (trial := valid_trial(path, participant, session, movement, quality)) is not None
        }
        counts[movement, quality] = len(trials)
    return counts


def build_parser():
    parser = argparse.ArgumentParser(description="Collect 50 labeled repetitions per wrist movement class.")
    parser.add_argument("--port", required=True)
    parser.add_argument("--participant", required=True, type=identifier)
    parser.add_argument("--session", type=identifier, default=datetime.now().strftime("%Y%m%dT%H%M%S"))
    parser.add_argument("--seconds", type=positive, default=5.0)
    parser.add_argument("--target", type=positive_int, default=50)
    parser.add_argument("--baud", type=positive_int, default=115200)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent.parent / "data")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        import serial
    except ImportError:
        parser.exit(1, "Install dependencies first: py -m pip install -r requirements.txt\n")
    try:
        counts = count_trials(args.output, args.participant, args.session)
        print(f"Participant: {args.participant} | Session: {args.session}")
        print("Reuse this participant/session and output folder to resume. One trial = one repetition.")
        if all(count >= args.target for count in counts.values()):
            print("All four classes have reached the target. Collection complete.")
            return
        with serial.Serial(args.port, args.baud, timeout=0.1) as connection:
            print("Connecting to sensors...")
            wait_for_sensor(connection)
            while True:
                print("\nSaved repetitions:")
                for key, (movement, quality) in LABELS.items():
                    print(f"{key}: {quality} {movement}: {counts[movement, quality]}/{args.target}")
                if all(count >= args.target for count in counts.values()):
                    print("All four classes have reached the target. Collection complete.")
                    break
                choice = input("Choose 1-4, or q to quit: ").strip().lower()
                if choice == "q":
                    break
                if choice not in LABELS:
                    print("Choose 1, 2, 3, 4 or q.")
                    continue
                movement, quality = LABELS[choice]
                if counts[movement, quality] >= args.target:
                    print("That class is complete. Choose another class.")
                    continue
                input(f"Prepare one {quality} {movement} repetition. Press Enter for a 3-second countdown.")
                for count in (3, 2, 1):
                    print(count, flush=True)
                    time.sleep(1)
                print(f"RECORDING {args.seconds:g} seconds", flush=True)
                started = datetime.now(timezone.utc).isoformat()
                rows = record(connection, args.seconds)
                span = rows[-1][0]
                print(f"Captured {len(rows)} samples at approximately {(len(rows) - 1) / span:.1f} Hz.")
                if input("Save this repetition with this label? [y/N]: ").strip().lower() != "y":
                    print("Discarded; progress unchanged.")
                    continue
                path = save_trial(
                    args.output, rows, args.participant, args.session, movement, quality, started
                )
                counts[movement, quality] += 1
                print(f"Saved {path}")
    except (serial.SerialException, OSError, RuntimeError) as error:
        parser.exit(1, f"Collection stopped: {error}. Previously saved trials are retained.\n")
    except (KeyboardInterrupt, EOFError):
        print("\nCollection stopped. Previously saved trials are retained.")


if __name__ == "__main__":
    main()
