# Development probes

Exploratory runs used to develop readers. They are not experiments: nothing here is pre-registered,
nothing here supports a finding, and every run is reported in the dated log as exploratory. Organisms
trained here never reuse an S1-dev or S1-test specification.

The v1 reader draft (`reader_v1.py`), its tests and the S1-test generator draft (`s1_test.py`)
moved into `haruspex/reader.py`, `tests/test_reader.py`, `haruspex/organisms.py` and
`tests/test_organisms.py` before the Level 1 freeze. The packaged reader reproduces the drafts'
S1-dev readings field for field (checked on M1, M3 and D1), and the packaged generator the draft's
suites (checked on 50 seeds).
