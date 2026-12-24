#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Backward-compatible entry point for the Beryllium NT36xxx source checker."""

from check_beryllium_nt36xxx_port import main


if __name__ == "__main__":
    raise SystemExit(main())
