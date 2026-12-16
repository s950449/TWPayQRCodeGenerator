import tempfile
from pathlib import Path
from unittest import TestCase, mock

import app


class AppErrorOutputTests(TestCase):
    def run_with_bank_id(self, bank_id):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "in.csv"
            csv_path.write_text(f"Name,BankID,Account\nrow,{bank_id},123\n", encoding="utf-8")
            with mock.patch.object(app, "read_bic_map", return_value={"004": "Bank"}), \
                 mock.patch.object(app, "gencode", side_effect=AssertionError("gencode called")), \
                 mock.patch.object(app, "reserve_output_path", side_effect=AssertionError("output reserved")):
                with self.assertRaises(RuntimeError) as ctx:
                    app.main([str(csv_path), "--output-dir", tmp])
        return str(ctx.exception)

    def test_malformed_bank_id_is_not_echoed(self):
        self.assertEqual(self.run_with_bank_id("\x1b]52;c;QUJD\x07\x1b[2J"), "無效銀行代碼")

    def test_c1_bank_id_is_not_echoed(self):
        self.assertEqual(self.run_with_bank_id("\x9b2J"), "無效銀行代碼")

    def test_unknown_well_formed_bank_id_is_still_reported(self):
        self.assertEqual(self.run_with_bank_id("999"), "未知銀行代碼: 999")
