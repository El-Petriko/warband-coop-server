#!/usr/bin/env python3
"""The pause of the campaign server (docs/l11b-pauza.md), as a line for `serverPatches` in files.go.

mbGame::frameMove leaves early when stop_time has set its byte, and then no trigger runs either: the server could not hear the
Space that ends the pause. Now it goes on with a step of 0 seconds: the clock and the parties stand, triggers of interval 0 run.
After changing it: run this, put the line and the new sum in mod/golauncher/files.go, then run tests/test_pause.py."""
OFFSET = 0x7F717
OLD = "833daa042f0004740f33db899f8c5e01004883c4385f5bc3"  # the early way out, behind the check of the byte
NEW = "0f57c9" + "90" * 21  # xorps xmm1, xmm1: xmm1 is the step

if __name__ == "__main__":
    print(f'\tpatch{{{OFFSET:#x}, "{OLD}", "{NEW}"}},')
