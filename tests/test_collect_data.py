import argparse
import csv
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from data_collection import collect_data as collector


def sample(timestamp, values=None):
    values = values if values is not None else [0.0] * 12
    return ("DATA," + str(timestamp) + "," + ",".join(map(str, values)) + "\n").encode()


class FakeSerial:
    def __init__(self, lines):
        self.lines = iter(lines)
        self.reset = False

    def reset_input_buffer(self):
        self.reset = True

    def readline(self):
        return next(self.lines, b"")


class Clock:
    def __init__(self, step=0.01):
        self.value = -step
        self.step = step

    def __call__(self):
        self.value += self.step
        return self.value


class CollectionTests(unittest.TestCase):
    def test_parse_requires_all_finite_channels_and_uint32_time(self):
        self.assertEqual(collector.parse_sample(sample(20).decode()), (20, [0.0] * 12))
        for line in ("NEUTRAL", "DATA,3,1", sample(-1).decode(), sample(2**32).decode(),
                     sample(1, [float("nan")] * 12).decode(), sample(1, [float("inf")] * 12).decode()):
            with self.subTest(line=line):
                self.assertIsNone(collector.parse_sample(line))

    def test_record_accepts_clock_rollover(self):
        connection = FakeSerial([sample(2**32 - 10000), sample(30000), sample(70000)])
        rows = collector.record(connection, 0.06, clock=Clock())
        self.assertTrue(connection.reset)
        self.assertEqual([row[0] for row in rows], [0, 0.04, 0.08])

    def test_record_rejects_duplicate_reset_and_gap(self):
        for timestamps in ((20000, 20000), (20000, 0), (20000, 1020001)):
            with self.subTest(timestamps=timestamps):
                connection = FakeSerial([sample(stamp) for stamp in timestamps])
                with self.assertRaisesRegex(RuntimeError, "clock reset or stream gap"):
                    collector.record(connection, 0.1, clock=Clock())

    def test_record_rejects_stopped_stream(self):
        with self.assertRaisesRegex(RuntimeError, "stream stopped"):
            collector.record(FakeSerial([]), 3, clock=Clock(0.1))

    def test_record_rejects_short_coverage_and_device_error(self):
        with self.assertRaises(RuntimeError):
            collector.record(FakeSerial([sample(0), sample(20000)]), 0.5, clock=Clock(0.1))
        with self.assertRaisesRegex(RuntimeError, "ERROR: HAND IMU"):
            collector.read_sample(FakeSerial([b"ERROR: HAND IMU\n"]))

    def test_wait_times_out(self):
        with self.assertRaisesRegex(RuntimeError, "No sensor data"):
            collector.wait_for_sensor(FakeSerial([]), timeout=1, clock=Clock(0.1))

    def test_saved_counts_are_scoped_and_corrupt_files_do_not_count(self):
        rows = [[0, 100, *([0.0] * 12)], [0.02, 20100, *([1.0] * 12)]]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            path = collector.save_trial(output, rows, "P001", "S01", "flexion", "correct", "2026-11-16T12:00:00+00:00")
            collector.save_trial(output, rows, "P002", "S01", "flexion", "correct", "2026-11-16T12:00:00+00:00")
            collector.save_trial(output, rows, "P001", "S02", "flexion", "correct", "2026-11-16T12:00:00+00:00")
            duplicate = path.with_name("duplicate.csv")
            duplicate.write_bytes(path.read_bytes())
            path.with_name("bad.csv").write_text("elapsed_s,device_us\n0,1\n")
            path.with_suffix(".tmp").write_bytes(path.read_bytes())
            counts = collector.count_trials(output, "P001", "S01")
            self.assertEqual(counts[("flexion", "correct")], 1)
            self.assertEqual(sum(counts.values()), 1)
            self.assertEqual(len(list(path.parent.glob("*.tmp"))), 1)
            with path.open(newline="") as handle:
                data = list(csv.reader(handle))
            data[-1][0] = "10"
            with path.open("w", newline="") as handle:
                csv.writer(handle).writerows(data)
            duplicate.unlink()
            self.assertEqual(sum(collector.count_trials(output, "P001", "S01").values()), 0)

    def test_defaults_and_validation(self):
        args = collector.build_parser().parse_args(["--port", "COM11", "--participant", "P001"])
        self.assertEqual(args.target, 50)
        self.assertEqual(args.output, Path(__file__).resolve().parents[1] / "data")
        for value in ("0", "-1", "1.5", "oops"):
            with self.assertRaises(argparse.ArgumentTypeError):
                collector.positive_int(value)
        for value in ("0", "-1", "nan", "inf"):
            with self.assertRaises(argparse.ArgumentTypeError):
                collector.positive(value)
        with self.assertRaises(argparse.ArgumentTypeError):
            collector.identifier("../P001")

    def test_menu_caps_completed_class_discard_does_not_count_and_finishes(self):
        rows = [[0, 100, *([0.0] * 12)], [0.02, 20100, *([1.0] * 12)]]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            collector.save_trial(output, rows, "P001", "S01", "flexion", "correct", "2026-11-16T12:00:00+00:00")
            connection = mock.MagicMock()
            serial = types.SimpleNamespace(Serial=mock.Mock(return_value=connection), SerialException=OSError)
            answers = ["1", "2", "", "n", "2", "", "y", "3", "", "y", "4", "", "y"]
            arguments = ["data_collection/collect_data.py", "--port", "COM11", "--participant", "P001", "--session", "S01",
                         "--target", "1", "--output", temporary]
            with mock.patch.dict("sys.modules", {"serial": serial}), mock.patch("sys.argv", arguments), \
                 mock.patch("builtins.input", side_effect=answers), mock.patch("builtins.print"), \
                 mock.patch.object(collector, "wait_for_sensor"), mock.patch.object(collector.time, "sleep"), \
                 mock.patch.object(collector, "record", return_value=rows) as recording:
                collector.main()
            self.assertEqual(recording.call_count, 4)
            self.assertEqual(list(collector.count_trials(output, "P001", "S01").values()), [1, 1, 1, 1])

    def test_completed_session_does_not_open_port(self):
        rows = [[0, 100, *([0.0] * 12)], [0.02, 20100, *([1.0] * 12)]]
        with tempfile.TemporaryDirectory() as temporary:
            for movement, quality in collector.LABELS.values():
                collector.save_trial(Path(temporary), rows, "P001", "S01", movement, quality, "2026-11-16T12:00:00+00:00")
            serial = types.SimpleNamespace(Serial=mock.Mock(), SerialException=OSError)
            arguments = ["data_collection/collect_data.py", "--port", "COM11", "--participant", "P001", "--session", "S01",
                         "--target", "1", "--output", temporary]
            with mock.patch.dict("sys.modules", {"serial": serial}), mock.patch("sys.argv", arguments), \
                 mock.patch("builtins.print"):
                collector.main()
            serial.Serial.assert_not_called()


if __name__ == "__main__":
    unittest.main()
