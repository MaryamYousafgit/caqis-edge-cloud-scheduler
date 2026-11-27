import sqlite3

from experiments.prepare_azure_packing_trace import prepare_sample


def test_azure_packing_sample_filters_and_scales_requests(tmp_path):
    database = tmp_path / "trace.sqlite"
    output = tmp_path / "sample.csv"
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE vm (
            vmId INTEGER,
            tenantId INTEGER,
            vmTypeId INTEGER,
            priority INTEGER,
            starttime REAL,
            endtime REAL
        );
        CREATE TABLE vmType (
            id INTEGER,
            vmTypeId INTEGER,
            machineId INTEGER,
            core REAL,
            memory REAL
        );
        """
    )
    connection.executemany(
        "INSERT INTO vmType VALUES (?, ?, ?, ?, ?)",
        [
            (1, 100, 16, 0.25, 0.50),
            (2, 101, 16, 0.50, 0.25),
            (3, 102, 11, 0.90, 0.90),
        ],
    )
    connection.executemany(
        "INSERT INTO vm VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, 1, 100, 0, 0.5, 1.5),  # eligible
            (2, 1, 101, 0, 0.0, 2.0),  # eligible
            (3, 1, 100, 1, 0.0, 2.0),  # low priority
            (4, 1, 102, 0, 0.0, 2.0),  # different machine generation
            (5, 1, 100, 0, 0.0, None),  # right-censored
            (6, 1, 100, 0, 2.0, 3.0),  # starts after snapshot
            (7, 1, 100, 0, 0.0, 1.0),  # ends at snapshot
        ],
    )
    connection.commit()
    connection.close()

    summary = prepare_sample(
        database,
        output,
        snapshot_day=1.0,
        machine_id=16,
        sample_size=10,
        seed=42,
        reference_cpu_cores=16.0,
        reference_memory_gb=64.0,
    )

    assert summary["eligible_population"] == 2
    assert summary["sample_size"] == 2
    assert output.exists()
    rows = output.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 3
    assert "cpu_cores_reference" in rows[0]
    assert "4.0" in rows[1]
    assert "8.0" in rows[2]
