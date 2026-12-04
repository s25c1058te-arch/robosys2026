#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ryoto Sunaga
# SPDX-License-Identifier: BSD-3-Clause

import os
import runpy
import subprocess
import sys
import tempfile
import unittest

from datetime import date, datetime, time, timedelta
from pathlib import Path


SCRIPT = Path(__file__).with_name("terminal_work_counter")

PROGRAM = runpy.run_path(str(SCRIPT))

count_today_characters = PROGRAM["count_today_characters"]
calculate_productivity = PROGRAM["calculate_productivity"]


class TestTerminalWorkCounter(unittest.TestCase):

    def setUp(self):

        today_time = datetime.combine(date.today(), time(12, 0))
        yesterday_time = datetime.combine(
            date.today() - timedelta(days=1),
            time(12, 0)
        )

        self.today_timestamp = int(today_time.timestamp())
        self.yesterday_timestamp = int(yesterday_time.timestamp())

    # ① 今日のコマンドを数える
    def test_today_commands(self):

        history = (
            f"#{self.today_timestamp}\n"
            "ls\n"
            f"#{self.yesterday_timestamp}\n"
            "pwd\n"
        )

        result = count_today_characters(history, date.today())

        self.assertEqual(result, 2)

    # ② 昨日のコマンドを除外する
    def test_yesterday_commands(self):

        history = (
            f"#{self.yesterday_timestamp}\n"
            "python3 --version\n"
        )

        result = count_today_characters(history, date.today())

        self.assertEqual(result, 0)

    # ③ 複数行のコマンドを数える
    def test_multiple_lines(self):

        command = "echo one\necho two"

        history = (
            f"#{self.today_timestamp}\n"
            f"{command}\n"
        )

        result = count_today_characters(history, date.today())

        self.assertEqual(result, len(command))

    # ④ 作業量を正しく計算する
    def test_productivity(self):

        result = calculate_productivity(2, 100)

        self.assertEqual(result, 50.0)

    # ⑤ 0時間をエラーにする
    def test_zero_hours(self):

        with self.assertRaises(ValueError):
            calculate_productivity(0, 100)

    # ⑥ nanをエラーにする
    def test_nan_hours(self):

        with self.assertRaises(ValueError):
            calculate_productivity(float("nan"), 100)

    # ⑦ マイナス時間をエラーにする
    def test_negative_hours(self):

        with self.assertRaises(ValueError):
            calculate_productivity(-1, 100)

    # ⑧ 標準入力と標準出力を確認する
    def test_stdin_output(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            history_file = Path(temp_dir) / "history"

            history_file.write_text(
                f"#{self.today_timestamp}\nls\n",
                encoding="utf-8"
            )

            env = os.environ.copy()
            env["TEXT_WORK_COUNTER_HISTORY_FILE"] = str(
                history_file
            )

            result = subprocess.run(
                [sys.executable, str(SCRIPT)],
                input="2\n",
                text=True,
                capture_output=True,
                env=env
            )

            self.assertEqual(result.returncode, 0)

            expected = f"{date.today()},2,2,1.0"

            self.assertEqual(
                result.stdout.strip(),
                expected
            )

            self.assertIn(
                "作業時間（時間）を入力してください:",
                result.stderr
            )

    # ⑨ 0時間を入力したときのエラーを確認する
    def test_invalid_hours(self):

        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input="0\n",
            text=True,
            capture_output=True
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("エラー", result.stderr)


if __name__ == "__main__":
    unittest.main()
