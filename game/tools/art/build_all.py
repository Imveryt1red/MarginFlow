#!/usr/bin/env python3
"""Пересобирает всю графику игры из кода. Запуск: python3 tools/art/build_all.py"""
import anomalies
import backgrounds
import characters
import icons
import mutants
import ui

for module in (characters, mutants, anomalies, icons, ui, backgrounds):
    module.build()
    print("готово:", module.__name__)
