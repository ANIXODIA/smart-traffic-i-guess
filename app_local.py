"""Versi 1: tanpa database, data disimpan di data_traffic.csv."""
from dashboard import run
from storage import CsvStorage

run(CsvStorage())
