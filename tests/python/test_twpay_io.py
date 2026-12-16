import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipUnless
from twpay_io import OutputPathError, reserve_output_path, publish_image


class OutputPathTests(TestCase):
    def test_rejects_traversal_name(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(OutputPathError):
                reserve_output_path(Path(directory), "../../owned")

    def test_rejects_drive_qualified_name(self):
        directory = Path(__file__).resolve().parent
        for stem in ("D:x", "E:invoice", "c:"):
            with self.subTest(stem=stem), mock.patch("twpay_io.os.open") as opener:
                with self.assertRaises(OutputPathError):
                    reserve_output_path(directory, stem)
                opener.assert_not_called()

    @skipUnless(os.name == "nt", "drive-relative joins only escape on Windows")
    def test_refuses_target_outside_output_directory(self):
        directory = Path(__file__).resolve().parent
        with mock.patch("twpay_io.validate_output_stem", side_effect=lambda s: s), \
                mock.patch("twpay_io.os.open") as opener:
            with self.assertRaises(OutputPathError):
                reserve_output_path(directory, "D:x")
            opener.assert_not_called()

    def test_reserves_distinct_paths_for_same_stem(self):
        with TemporaryDirectory() as directory:
            first = reserve_output_path(Path(directory), "台銀")
            second = reserve_output_path(Path(directory), "台銀")
            self.assertNotEqual(first.target, second.target)
            first.release(); second.release()

    def test_publish_is_atomic_and_releases_lock(self):
        class Image:
            def save(self, path, format=None): Path(path).write_bytes(b"PNG")
        with TemporaryDirectory() as directory:
            reservation = reserve_output_path(Path(directory), "x")
            target = publish_image(Image(), reservation)
            self.assertEqual(target.read_bytes(), b"PNG")
            self.assertFalse(reservation.lock.exists())

    def test_publish_never_overwrites_late_target(self):
        class Image:
            def save(self, path, format=None): Path(path).write_bytes(b"new")
        with TemporaryDirectory() as directory:
            reservation = reserve_output_path(Path(directory), "x")
            reservation.target.write_bytes(b"existing")
            with self.assertRaises(OutputPathError):
                publish_image(Image(), reservation)
            self.assertEqual(reservation.target.read_bytes(), b"existing")
            self.assertFalse(reservation.lock.exists())
