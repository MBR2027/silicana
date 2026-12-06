# G6.1 — additive reference-model acceptance checkpoint

**State:** G6.1 COMPLETE (reference model); **DUT/RTL engineering qualification NOT DEMONSTRATED**.

Base: user-uploaded `SILICANA_G5_DOWNLOAD_RETRY(1).zip`; canonical SDS unchanged. Founder decisions DR-PORTAL-001, TECH-PLATFORM-001 and A–F retained. E1 SL-001..007 remain unapproved; no writeback to SW-1.

Evidence: `verification/g6_fifo/` with independent FIFO oracle, seven tests and vector generator; `evidence/g6_fifo/` with 1,400 rows of deterministic preedge reference vectors and hashes. Read `verification/g6_fifo/README.md` for boundaries. Core 311/311, API 29/29, oracle 7/7 passed in integration sandbox. Note no actual Icarus DUT simulation in this gate and no cloud/AI calls. The attached G5 archive does not contain the newer Qwen trials run separately in founder WSL; do not infer those records are packaged.

Commands:
```
cd SILICANA_P0_PLATFORM
(cd sds-core && PYTHONPATH=src python -m unittest discover -s tests -p 'test_*.py' -q)
PYTHONPATH=scripts:sds-core/src:services/api python -m unittest discover -s services/api -p 'test_*.py' -q
python -m unittest discover -s verification/g6_fifo -p 'test_*.py' -v
PYTHONPATH=verification/g6_fifo python verification/g6_fifo/generate_vectors.py
```

**Next single action:** G6.2, establish a separately generated SystemVerilog candidate with a pin-matched driver and execute the same vectors against the candidate under Icarus/cocotb. Capture actual compiler/simulator logs, DUT source hash, cycle-level mismatches, and independent review. No automatic SDS acceptance, no paid cloud API calls without new founder authorization.
